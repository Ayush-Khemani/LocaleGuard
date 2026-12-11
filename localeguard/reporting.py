"""Terminal rendering for the bundled source calibration."""

OUTCOME_LABELS = {
    "intended_changes": "intended change",
    "missed_changes": "missed change",
    "unintended_changes": "unintended change",
    "evaluation_errors": "evaluation error",
}


def _codes(codes: list[str]) -> str:
    return ", ".join(codes) or "no errors"


def render_source_details(report: dict) -> str:
    sections = []
    for candidate in report["candidates"]:
        name = candidate["candidate"]
        full = candidate["full"]
        lines = [f"{name} ({full['passed']}/{full['cases']} full-suite cases passed)"]
        if candidate["seeded_fault"]:
            lines.append(f"  Patch  localeguard/source_fixtures/{name}.patch")
        for country, counts in candidate["impact"]["locales"].items():
            role = "targeted" if counts["targeted"] else "unaffected"
            outcomes = [f"{counts['unchanged']} unchanged"]
            outcomes.extend(
                f"{counts[key]} {label}{'s' if counts[key] != 1 else ''}"
                for key, label in OUTCOME_LABELS.items() if counts[key]
            )
            case_count = counts["cases"]
            lines.append(f"  {country} ({role}, {case_count} case{'s' if case_count != 1 else ''})"
                         f"  {', '.join(outcomes)}")
        for change in candidate["impact"]["changes"]:
            classification = change["classification"]
            if classification == "intended_changes" and candidate["seeded_fault"]:
                continue
            actual = change["error"] if "error" in change else _codes(change["actual"])
            lines.append(
                f"    {change['case']} ({OUTCOME_LABELS[classification]})"
                f"  before [{_codes(change['before'])}]"
                f"  expected [{_codes(change['expected'])}]  actual [{actual}]"
            )
        sections.append("\n".join(lines))
    return "\n\n".join(sections)
