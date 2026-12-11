"""Versioned input and output contracts for external candidate evaluation."""
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Context, Decimal, InvalidOperation
import hashlib
import json
import re

from .oracle import Case
from .rules import Invoice

SCHEMA_VERSION = 1
MAX_RESPONSE_BYTES = 65_536
FIELDS = ("country", "currency", "amount", "reference", "customer_id")
ERROR_CODE = re.compile(r"[a-z][a-z0-9_]{0,63}")


class ProtocolError(ValueError):
    """A fixture artifact or worker message violates the evaluation contract."""


def _unique_keys(pairs: list[tuple[str, object]]) -> dict:
    record = {}
    for key, value in pairs:
        if key in record:
            raise ProtocolError("Duplicate JSON key")
        record[key] = value
    return record


def _records(data: bytes, field: str) -> list:
    try:
        payload = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_keys)
    except (RecursionError, ValueError) as exc:
        raise ProtocolError("Invalid UTF-8 JSON message") from exc
    if (
        not isinstance(payload, dict)
        or set(payload) != {"schema_version", field}
        or type(payload["schema_version"]) is not int
        or payload["schema_version"] != SCHEMA_VERSION
        or not isinstance(payload[field], list)
    ):
        raise ProtocolError(f"Expected schema version {SCHEMA_VERSION} and a {field} array")
    return payload[field]


def _invoice(fields: object) -> Invoice:
    if not isinstance(fields, dict) or set(fields) != set(FIELDS):
        raise ProtocolError("Invalid invoice fields")
    if any(not isinstance(fields[name], str) for name in FIELDS):
        raise ProtocolError("Invoice fields must be strings")
    try:
        amount = Decimal(fields["amount"], context=Context(traps=[InvalidOperation]))
    except InvalidOperation as exc:
        raise ProtocolError("Invalid Decimal amount") from exc
    return Invoice(fields["country"], fields["currency"], amount, fields["reference"], fields["customer_id"])


def _error_codes(value: object) -> tuple[str, ...]:
    if not isinstance(value, list) or any(
        not isinstance(code, str) or not ERROR_CODE.fullmatch(code) for code in value
    ):
        raise ProtocolError("Expected an array of stable error codes")
    return tuple(value)


def _message(field: str, records: list) -> bytes:
    return json.dumps({"schema_version": SCHEMA_VERSION, field: records}, separators=(",", ":")).encode("utf-8")


@dataclass(frozen=True)
class EvaluationBatch:
    """Trusted cases retained by the evaluator, outside the candidate worker."""

    cases: tuple[Case, ...]
    oracle_sha256: str

    @classmethod
    def from_holdout(cls, data: bytes, expected_sha256: str) -> "EvaluationBatch":
        digest = hashlib.sha256(data).hexdigest()
        if digest != expected_sha256:
            raise ProtocolError("Holdout SHA-256 mismatch")
        cases = []
        seen = set()
        for record in _records(data, "cases"):
            if not isinstance(record, dict) or set(record) != {"id", "invoice", "expected"}:
                raise ProtocolError("Invalid holdout case")
            case_id = record["id"]
            if not isinstance(case_id, str) or not case_id.strip() or case_id in seen:
                raise ProtocolError("Case IDs must be unique nonblank strings")
            cases.append(Case(case_id, _invoice(record["invoice"]), _error_codes(record["expected"])))
            seen.add(case_id)
        if not cases:
            raise ProtocolError("Holdout must contain at least one case")
        return cls(tuple(cases), digest)

    def request(self) -> bytes:
        invoices = [
            {name: str(getattr(case.invoice, name)) for name in FIELDS}
            for case in self.cases
        ]
        return _message("invoices", invoices)

    def score(self, response: bytes) -> dict:
        if len(response) > MAX_RESPONSE_BYTES:
            raise ProtocolError("Worker response exceeded the size limit")
        results = _records(response, "results")
        if len(results) != len(self.cases):
            raise ProtocolError("Worker returned the wrong number of results")
        failures = []
        for case, result in zip(self.cases, results, strict=True):
            details = {"case": case.id, "country": case.invoice.country, "expected": list(case.expected)}
            if result is None:
                failures.append({**details, "error": "worker_evaluation_error"})
            elif _error_codes(result) != case.expected:
                failures.append({**details, "actual": result})
        return {
            "schema_version": SCHEMA_VERSION,
            "oracle_sha256": self.oracle_sha256,
            "cases": len(self.cases),
            "passed": len(self.cases) - len(failures),
            "failures": failures,
        }


def evaluate_request(request: bytes, validate: Callable[[Invoice], tuple[str, ...]]) -> bytes:
    """Worker-side adapter. The caller supplies code already loaded in its boundary."""
    invoices = [_invoice(fields) for fields in _records(request, "invoices")]
    results = []
    for invoice in invoices:
        try:
            actual = validate(invoice)
            if not isinstance(actual, tuple):
                raise ProtocolError("Expected a tuple from the validator")
            results.append(_error_codes(list(actual)))
        except Exception:
            results.append(None)
    return _message("results", results)
