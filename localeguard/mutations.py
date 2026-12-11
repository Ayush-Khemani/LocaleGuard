"""Curated fault injections: simulated candidate defects, NOT AI-generated patches."""
from decimal import Decimal
from .rules import Invoice, validate

MUTANTS = (
    "threshold_exclusive", "threshold_too_low", "threshold_too_high", "missing_id_rule",
    "whitespace_id_accepted", "id_always_required", "cross_country_id", "german_currency_leak",
    "czech_prefix_removed", "negative_amount_accepted", "reference_check_removed", "unsupported_accepted",
)

def candidate(name: str, i: Invoice) -> tuple[str, ...]:
    if name == "correct":
        return validate(i)
    if name not in MUTANTS:
        raise ValueError(f"unknown candidate: {name}")
    errors = list(validate(i))
    def remove(code):
        if code in errors:
            errors.remove(code)
    def add(code):
        if code not in errors:
            errors.append(code)
    finite = i.amount.is_finite()
    if name == "threshold_exclusive" and i.country == "HU" and finite and i.amount == Decimal("100000"):
        remove("missing_customer_id")
    elif name == "threshold_too_low" and i.country == "HU" and finite and i.amount >= Decimal("99999") and not i.customer_id.strip():
        add("missing_customer_id")
    elif name == "threshold_too_high" and i.country == "HU" and finite and i.amount < Decimal("110000"):
        remove("missing_customer_id")
    elif name == "missing_id_rule":
        remove("missing_customer_id")
    elif name == "whitespace_id_accepted" and i.customer_id:
        remove("missing_customer_id")
    elif name == "id_always_required" and i.country == "HU" and not i.customer_id.strip():
        add("missing_customer_id")
    elif name == "cross_country_id" and i.country in {"DE", "CZ"} and finite and i.amount >= Decimal("100000") and not i.customer_id.strip():
        add("missing_customer_id")
    elif name == "german_currency_leak" and i.country == "DE" and i.currency == "HUF":
        remove("invalid_currency")
    elif name == "czech_prefix_removed":
        remove("short_reference")
    elif name == "negative_amount_accepted" and finite and i.amount < 0:
        remove("invalid_amount")
    elif name == "reference_check_removed":
        remove("missing_reference")
    elif name == "unsupported_accepted":
        remove("unsupported_country")
    return tuple(errors)
