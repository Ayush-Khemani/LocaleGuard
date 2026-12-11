"""Summarize candidate behavior against the original policy and ticket outcomes."""
from collections.abc import Mapping, Sequence

from .oracle import Case


def change_impact(
    cases: Sequence[Case],
    original: Mapping[str, tuple[str, ...]],
    verification: dict,
    target_locales: frozenset[str],
) -> dict:
    failures = {failure["case"]: failure for failure in verification["failures"]}
    locales = {}
    changes = []
    for case in cases:
        country = case.invoice.country
        if country not in locales:
            locales[country] = {
                "targeted": country in target_locales,
                "cases": 0,
                "unchanged": 0,
                "intended_changes": 0,
                "missed_changes": 0,
                "unintended_changes": 0,
                "evaluation_errors": 0,
            }
        counts = locales[country]
        counts["cases"] += 1
        before = list(original[case.id])
        expected = list(case.expected)
        details = {"case": case.id, "country": country, "before": before, "expected": expected}
        failure = failures.get(case.id)
        if failure and "error" in failure:
            details["error"] = failure["error"]
            status = "evaluation_errors"
        else:
            actual = failure["actual"] if failure else expected
            details["actual"] = actual
            if actual == before:
                status = "unchanged" if expected == before else "missed_changes"
            else:
                status = "intended_changes" if actual == expected else "unintended_changes"
        counts[status] += 1
        if status != "unchanged":
            changes.append({**details, "classification": status})
    return {"locales": locales, "changes": changes}
