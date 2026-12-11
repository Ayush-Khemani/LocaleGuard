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
    """Validate a typed invoice, raising TypeError for malformed caller input."""
    if not isinstance(invoice, Invoice):
        raise TypeError("invoice must be an Invoice")
    for field in ("country", "currency", "reference", "customer_id"):
        if not isinstance(getattr(invoice, field), str):
            raise TypeError(f"invoice.{field} must be a str")
    if not isinstance(invoice.amount, Decimal):
        raise TypeError("invoice.amount must be a Decimal")

    errors = []
    if invoice.country not in {"HU", "DE", "CZ"}:
        return ("unsupported_country",)
    finite = invoice.amount.is_finite()
    if not finite or invoice.amount <= 0:
        errors.append("invalid_amount")
    if not invoice.reference.strip():
        errors.append("missing_reference")
    if invoice.country == "HU":
        if invoice.currency != "HUF":
            errors.append("invalid_currency")
        if new_policy and finite and invoice.amount >= Decimal("100000") and not invoice.customer_id.strip():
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
