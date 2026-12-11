# Architecture decision record

## ADR-001 — synthetic domain and explicit oracle (accepted)
Avoid real legal/tax assertions, proprietary systems, and candidate-generated ground truth. Use fictional HU/DE/CZ business rules and explicitly authored fixture outcomes. Tradeoff: synthetic realism is limited.

## ADR-002 — offline standard-library baseline (accepted)
No paid model or external dependencies in v0.1; easier reproduction and security review. Tradeoff: no real-agent experiments until later.

## ADR-003 — output-level fault calibration before source patches (accepted)
Start with trusted curated faulty functions. Label results honestly. Move to source-level changes and isolated workspaces before measuring agent output.

## ADR-004 — repository-based state (accepted)
Track durable specs, queue and progress in Git rather than relying on chat memory. Public release and remote synchronization require owner authorization. Proposed license MIT, final ownership review pending.

## ADR-005 — separate worker inputs from the trusted oracle (accepted)

The worker receives ordered invoice inputs after submission. The trusted
evaluator retains IDs, expected codes and the fixture digest, and validates
the recorded response before scoring. The protocol is separate from the
runtime so its tests require only trusted public fixtures. The runtime
must independently enforce isolation and bound resources during output
capture. [External evaluation](EXTERNAL_EVALUATION.md)

## ADR-006 — XRechnung regression checking as the primary product (accepted)

Use the maintained KoSIT validator and configuration as the authority for
invoice acceptance. LocaleGuard compares findings across releases and keeps
raw evidence. A public XRechnung demonstration precedes any AI experiment.
Preserve the original synthetic calibration and do not pool its results with
the new workflow. [Direction handoff](CODEX_HANDOFF_2026-12-11.md)
