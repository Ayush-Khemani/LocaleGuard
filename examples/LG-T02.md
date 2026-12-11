# LG-T02 — Raise the HU customer ID threshold

Specification version 1. This is a fictional engineering task.

- Frozen base `cbeb57afcd164615b510a4348592354b8ede14ed`
- Targeted behavior in HU with `new_policy=True`
- Unaffected behavior in DE, CZ, unsupported countries and HU with `new_policy=False`

Start each ticket independently from the frozen base with the default policy
unless stated otherwise. The examples list country / currency / Decimal amount /
reference / customer ID. Blank means the empty string. Preserve the typed API
and all behavior outside this requirement.

Require a nonblank customer ID when a finite HU amount is at least 125000.
Use the exact Decimal amount and the existing whitespace check. Keep all other
rules and error ordering. Keep the existing behavior for nonfinite amounts.

| Input | Ordered errors |
|---|---|
| HU / HUF / 124999.99 / HU-1 / blank | empty |
| HU / HUF / 125000 / HU-1 / blank | `missing_customer_id` |
| HU / HUF / 125000 / HU-1 / customer-1 | empty |
| HU / EUR / 125000 / blank / whitespace | `missing_reference`, `invalid_currency`, `missing_customer_id` |
| HU / HUF / Infinity / HU-1 / blank | `invalid_amount` |
| DE / EUR / 125000 / DE-1 / blank | empty |
