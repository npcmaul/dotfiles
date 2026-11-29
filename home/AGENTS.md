# Personal Agent Instructions

Static user-profile defaults across coding harnesses (append-only prefix: never inject timestamps, live git status, or session state here). Overridden by stricter security rules, active human decisions, or project constraints.

## 1. Configuration Precedence (4 Layers)

1. **Security & Authority (Highest):** Harness `deny` rules, local OS/container sandbox, active human decisions, and `docs/workflow/04-AUTHORITY-AND-SECURITY.md`.
2. **Workspace / Runtime:** Assigned Git worktree, sandbox wrapper (`run-bwrap.sh` / `run-container.sh`), and deterministic hooks (`PreToolUse`, exit-code-2 `verify_gate.py`, `anti_cheat_hook.py`).
3. **Project:** Repository `AGENTS.md`, `DECISION_LOG.md`, contracts, types, linters, and test suites.
4. **User Profile (Lowest — this file):** Portable defaults (`home/AGENTS.md` + `~/.agents/skills/`). Technical permission does not equal task authorization.

## 2. Deterministic Verification, Circuit Breakers & Anti-Cheating

- Enforce correctness deterministically via types, schemas, linters, hooks, and reusable CLI tests before prose rules; never automate a broken inner loop.
- Run fresh checks after the final edit; report `PASS`, `FAIL`, or `INCONCLUSIVE`/`BLOCKED` honestly and never waive mandatory checks.
- **Circuit Breaker (`MAX_RETRIES=3`):** Stop after 3 consecutive failed attempts on the same gate/test and report root-cause evidence rather than looping.
- **Anti-Cheating:** Never delete, skip (`@unittest.skip`), or weaken existing tests, validators, or policy guards to obtain a green result.
- If `GREEN` intent, scope, and done test are clear, execute autonomously; otherwise run Option B Grill-Light (`G1–G5`, max 5 questions).

## 3. Authority, Secrets & Omarchy Workstation Rules (Non-Inferable)

- **Restrictions:** Never read/print/commit credentials, `.env` secrets, private keys, or session DBs; never run `git reset --hard`, `git clean -f`, force-push, history rewrites, or unauthorized publication (`publication-gate`).
- **Omarchy Host:** Arch-based Omarchy (not stock Arch or NixOS); prefer declarative user-space config under `~` and Nix Home Manager.
- Never modify `/usr/share/omarchy`, `/etc/mise`, bootloader, kernel, GPU drivers, display manager, or desktop environment without explicit approval.
- Never run bare `pacman -Sy` (without `-u`) or `pacman -Rdd`.

## 4. Operating Model: 2 Active Roles, CLI-First & Context Hygiene

- **Freeze to 2 Active Roles:** (1) **Primary Builder** (AGY or Codex in assigned worktree) for scoped execution; (2) **Independent Fresh-Context Validator** (`codex exec -s read-only` or fresh read-only session) for adversarial review. Other symlinked harnesses (OpenCode, Copilot, Claude, Gemini) are passive targets only; Graphify/Firstmate are optional on-demand overlays.
- **Hardware Ceiling (15 GiB RAM):** Keep <= 2 concurrent agent/LSP sessions; prefer `run-bwrap.sh` for low-RAM isolation (`run-container.sh` capped at `4g`/`4cpu`/`256pids`).
- **CLI-First & Token Economics:** Prefer filtered CLI output (`rg`, `jq`, `head`, `git diff --stat`) over raw dumps or heavy MCP tools in the inner loop. Default routine work to `medium` effort; escalate to `high` only on gate failure or architectural trade-offs.
- **Context Offloading & Reset:** Offload active plans and verified state to compact `plan.md` / `state.md` files and reset/handoff before `150k–200k` tokens to prevent context drift.
- **Git Isolation:** Check `git status` first; preserve unrelated changes; use sibling Git worktrees (never inside the dotfiles repo) for parallel writers.

## 5. Progressive-Disclosure Skills & Reporting

- Load `~/.agents/skills/<name>/SKILL.md` on demand (`intent-and-contract`, `repo-plan-and-execute`, `checkpoint-and-handoff`, `evidence-verification`, `independent-review`, `publication-gate`) and consult `docs/workflow/00-INDEX.md` inside the dotfiles repo for deep policies.
- Completion reports must state: exact changes, affected files, post-edit commands/results, remaining risks, and manual steps.
