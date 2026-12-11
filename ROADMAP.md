# Roadmap and persistent task queue

Statuses: DONE, READY, IN_PROGRESS, BLOCKED, TODO. Only work on READY items or explicitly authorized tasks. Reassess dependencies at every handoff. A completed task must have evidence in PROGRESS.md.

| ID | Priority | Status | Task | Acceptance / dependency |
|---|---|---|---|---|
| LG-001 | P0 | DONE | Offline baseline validator, oracle, CLI, seeded faults | Six automated tests and report |
| LG-002 | P0 | READY | Independent code review and fixture robustness | Review type/error edge cases, add tests; deterministic JSON regeneration |
| LG-003 | P0 | READY | Create 4–6 distinct synthetic change tickets | Each versioned specification has targeted and unaffected locales, no real-law claims |
| LG-004 | P0 | TODO | Source-level mutants and patch format | Depends LG-002/003; reviewed diffs mutate actual source, not output wrappers |
| LG-005 | P0 | TODO | External evaluator and isolated candidate workspace | Depends LG-004; no secrets/network, timeout, resource limits, candidate cannot edit oracle; approve execution boundary |
| LG-006 | P0 | TODO | Independent holdout fixture design | Depends LG-003; separate author/review process, private holdout snapshot and hash |
| LG-007 | P1 | TODO | Change impact reporting | Depends LG-004; compare per-locale behavior and report target vs unintended changes |
| LG-008 | P1 | TODO | Pre-register matched agent experiment | Depends LG-003/005/006; choose actual model/settings, prompts, repetitions and budget, review before runs |
| LG-009 | P1 | BLOCKED | Execute real Codex trials | Requires LG-008, user authorization, actual access/approved spend; no simulated substitution |
| LG-010 | P1 | TODO | Publish results with raw evidence and limitations | Depends LG-009; include all trials, denominators, failure types, sanitized logs |
| LG-011 | P2 | TODO | Human-friendly diff/report renderer | Depends LG-007; only add UI if review usability improves |
| LG-012 | P1 | TODO | Reproduction and OSS release review | Independent clean clone run, license/name review, CI, no secrets; explicit approval to publish |

## Next session
Start LG-002. In parallel, a separate worktree can implement LG-003. If actual Codex execution is unavailable, continue local calibration and evaluator design, record blocker, and do not mislabel data. Do not prioritize an elaborate UI over the experiment.

## Release gates
- v0.2: true source-level patch verification plus held-out tests and isolation review.
- v0.3: real matched agent runs, reproducible provenance and transparent limitations.
- v0.4: clear demo and public-release review. Version numbers are targets, not promises.
