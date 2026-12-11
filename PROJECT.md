# LocaleGuard — project specification

## Product direction
Compare matched before and after batches of German XRechnung invoice XML from a mapping or generator change. Use a single pinned KoSIT release for both sides. Report transitions, unmatched inputs, validation findings and provenance. The first demonstration uses KoSIT public fixtures and deliberate XML edits. Actual SAP test-tenant exports are a possible later verification step with authorized access.

The standards-based checker is the primary product. The fictional validator below is the original calibration. After the deterministic checker works, one controlled generator defect can test whether structured validator feedback helps an agent propose a fix. That requires an independent acceptance evaluator and an approved candidate execution environment.

## Problem and hypothesis
Shared financial validation code can accidentally alter country-specific behavior. Hypothesis: an AI-assisted workflow with independently specified acceptance tests and explicit locale isolation can detect more invalid candidate changes than a conventional agent workflow under comparable constraints. This is an investigation, not a demonstrated improvement yet.

## Audience
Software engineers, maintainers of localized applications, AI tooling researchers, and reviewers who need evidence that candidate changes are correct. Independent public portfolio project; no proprietary integrations.

## Product contract
An engineer selects a versioned synthetic ticket, creates a candidate patch, and requests verification. LocaleGuard reports which cases fail, whether an unchanged locale regressed, and whether a candidate is acceptable under the declared oracle. Reports must be machine-readable, reproducible and human-auditable. In the future real agents propose patches in isolated workspaces; human reviewers retain approval authority.

## Current v0.1
- Pure Python validator for HU/DE/CZ with shared currency/reference/amount checks and fictional country rules.
- Ticket LG-001: require a nonblank customer ID on HU invoices at or above 100000 synthetic currency units; DE and CZ behavior remains unchanged.
- 20 independently stated acceptance cases; three illustrative smoke cases; 12 curated faulty-output candidates and one correct reference candidate.
- CLI `benchmark [--out FILE]` and `check [--candidate NAME]` with detailed failures and stable exit codes.
- No network, database, LLM invocation, external candidate runner or API credentials.
- Five versioned candidate-change specifications share a frozen base. Their examples are visible requirements for future study arms. [Synthetic change tickets](examples/README.md)
- A separate source benchmark replays six bundled unified diffs, validates artifact digests and measures the same public fixture suites. Git is required for this command.
- The external evaluation protocol prepares holdout inputs and scores recorded worker responses. Candidate execution and private trial fixtures remain pending.

## Non-goals
Legal certification, SAP tenant integration in the MVP, ABAP replacement, production invoice processing, autonomous deployment and a generic chatbot are outside this scope.

## Requirements and acceptance
| ID | Requirement | Acceptance evidence |
|---|---|---|
| R1 | Locale rules remain explicit | Reference validator tests pass; non-HU behavior unchanged for LG-001 |
| R2 | Independent oracle | Cases have manually stated outcomes and are not computed from candidate |
| R3 | Failure reporting | Per-case expected/actual/error and locale; failures produce exit 1 |
| R4 | Reproducibility | Same fixture inputs produce same JSON; all tests run without API keys |
| R5 | Fault calibration | Correct reference passes and all curated mutants are checked; report exact denominator |
| R6 | Real patch workflow (future) | Versioned candidate diff, isolated execution, independently authored hidden checks |
| R7 | Matched agent experiment (future) | Preregistered conditions, budget, provenance, all outcomes and limitations |
| R8 | OSS release (future) | Approved license/name, docs, CI, no private artifacts, independent reproduction |

## Architecture
`rules` defines candidate-compatible domain API; `oracle` declares expected outcomes; `mutations` supplies deterministic calibration; `evaluate` executes trusted fixture candidates and produces JSON; `cli` handles command interface. For real patch work, introduce a workspace runner outside the candidate repository and a versioned evaluator artifact. Do not allow arbitrary plugin loading into the current host CLI.

## Data model
Invoice: country, currency, Decimal amount, reference, customer_id. Validator returns ordered tuple of stable error codes. Fixture: unique case ID, invoice, expected errors, smoke membership. Result: candidate name, seeded-fault marker, counts, failures. Report: schema version, experiment type, ai_runs, per-suite detection count and mutation score.

## Delivery strategy
First establish reliable calibration, then implement genuine source patches and independent holdouts, then conduct real matched experiments. A small rigorous benchmark with negative findings is preferable to a feature-rich product with unsupported claims. See ROADMAP.md for task dependencies and milestones.
