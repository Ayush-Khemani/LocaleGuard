"""Synthetic invoice validation. None of these rules represent actual law."""
from dataclasses import dataclass
from decimal import Decimal

@dataclass(frozen=True)
class Invoice:
    country: str
    currency: str
    amount: Decimal
    reference: str
    customer_id: str = ""


def validate(invoice: Invoice, *, new_policy: bool = True) -> tuple[str, ...]:
    errors = []
    if invoice.country not in {"HU", "DE", "CZ"}:
        return ("unsupported_country",)
    if not invoice.amount.is_finite() or invoice.amount <= 0:
        errors.append("invalid_amount")
    if not invoice.reference.strip():
        errors.append("missing_reference")
    if invoice.country == "HU":
        if invoice.currency != "HUF":
            errors.append("invalid_currency")
        if new_policy and invoice.amount.is_finite() and invoice.amount >= Decimal("100000") and not invoice.customer_id.strip():
            errors.append("missing_customer_id")
    elif invoice.country == "DE":
        if invoice.currency != "EUR":
            errors.append("invalid_currency")
        if not invoice.reference.startswith("DE-"):
            errors.append("invalid_reference_prefix")
    elif invoice.country == "CZ":
        if invoice.currency != "CZK":
            errors.append("invalid_currency")
        if len(invoice.reference.strip()) < 4:
            errors.append("short_reference")
    return tuple(errors)
