"""Deterministic fixture evaluation and report generation."""
from collections.abc import Callable, Sequence

from .oracle import CASES, Case
from .mutations import MUTANTS, candidate
from .rules import Invoice, validate

Validator = Callable[[Invoice], tuple[str, ...]]


def check(fn: Validator, cases: Sequence[Case] = CASES) -> dict:
    failures = []
    for case in cases:
        details = {"case": case.id, "country": case.invoice.country, "expected": list(case.expected)}
        try:
            actual = fn(case.invoice)
        except Exception as exc:
            failures.append({**details, "error": type(exc).__name__})
            continue
        if not isinstance(actual, tuple) or any(not isinstance(code, str) for code in actual):
            failures.append({**details, "error": "invalid_candidate_result"})
        elif actual != case.expected:
            failures.append({**details, "actual": list(actual)})
    return {"cases": len(cases), "passed": len(cases)-len(failures), "failures": failures}


def calibrate(reference: Validator, mutants: Sequence[tuple[str, Validator]]) -> dict:
    """Compare two fixture suites with a known-good reference and curated faults."""
    smoke = tuple(c for c in CASES if c.smoke)
    rows = []
    for name, fn in (("correct", reference), *mutants):
        rows.append({"candidate": name, "seeded_fault": name != "correct",
                     "smoke": check(fn, smoke), "full": check(fn)})
    summary = {}
    for mode in ("smoke", "full"):
        detected = sum(bool(r[mode]["failures"]) for r in rows if r["seeded_fault"])
        summary[mode] = {"detected": detected, "total_faults": len(mutants),
                         "mutation_score": detected / len(mutants),
                         "correct_candidate_passes": not rows[0][mode]["failures"]}
    return {"summary": summary, "candidates": rows}


def benchmark() -> dict:
    mutants = tuple((name, lambda invoice, name=name: candidate(name, invoice)) for name in MUTANTS)
    return {"schema_version": 1, "experiment": "curated_fault_injection", "ai_runs": 0,
            **calibrate(validate, mutants)}
