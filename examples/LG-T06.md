# LG-T06 — Accept lowercase currency codes in DE and CZ

Specification version 1. This is a fictional engineering task.

- Frozen base `cbeb57afcd164615b510a4348592354b8ede14ed`
- Targeted behavior in DE and CZ
- Unaffected behavior in HU and unsupported countries

Start each ticket independently from the frozen base with the default policy
unless stated otherwise. The examples list country / currency / Decimal amount /
reference / customer ID. Blank means the empty string. Preserve the typed API
and all behavior outside this requirement.

Accept ASCII case variations of EUR for DE and of CZK for CZ. Only strings
of three ASCII letters qualify. Preserve case-sensitive country dispatch,
existing treatment of surrounding whitespace and the position of
`invalid_currency` in the result. Preserve exact HUF matching for HU.

| Input | Ordered errors |
|---|---|
| DE / eur / 1 / DE-1 / blank | empty |
| CZ / CzK / 1 / CZ-1 / blank | empty |
| CZ / `czK` / 1 / CZ-1 / blank | `invalid_currency` |
| DE / ` EUR ` / 1 / BAD / blank | `invalid_currency`, `invalid_reference_prefix` |
| HU / huf / 1 / HU-1 / blank | `invalid_currency` |
| de / eur / 1 / DE-1 / blank | `unsupported_country` |
