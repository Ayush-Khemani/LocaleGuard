import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from localeguard.external_evaluation import EvaluationBatch, MAX_RESPONSE_BYTES, ProtocolError, evaluate_request
from localeguard.rules import validate


def fixture() -> dict:
    return {
        "schema_version": 1,
        "cases": [
            {"id": "public-hu", "invoice": {
                "country": "HU", "currency": "HUF", "amount": "100000.00",
                "reference": "HU-1", "customer_id": "",
            }, "expected": ["missing_customer_id"]},
            {"id": "public-de", "invoice": {
                "country": "DE", "currency": "EUR", "amount": "100000",
                "reference": "DE-1", "customer_id": "",
            }, "expected": []},
        ],
    }


def freeze(document: dict) -> tuple[bytes, str]:
    data = json.dumps(document).encode()
    return data, hashlib.sha256(data).hexdigest()


class ExternalEvaluationTests(unittest.TestCase):
    def test_request_contains_only_ordinal_invoice_inputs(self):
        document = fixture()
        batch = EvaluationBatch.from_holdout(*freeze(document))
        self.assertEqual(json.loads(batch.request()), {
            "schema_version": 1, "invoices": [case["invoice"] for case in document["cases"]],
        })
        self.assertEqual(batch.score(evaluate_request(batch.request(), validate))["passed"], 2)

    def test_reports_cross_locale_regression_and_worker_errors(self):
        batch = EvaluationBatch.from_holdout(*freeze(fixture()))
        regressed = evaluate_request(batch.request(), lambda invoice: ("missing_customer_id",))
        self.assertEqual(batch.score(regressed)["failures"], [{
            "case": "public-de", "country": "DE", "expected": [], "actual": ["missing_customer_id"],
        }])
        broken = evaluate_request(batch.request(), lambda invoice: None)
        self.assertEqual(batch.score(broken)["failures"][0]["error"], "worker_evaluation_error")

    def test_rejects_bad_holdouts(self):
        data, digest = freeze(fixture())
        with self.assertRaisesRegex(ProtocolError, "SHA-256 mismatch"):
            EvaluationBatch.from_holdout(data + b"\n", digest)
        invalid = fixture()
        invalid["cases"].append(invalid["cases"][0])
        with self.assertRaisesRegex(ProtocolError, "unique"):
            EvaluationBatch.from_holdout(*freeze(invalid))
        invalid = fixture()
        invalid["cases"][0]["invoice"]["amount"] = "broken"
        with self.assertRaisesRegex(ProtocolError, "Decimal"):
            EvaluationBatch.from_holdout(*freeze(invalid))
        with self.assertRaisesRegex(ProtocolError, "at least one"):
            EvaluationBatch.from_holdout(*freeze({"schema_version": 1, "cases": []}))

    def test_rejects_invalid_worker_messages(self):
        batch = EvaluationBatch.from_holdout(*freeze(fixture()))
        for response in (
            b'{"schema_version":true,"results":[[],[]]}',
            b'{"schema_version":1,"results":[[]],"results":[[],[]]}',
            b'{"schema_version":1,"results":[[]]}',
            b'{"schema_version":1,"results":[["Unexpected message"],[]]}',
            b'{"schema_version":1,"results":[42,[]]}',
            b" " * (MAX_RESPONSE_BYTES + 1),
        ):
            with self.subTest(response=response[:80]), self.assertRaises(ProtocolError):
                batch.score(response)

    def test_cli_external_roundtrip_with_trusted_worker(self):
        with tempfile.TemporaryDirectory() as directory:
            holdout = Path(directory) / "holdout.json"
            response = Path(directory) / "response.json"
            data, digest = freeze(fixture())
            holdout.write_bytes(data)
            command = [sys.executable, "-m", "localeguard"]
            options = ["--holdout", str(holdout), "--sha256", digest]
            request = subprocess.run(
                [*command, "holdout-request", *options], capture_output=True, check=True,
            ).stdout
            worker = subprocess.run([sys.executable, "-c", (
                "import sys; from localeguard.external_evaluation import evaluate_request;"
                "from localeguard.rules import validate;"
                "sys.stdout.buffer.write(evaluate_request(sys.stdin.buffer.read(), validate))"
            )], input=request, capture_output=True, check=True)
            response.write_bytes(worker.stdout)
            score = [*command, "score-holdout", *options, "--response", str(response)]
            self.assertEqual(json.loads(subprocess.run(score, capture_output=True, check=True).stdout)["passed"], 2)
            response.write_bytes(b'{"schema_version":1,"results":[[],[]]}')
            self.assertEqual(subprocess.run(score, capture_output=True).returncode, 1)
            response.write_bytes(b"invalid")
            rejected = subprocess.run(score, capture_output=True)
            self.assertEqual(rejected.returncode, 1)
            self.assertEqual(rejected.stdout, b"")
