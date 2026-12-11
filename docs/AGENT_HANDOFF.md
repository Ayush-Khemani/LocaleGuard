# Codex and multi-agent handoff

## One repository, not one chat
Keep root `AGENTS.md`, `PROJECT.md`, `PROGRESS.md`, `ROADMAP.md` and `docs/` tracked in Git. All Codex sessions should open the same repo or a current clone. A normal ChatGPT chat does not automatically access files on your computer; use the authorized GitHub connection. Git is the durable synchronization layer.

### Start locally or in Codex
Open the private repository https://github.com/Ayush-Khemani/LocaleGuard in Codex, or clone it locally with your authenticated GitHub client. Run the baseline commands and use this prompt:

> Read AGENTS.md, PROJECT.md, PROGRESS.md and ROADMAP.md. Inspect the repository and verify the baseline. Implement the highest-priority READY item with tests and evidence, update the progress/roadmap, then continue to the next safe ready item within the authorized session. If blocked, record the reason and move to independent work. Do not fabricate results, spend money, push, publish or execute untrusted code without approval. Finish with a reproducible handoff.

### Synchronize across devices
The private GitHub repository is the source of truth. Connect GitHub to Codex/ChatGPT where supported and authorized. Use `git pull --ff-only` before starting a new session when no local divergence exists; inspect local changes first. Push reviewed commits only when authorized. Never put tokens in URLs or tracked configuration.

A local handoff can use an incremental Git bundle when remote synchronization
is pending. In a clone containing the bundle's prerequisite commit, run
`git bundle verify <bundle>`, then `git fetch <bundle> <branch>:refs/heads/<branch>`.
Switch to that branch and read `PROGRESS.md` before starting work.

### Parallel work
Use separate worktrees/branches and distinct task IDs. A coordinator updates shared status when changes are reviewed. Keep raw experiments private, and freeze evaluator artifacts outside candidate worktrees. Merge intentionally; no agent may silently overwrite another's changes.

### Continue indefinitely? Not literally.
An agent only works while a session or explicitly authorized automation is active. The roadmap, state log and acceptance criteria allow successive agents to pick up work without losing context. They do not create background execution or permission to bypass resource limits.
