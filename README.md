# LocaleGuard

**Verify a local change. Protect every other locale.**

[![CI](https://img.shields.io/badge/tests-unittest-blue)](tests/) [![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE) ![Stage](https://img.shields.io/badge/stage-0.1%20prototype-orange)

LocaleGuard is a reproducible engineering sandbox for testing whether changes to country-specific financial logic preserve behavior in other locales. It is designed to investigate the reliability of AI-assisted software development, using independent acceptance fixtures rather than trusting an agent's own tests.

**Current status:** working XRechnung batch comparison with a pinned KoSIT
validator, plus the original fictional calibration. The project is
independent of SAP. No AI-agent experiments have run.

## Compare real XRechnung validation outcomes

The hosted report explorer includes the public regression and generator
repair examples. It can also open a locally generated JSON report in
your browser. [Open LocaleGuard on Vercel](https://localeguard.vercel.app)

With Python 3.11+ and Java 11+, run the public-fixture demo.

```bash
python -m localeguard xrechnung-setup --toolchain private/kosit --with-fixtures
python -m localeguard xrechnung-demo --toolchain private/kosit --out private/demo-report
```

The demo returns exit 1 for an intentional regression. It writes a text
summary, normalized JSON, and the original KoSIT reports. One invoice
loses its buyer reference and fails `BR-DE-15`. Another is repaired and a
UBL invoice remains accepted. [Setup, batch comparison and exit codes](docs/XRECHNUNG.md)

## Why this matters

Enterprise applications often share common business logic across country-specific variants. A seemingly small change to a threshold, validation rule or shared function can break an unrelated locale. AI coding agents can accelerate implementation, but plausible code and passing agent-written tests do not establish correctness. LocaleGuard makes the verification boundary explicit.

Public SAP documentation describes country-specific financial functions and shared standard functionality; it provides domain motivation, **not evidence of an internal SAP defect**. See [research and evidence](docs/RESEARCH.md).

## Original synthetic calibration

Requires Python 3.11+; no API key, paid service, database, or runtime dependency needed. From the repository root:

```bash
python -m unittest discover -s tests -v
python -m localeguard benchmark --out results/seeded-baseline.json
python -m localeguard check --candidate correct
python -m localeguard check --candidate cross_country_id
```

The last command intentionally exits 1 and identifies failing cases. On systems where `python` is unavailable, use `python3` (Windows: `py -3`). Optional editable install: `python -m pip install -e .`.

Python callers pass an `Invoice` with a `Decimal` amount and string fields. Malformed records raise `TypeError`. Well-typed records return an ordered tuple of error codes.

### What you can reproduce today

| Test suite | Seeded faults detected | Correct candidate accepted |
|---|---:|---|
| Limited smoke suite (3 cases) | 1/12 (8.3%) | Yes |
| Independent acceptance suite (20 cases) | 12/12 (100%) | Yes |

These are **curated output-level fault injections**, not actual patches produced by an AI agent. The limited suite is illustrative and is not a measured representation of how Codex works. The full suite was deliberately constructed to cover these defects; scores are not generalization or productivity claims. See the [machine-readable report](results/seeded-baseline.json).

### Source mutation calibration

With Git installed, run `python -m localeguard source-benchmark --out /tmp/localeguard-source.json`.
This replays six bundled unified diffs against frozen validator source. The smoke
suite detects 0/6 and the acceptance suite detects 6/6. Both accept the unmodified
reference. Only the bundled, digest-checked artifacts are executable through
this command. [Source calibration report](results/source-calibration.json)

The report compares each candidate with the original policy and the ticket's
expected outcomes. It identifies missed HU changes and observed regressions
in unaffected locales, including the bundled DE customer-ID leak.
Add `--details` to see per-locale counts, patch paths and case outcomes in
the terminal. The option can be combined with `--out`.

The `holdout-request` and `score-holdout` commands prepare worker inputs and
score recorded responses while keeping expected outcomes on the evaluator side.
Running candidate code requires a separate approved runtime. [External evaluation](docs/EXTERNAL_EVALUATION.md)

## Demonstration

A synthetic ticket requires customer IDs on Hungarian invoices at or above a fictional threshold. German and Czech invoice validation must remain unchanged.

```mermaid
flowchart LR
    T[Synthetic change ticket] --> C[Candidate implementation]
    C --> S[Smoke checks]
    C --> O[Independent acceptance fixtures]
    O --> R[Country-by-country failures]
    S --> R
    R --> H[Human review]
```

Run `python -m localeguard check --candidate cross_country_id`. This curated defect mistakenly extends the new customer-ID rule to DE and CZ. The output shows each affected fixture, expected result and observed result, while returning a nonzero exit code for CI.

## Project layout

```text
AGENTS.md                  Codex repository instructions (start here)
PROJECT.md                 Product specification and acceptance criteria
PROGRESS.md                Current state and verification history
ROADMAP.md                 Prioritized work queue and exit criteria
README.md                  Public-facing project overview
CONTRIBUTING.md            Development and evidence standards
SECURITY.md                Security and agent-execution boundaries
CHANGELOG.md               Release history
localeguard/               Validator, independent fixtures, fault model and CLI
tests/                     Automated implementation tests
examples/                  Synthetic change tickets
results/                   Reproducible benchmark reports
docs/                      Research, architecture, evaluation and agent handoff
.github/                   CI and contribution templates
```

## Where this is going

Five versioned study tickets define visible acceptance requirements for future trials. [Synthetic change tickets](examples/README.md)

- **v0.1** Offline synthetic validator, explicit oracle, fault injection, CLI, reproducible report (implemented).
- **v0.2** Real source-level mutations, independently reviewed test fixture bundles, isolated candidate workspaces, diff analysis and patch verification.
- **v0.3** Matched-budget real Codex experiments on multiple held-out change tasks with recorded provenance and failure analysis.
- **v0.4** Portable human-review report and external reproduction instructions, then an optional simple demo UI if it adds value.

See [ROADMAP.md](ROADMAP.md) for executable work items. The roadmap prioritizes empirical evidence over a polished dashboard.

## Continue with Codex

Open this directory or a clone as the Codex workspace. Codex reads `AGENTS.md` as repository-level guidance. Every agent should inspect `PROJECT.md`, `ROADMAP.md` and `PROGRESS.md`, run the baseline, implement the next ready task and record the result. See [agent handoff](docs/AGENT_HANDOFF.md).

## Contributing & license

Contributions that add reproducible, independently verified cases are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). MIT license; verify ownership, license and naming before public release. Synthetic examples are not financial or legal advice.
