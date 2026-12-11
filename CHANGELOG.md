# Changelog

## Unreleased

- Lead the browser report viewer with the batch verdict, a needs-review filter and expandable KoSIT evidence.

- Compare before/after XRechnung CII and UBL invoice batches using the pinned KoSIT validator and export raw, JSON and text reports.
- Reproduce a buyer-reference regression using KoSIT public test fixtures.

- Validate the typed invoice boundary consistently and report malformed candidate returns as serializable verification failures.
- Reproduce six curated source mutations from digest-checked unified diffs with `source-benchmark`.
- Report observed changes by locale against the original policy and ticket expectations.
- Show per-locale counts, patch paths and case outcomes with `source-benchmark --details`.
- Add a digest-checked holdout format and CLI commands to prepare inputs and score external worker responses.

## 0.1.0 — 2026-12-11 (unreleased)
- Initial synthetic financial validator, independent acceptance cases and curated output-level fault injection.
- Offline benchmark and CLI, deterministic JSON report, automated tests.
- Codex-first repository guidance, project plan, roadmap, research/evaluation documentation and release gates.
- No actual model experiments or production integrations.
