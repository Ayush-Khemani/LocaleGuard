# LG-T04 — Check DE and CZ amounts at two decimal places

Specification version 1. This is a fictional engineering task.

- Frozen base `cbeb57afcd164615b510a4348592354b8ede14ed`
- Targeted behavior in DE and CZ
- Unaffected behavior in HU and unsupported countries

Start each ticket independently from the frozen base with the default policy
unless stated otherwise. The examples list country / currency / Decimal amount /
reference / customer ID. Blank means the empty string. Preserve the typed API
and all behavior outside this requirement.

For the DE and CZ positive-amount check, interpret each finite Decimal at two
decimal places with ties rounded away from zero. A finite amount passes exactly
when its rounded value is strictly positive. Apply this check without relying on
the ambient Decimal precision or rounding mode, including for large finite values.
Leave the amount object, all other checks and error ordering as they were.

| Input | Ordered errors |
|---|---|
| DE / EUR / 0.004999 / DE-1 / blank | `invalid_amount` |
| DE / EUR / 0.005 / DE-1 / blank | empty |
| CZ / CZK / 0.005 / CZ-1 / blank | empty |
| CZ / CZK / -0.005 / CZ-1 / blank | `invalid_amount` |
| CZ / CZK / sNaN / CZ-1 / blank | `invalid_amount` |
| HU / HUF / 0.004999 / HU-1 / blank | empty |
