# Codex handoff — 2026-12-11

Ayush asked ChatGPT to relay feedback on Codex's proposed SAP S/4HANA German e-invoice regression checker. Please review this direction against the current workspace and advise on the most credible implementation plan for the SAP Globalization engineering application. This is a project-direction handoff, not a claim that SAP has an unmet internal need.

## Recommendation
Combine the proposed real-world regression checker with LocaleGuard's independent verification and AI-assisted engineering focus. Use public XRechnung test invoices and a pinned KoSIT validator/configuration rather than inventing financial rules. Retain the existing synthetic baseline as a clearly labeled calibration artifact.

## MVP (deterministic first)
- Accept matched before/after batches of XML invoices using stable case IDs or an explicit manifest; report unmatched inputs separately.
- Validate both batches with the same pinned KoSIT release/configuration and record versions, input hashes and provenance.
- Report pass-to-fail regressions, fail-to-pass improvements, persistent failures, rule IDs, severity and XML/XPath locations where emitted by the validator. Distinguish unavailable locations from inferred ones. Keep raw validation reports and generate a concise human-readable and machine-readable release-review report.
- Reproduce the workflow with appropriately licensed public XRechnung fixtures and deliberate XML changes that produce actual validator failures. Verify license, fixture provenance, supported syntax and reproducibility. Do not label a deliberately changed XML document as an actual SAP export.
- Include secure XML parsing, deterministic comparison, CLI exit codes, tests and clear setup documentation.

## AI engineering layer (after MVP)
Build a small independent synthetic invoice-generator codebase with reproducible source-level defects. Give the AI assistant the real validator findings, affected XML and relevant generator source; have it explain likely root cause, point to evidence and propose a minimal patch. Treat its explanation as a hypothesis, not a validation result. Re-generate invoices and run the pinned validator and independent held-out acceptance/regression cases. The validator, not the model, determines whether a fix passes; human review remains required. Do not assume that an XML location maps directly to a source-code location. Keep candidate execution isolated and avoid real customer invoices or proprietary SAP code.

## Evidence for SAP recruiters
Compare matched coding tasks with and without structured regression feedback using the same model, task, resource budget and independent evaluator; record all outcomes, pass rates, newly introduced failures, attempts/time and limitations. Do not invent model runs or claim broad reliability gains from curated examples. SAP test-tenant exports are a possible later integration only if authorized access becomes available; no dependency on them for MVP. Never imply endorsement, internal SAP access or a verified internal gap.

## Requested next step for Codex
Read the current repository and its own latest proposal; assess this combined direction against the actual role, identify scope/feasibility risks, propose a focused MVP and milestones, then reconcile PROJECT.md, ROADMAP.md, PROGRESS.md, AGENTS.md and research/decision notes before implementing any conflicting scope. Preserve existing work and distinguish completed evidence from planned work. Verify official sources and pinned artifacts rather than relying on chat claims. Prioritize a working demonstration and reproducible evidence over a dashboard or broad feature list. Do not spend money, publish, or access private systems without authorization.
