# Evaluation protocol

## Calibration versus empirical experiment
The shipped report is a deterministic check of deliberately seeded output defects. The smoke suite has three handpicked cases; the full suite has twenty. This establishes that the oracle can detect those particular simulated behaviors. It does not show real AI-generated defects, test generalization or time savings.

The separate source report exercises six reviewed omissions or changes in the
validator itself. Patches are ordinary unified text diffs with paths relative
to the repository root and `a/` and `b/` prefixes. The manifest identifies
the frozen commit, selected source file digest, and each patch and result
digest. All six start from the same source and are evaluated against the same
public LG-001 cases. Treat 0/6 smoke and 6/6 full as results for this catalog.
Some faults overlap conceptually with the output-level benchmark and the two
counts should not be pooled. [Artifact manifest](../localeguard/source_fixtures/manifest.json)

Source report schema 2 compares each full-suite result with the frozen
validator running with `new_policy=False`. `provenance.oracle_sha256` hashes
the ordered public cases, inputs, manually expected codes and smoke membership
as compact sorted-key JSON with Decimal amounts represented by strings.

Each locale identifies whether LG-001 targets it and counts five exclusive
outcomes. An unchanged case matches both the original and expected output.
An intended change matches the expected outcome and differs from the original.
A missed change preserves the original when a change was required. An
unintended change differs from both the original and expectation, including
within a targeted locale. Evaluation errors carry no observed behavior.
These counts apply only to the fixture inputs in the report.

## Proposed matched study (not run)

The [pilot draft](PILOT_DRAFT.md) records the proposed first operational round.
See the [external evaluation protocol](EXTERNAL_EVALUATION.md) for private
fixture review, worker messages and runtime acceptance evidence.
1. Create at least 4–6 versioned synthetic tickets across several locale changes, including threshold, shared rounding, reference parsing and cross-country isolation. Each starts from a frozen base commit and contains explicit acceptance criteria.
2. Have a separate reviewer prepare oracle cases and holdouts. Freeze hashes before agent runs. Store holdouts outside each agent workspace, restrict access, and record public-data contamination risk. Do not tune the holdout after observing treatment results.
3. Define two arms: baseline = same agent with ticket, repository and ordinary visible tests; treatment = same agent plus LocaleGuard visible verification context and workflow. Give both arms identical time/token limits, model, tools, task commit and comparable visible requirements. If treatment receives extra information, describe that explicitly.
4. Randomize/counterbalance run order. Use fresh workspaces and sessions, at least three repeats per task/arm if approved resources allow. Preregister sample size, stop rule, budget, and primary metric before starting.
5. Run external hidden evaluator only after submission, without allowing the agent to edit it. Apply patches in disposable isolated workspaces, with reviewed changes and bounded execution. Preserve original patches, logs, manifest, evaluator hash and result.
6. Record all outcomes including timeouts, parse failures, invalid patches and cases where the agent cannot complete. Do not omit failures. Redact secrets before publication; keep originals private when necessary.

## Metrics
Primary: task success rate = patches passing all independent acceptance cases / all attempted tasks. Secondary: unaffected-locale regression rate; target rule failure rate; false accept/reject on known fixtures; elapsed wall time; tokens/cost where reported; human corrections; failure taxonomy. Report denominators and missing values, not just percentages. Small samples are descriptive, not proof of significance. Do not conflate token cost with wall-clock time or simulated fault detection with observed agent performance.

## Run manifest
`examples/run-manifest.template.json` is a template, not a completed run. Include task and evaluator hashes, agent version, exact prompt artifact, tool permissions, budget, environment, trial ID, timestamps, exit status, patch hash, outcome and limitations. Use UTC timestamps. Avoid secrets in commands or artifacts.

## Analysis and release
Report per-task/arm paired results, variability, example failed diffs, why tests did or did not catch them, and threats to validity (synthetic domain, test design bias, model drift, contamination, limited sample). A null or negative result is valid. Archive reproducibility instructions with the exact code version. No claims of actual SAP impact.
