# LG-T05 — Cap the length of trimmed CZ references

Specification version 1. This is a fictional engineering task.

- Frozen base `cbeb57afcd164615b510a4348592354b8ede14ed`
- Targeted behavior in CZ
- Unaffected behavior in HU, DE and unsupported countries

Start each ticket independently from the frozen base with the default policy
unless stated otherwise. The examples list country / currency / Decimal amount /
reference / customer ID. Blank means the empty string. Preserve the typed API
and all behavior outside this requirement.

Require between four and twelve Unicode code points after the existing
whitespace trimming. Append `long_reference` in the same position as
`short_reference` for lengths over twelve. Keep the existing blank-reference
and short-reference errors and their order. Internal spaces count toward length.

| Input | Ordered errors |
|---|---|
| CZ / CZK / 1 / ` 123456789012 ` / blank | empty |
| CZ / CZK / 1 / `1234567890123` / blank | `long_reference` |
| CZ / EUR / 1 / `1234567890123` / blank | `invalid_currency`, `long_reference` |
| CZ / CZK / 1 / whitespace / blank | `missing_reference`, `short_reference` |
| DE / EUR / 1 / `DE-1234567890123` / blank | empty |
