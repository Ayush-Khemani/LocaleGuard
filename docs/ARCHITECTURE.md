# Architecture

Current design: pure validator -> independent fixture evaluator -> JSON report -> CLI exit code. The seeded mutation module wraps the reference validator to emulate specific faulty outputs; it does not mutate source files. This is a deliberate minimal calibration design.

## Boundaries
- `rules.py`: domain logic and input record. Typed caller contract assumes Invoice with Decimal amount and strings. Robust untrusted JSON parsing remains future work.
- `oracle.py`: requirements-derived fixture outcomes; keep separate from implementation. Fixture ordering of error codes is part of the current contract.
- `mutations.py`: trusted, curated output defects for calibration only.
- `evaluate.py`: checks expected vs actual and records exception type; does not execute untrusted files.
- `cli.py`: known candidate IDs only, no dynamic imports or shell commands supplied by users.

## Future isolation design
Use a disposable workspace per trial with the frozen source snapshot and visible tests. A separately managed evaluator holds expected outputs and executes the reviewed candidate with minimal filesystem permissions, no secrets, no network, resource/time limits and explicit operator approval. Export only a structured result and sanitized diff. Do not assume a subprocess alone is a security sandbox. Document the threat model before building a runner.

## Design tradeoffs
Standard library keeps reproduction easy; no UI or paid model SDK at baseline. Decimal prevents binary floating point surprises. Synthetic rules avoid false legal claims. Independent tests can still be biased or incomplete; empirical holdouts and transparent reporting are required.
