# LG-T03 — Allow outer whitespace on DE references

Specification version 1. This is a fictional engineering task.

- Frozen base `cbeb57afcd164615b510a4348592354b8ede14ed`
- Targeted behavior in DE
- Unaffected behavior in HU, CZ and unsupported countries

Start each ticket independently from the frozen base with the default policy
unless stated otherwise. The examples list country / currency / Decimal amount /
reference / customer ID. Blank means the empty string. Preserve the typed API
and all behavior outside this requirement.

Trim surrounding whitespace using Python's string `strip()` before checking the
DE reference prefix. The prefix remains case-sensitive and must start at the first
character after trimming. The shared blank-reference check and existing ordering
of errors still apply.

| Input | Ordered errors |
|---|---|
| DE / EUR / 1 / ` DE-1 ` / blank | empty |
| DE / EUR / 1 / ` de-1 ` / blank | `invalid_reference_prefix` |
| DE / EUR / 1 / `X DE-1` / blank | `invalid_reference_prefix` |
| DE / EUR / 1 / whitespace / blank | `missing_reference`, `invalid_reference_prefix` |
| CZ / CZK / 1 / ` ABC ` / blank | `short_reference` |
