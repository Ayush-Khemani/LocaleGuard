"""Deterministic fixture evaluation and report generation."""
from .oracle import CASES
from .mutations import MUTANTS, candidate


def check(fn, cases=CASES):
    failures = []
    for case in cases:
        try:
            actual = fn(case.invoice)
            if actual != case.expected:
                failures.append({"case": case.id, "country": case.invoice.country,
                                 "expected": list(case.expected), "actual": list(actual)})
        except Exception as exc:
            failures.append({"case": case.id, "country": case.invoice.country,
                             "expected": list(case.expected), "error": type(exc).__name__})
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
