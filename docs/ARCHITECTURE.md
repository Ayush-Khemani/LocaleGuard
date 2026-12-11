# Architecture

The XRechnung path uses `kosit.py` for artifact verification and structured
report parsing and `xrechnung.py` for local batch staging, matching, JVM
lifecycle and report rendering. Both sides use one verified KoSIT runtime.
The verdict follows each report's acceptance decision. The old synthetic
calibration uses the separate modules described below.

The CLI runs a pure validator against independent fixture expectations and writes a JSON report. The output-level calibration wraps the reference validator to emulate specific faults. The source calibration changes the validator itself using a fixed catalog of unified diffs.

## Boundaries
- `rules.py` defines domain logic and the typed input record. `validate` raises `TypeError` on a malformed record or field. A well-typed invoice receives an ordered tuple of domain errors, including `invalid_amount` for any nonfinite Decimal. Unsupported countries short-circuit domain validation. JSON parsing remains future work.
- `oracle.py`: requirements-derived fixture outcomes; keep separate from implementation. Fixture ordering of error codes is part of the current contract.
- `mutations.py`: trusted, curated output defects for calibration only.
- `evaluate.py` compares expected and actual error tuples. It reports exceptions by type and rejects malformed return values with `invalid_candidate_result`.
- `source_calibration.py` verifies the bundled catalog, frozen source, patches and resulting source by SHA-256. It applies each patch from the same base in a fresh temporary directory. It adapts the independent evaluator's invoice record to the frozen candidate's typed record.
- `impact.py` compares full-suite outcomes with the frozen original policy and the manually specified acceptance results. It retains before, expected and actual output for each observed or required change and reports evaluator failures separately.
- `cli.py` accepts built-in candidate IDs and output paths. The source command runs bundled calibration only.

## Future isolation design

The host-side request and scoring protocol now keeps acceptance expectations
outside the worker payload. The isolated execution backend is still pending.
[Protocol and runtime acceptance](EXTERNAL_EVALUATION.md)
Use a disposable workspace per trial with the frozen source snapshot and visible tests. A separately managed evaluator holds expected outputs and executes the reviewed candidate with minimal filesystem permissions, no secrets, no network, resource/time limits and explicit operator approval. Export only a structured result and sanitized diff. Do not assume a subprocess alone is a security sandbox. Document the threat model before building a runner.

## Design tradeoffs
Standard library keeps reproduction easy; no UI or paid model SDK at baseline. Decimal prevents binary floating point surprises. Synthetic rules avoid false legal claims. Independent tests can still be biased or incomplete; empirical holdouts and transparent reporting are required.
