"""Reviewed acceptance fixtures; intentionally not derived from validator output."""
from dataclasses import dataclass
from decimal import Decimal
from .rules import Invoice

@dataclass(frozen=True)
class Case:
    id: str
    invoice: Invoice
    expected: tuple[str, ...]
    smoke: bool = False


def case(id, country, currency, amount, ref, expected=(), customer="", smoke=False):
    return Case(id, Invoice(country, currency, Decimal(amount), ref, customer), expected, smoke)

# Expected outcomes are manually specified from the synthetic ticket, not computed by validate.
CASES = (
    case("hu-smoke", "HU", "HUF", "120000", "HU-1", ("missing_customer_id",), smoke=True),
    case("hu-below", "HU", "HUF", "99999.99", "HU-1"),
    case("hu-boundary", "HU", "HUF", "100000", "HU-1", ("missing_customer_id",)),
    case("hu-present", "HU", "HUF", "120000", "HU-1", customer="customer-1"),
    case("hu-whitespace", "HU", "HUF", "100000", "HU-1", ("missing_customer_id",), customer="  "),
    case("hu-low-id", "HU", "HUF", "1", "HU-1", customer="C"),
    case("hu-currency", "HU", "EUR", "1", "HU-1", ("invalid_currency",)),
    case("de-high", "DE", "EUR", "150000", "DE-1"),
    case("de-low", "DE", "EUR", "1", "DE-1", smoke=True),
    case("de-prefix", "DE", "EUR", "1", "BAD", ("invalid_reference_prefix",)),
    case("de-currency", "DE", "HUF", "1", "DE-1", ("invalid_currency",)),
    case("cz-high", "CZ", "CZK", "150000", "CZ-1"),
    case("cz-low", "CZ", "CZK", "1", "CZ-1", smoke=True),
    case("cz-short", "CZ", "CZK", "1", "CZ", ("short_reference",)),
    case("cz-currency", "CZ", "EUR", "1", "CZ-1", ("invalid_currency",)),
    case("zero", "HU", "HUF", "0", "HU-1", ("invalid_amount",)),
    case("negative", "DE", "EUR", "-1", "DE-1", ("invalid_amount",)),
    case("nan", "CZ", "CZK", "NaN", "CZ-1", ("invalid_amount",)),
    case("blank", "HU", "HUF", "1", "  ", ("missing_reference",)),
    case("unsupported", "XX", "EUR", "1", "XX-1", ("unsupported_country",)),
)
