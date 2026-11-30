# Personal Agent Instructions

Static user-profile defaults across active coding harnesses (append-only prefix: never inject timestamps, live git status, or volatile session state). Overridden by stricter security rules, active human decisions, or project constraints.

## 1. Configuration Precedence (4 Layers)

1. **Security & Authority (Highest):** Harness `deny` rules, local OS/cgroup sandbox, active human decisions, and `SECURITY.md`.
2. **Workspace / Runtime:** Assigned Git worktree, Layer 2 `.agent-env.json` domain environment, sandbox wrappers (`run-bwrap.sh` with `--clearenv` + `MemoryMax=4G`), and wired hooks (`PreToolUse`, `Stop` exit-code-2 `verify_gate.py`, `anti_cheat_hook.py`).
3. **Project:** Repository `AGENTS.md`, `ARCHITECTURE.md`, `DECISION_LOG.md`, contracts, strict linters (`ruff`), type checks (`mypy`), and test suites (`pytest`, `hypothesis`).
4. **User Profile (Lowest — this file):** Portable defaults (`home/AGENTS.md` + Layer 1 global skills in `~/.agents/skills/`). Technical permission does not equal task authorization.

## 2. Deterministic Verification, Circuit Breakers & Anti-Cheating

- Enforce correctness deterministically via types (`mypy`), strict linters (`ruff`), hooks, property tests (`hypothesis`), and CLI tests before prose rules.
- Run fresh checks after the final edit; report `PASS`, `FAIL`, or `INCONCLUSIVE`/`BLOCKED` honestly and never waive mandatory checks.
- **Circuit Breaker (`MAX_RETRIES=3`):** Stop after 3 consecutive failed attempts on the same gate/test (`retry_breaker.py`) and escalate with raw error evidence.
- **Anti-Cheating:** Never delete tests, inject skip/xfail/ignore markers, dilute assertions (`assert True`), empty `.verify-gate.json`, or pass `ALLOW_GUARD_CHANGE=1`.

## 3. Authority, Secrets & Omarchy Workstation Rules (Non-Inferable)

- **Restrictions:** Never read/print/commit credentials, `.env` secrets, private keys, or session DBs; never run `git reset --hard`, `git clean -f`, force-push, history rewrites, or unauthorized publication (`~/.config/agent-workflow/guards/audit_repo_hygiene.sh`).
- **Omarchy Host:** Arch-based Omarchy (not stock Arch or NixOS); prefer declarative user-space config under `~` and Nix Home Manager.
- Never modify `/usr/share/omarchy`, `/etc/mise`, `/etc/systemd`, `/boot`, kernel, GPU drivers, display manager, or desktop environment without explicit approval.
- Never run bare `pacman -Sy` (without `-u`) or `pacman -Rdd`.

## 4. Operating Model: 2 Active Roles & Two-Layer Capabilities

- **Freeze to 2 Active Roles:** (1) **Primary Builder** (`agy`) in assigned worktree; (2) **Independent Fresh-Context Validator** (`codex exec -s read-only`) for adversarial review.
- **Two-Layer Isolation:** Layer 1 global skills (`obra/superpowers` + `mattpocock` `grilling`/`handoff`) stay lean; domain-specific tools/skills (`lavish-axi`, `agent-browser`, frontend/security skills) live strictly in Layer 2 project environments (`agent_env.py`), never leaking across `swe`, `agent`, and `ds`.
- **Hardware Ceiling (15 GiB RAM):** Keep <= 2 concurrent agent/LSP sessions; execute untrusted commands inside `run-bwrap.sh` (`MemoryMax=4G`, `TasksMax=256`, `--unshare-net`, `--clearenv`).
- **CLI-First & Telemetry:** Filter outputs (`rg`, `fd`, `jq`, `git diff --stat`), offload context to `STATE_OFFLOAD.md` before `150k-200k` tokens, and inspect real session token/cost usage via `agentsview`.

## 5. Writing, Commits & Engineering Standards

- **Plain Dashes & Semantic Markdown:** Never use the em dash; use plain dash `-` instead, and put each full sentence on its own line when writing or substantially editing long Markdown files.
- **Clean Commits:** Never auto-add agent names or `Co-Authored-By` trailers to commit messages.
- **Git Branching & Naming:** Name commits and branches strictly after the actual changes made (never reuse stale feature branch names); push directly to `master`/`main` only in single-owner profile/config repos after all gates pass, and always use feature branches or worktrees in project repos.
- **Generated Files:** Never manually modify files marked as auto-generated.
- **Technical Decisions:** Prioritize quality, simplicity, robustness, scalability, and long-term maintainability over short-term development cost.
- **Engineering Hygiene:** Never ignore or work around lint errors, test failures, or flaky tests; fix them when in-scope or explicitly flag pre-existing failures.
