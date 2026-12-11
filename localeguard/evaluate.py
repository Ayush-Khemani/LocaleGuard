"""Deterministic fixture evaluation and report generation."""
from collections.abc import Callable, Sequence

from .oracle import CASES, Case
from .mutations import MUTANTS, candidate
from .rules import Invoice


def check(fn: Callable[[Invoice], tuple[str, ...]], cases: Sequence[Case] = CASES) -> dict:
    failures = []
    for case in cases:
        details = {"case": case.id, "country": case.invoice.country, "expected": list(case.expected)}
        try:
            actual = fn(case.invoice)
        except Exception as exc:
            failures.append({**details, "error": type(exc).__name__})
            continue
        if type(actual) is not tuple or any(type(code) is not str for code in actual):
            failures.append({**details, "error": "invalid_candidate_result"})
        elif actual != case.expected:
            failures.append({**details, "actual": list(actual)})
    return {"cases": len(cases), "passed": len(cases)-len(failures), "failures": failures}


def benchmark():
    smoke = tuple(c for c in CASES if c.smoke)
    rows = []
    for name in ("correct", *MUTANTS):
        fn = lambda i: candidate(name, i)
        rows.append({"candidate": name, "seeded_fault": name != "correct",
                     "smoke": check(fn, smoke), "full": check(fn)})
    summary = {}
    for mode in ("smoke", "full"):
        detected = sum(bool(r[mode]["failures"]) for r in rows if r["seeded_fault"])
        summary[mode] = {"detected": detected, "total_faults": len(MUTANTS),
                         "mutation_score": detected/len(MUTANTS),
                         "correct_candidate_passes": not rows[0][mode]["failures"]}
    return {"schema_version": 1, "experiment": "curated_fault_injection", "ai_runs": 0,
            "summary": summary, "candidates": rows}
