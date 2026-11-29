# Architecture Specification (v4 Two-Layer Platform)

This document specifies the two-layer capability architecture, red-team hardened security controls, upstream skill migrations, and domain isolation rules of `npcmaul/dotfiles`.

---

## 1. Two-Layer Capability Architecture

### Layer 1 — Global Profile (`home.nix`)
Contains only cross-domain primitives:
- **Runtime & Verification:** `python3` (`pytest`, `mypy`, `hypothesis`, `duckdb`, `polars`), `ruff` (`E,F,W,B,S,I,UP`), `duckdb` CLI, `sqlite`, `ripgrep`, `fd`, `jq`, `gitleaks`, `tmux`, and **`agentsview` (`v0.48.0`)** for real coding-agent transcript & token analytics.
- **2 Active Harnesses (Directly Wired):**
  - **Antigravity (`agy` — Primary Builder):** `~/.gemini/AGENTS.md`, `~/.gemini/config/skills.json`, `~/.gemini/config/hooks.json` (`PreToolUse` + `Stop`).
  - **Codex CLI (`codex` — Independent Fresh-Context Validator):** `~/.codex/AGENTS.md`, `~/.codex/rules/default.rules`, and **directly wired `~/.codex/hooks.json`** (`PreToolUse` + `Stop`).
- **7 Lean Global Skills (Migrated, Zero Legacy Duplicates, Zero Overlap):**
  - `obra/superpowers` (`MIT`, 5 universal skills): `test-driven-development`, `systematic-debugging`, `verification-before-completion` (integrated with `verify_gate.py`), `requesting-code-review`, `finishing-a-development-branch` (integrated with `audit_repo_hygiene.sh`).
  - `mattpocock/skills` (`MIT`, 2 non-overlapping skills): `grilling` (replaces deleted `brainstorming`), `handoff`.
  - SWE/AI-Agent-specific Superpowers skills (`writing-plans`, `executing-plans`, `using-git-worktrees`, `receiving-code-review`, `writing-skills`) live strictly in Layer 2 project profiles so they never clutter `data-science`.
  - All 6 obsolete built-in skills (`skills/*`) were removed after migrating `audit_repo_hygiene.sh` into `home/guards/audit_repo_hygiene.sh`.

### Layer 2 — Isolated Project Environments (`home/ops/agent_env.py` + `profiles/`)
Each project maintains an independent capability environment (`.agent-env.json`, `.agent-env/bin/`, `.agent-env/activate.sh`, `.agent-env/skill-lock.json`, `.agents/skills/`, `.verify-gate.json`, `.codex/hooks.json`):

| Domain | Mandatory Project Capabilities | Optional Opt-In | Hard Exclusions (Exit Code `2`) |
|---|---|---|---|
| **`agentic-swe`** | `lavish-axi` shim + `lavish` skill, `improve-codebase-architecture` | `--with-web` (`agent-browser`, `vercel-react-best-practices`, `frontend-design` XOR `design-taste-frontend`, `web-design-guidelines`), `trailofbits` cherry-picks | `find-skills`, `caveman-compress`, conflicting UI skills |
| **`ai-agent-engineering`** | `lavish-axi` shim + `lavish` skill, `domain-modeling`, `agentsview`, `hypothesis`, 4-pattern multi-turn/multi-agent `pytest` evals | `diagnosing-bugs`, `trailofbits` cherry-picks | `agent-browser`, all frontend/React/UI skills, `find-skills`, `caveman-compress` |
| **`data-science`** | DuckDB/Polars lazy pipeline, dynamic semantic KB updater, semantic duplicate detector, SHA256 cache-freshness, anti-leakage, `ComputeBudgetGuard` | `domain-modeling` | **`lavish-axi`, `lavish` skill**, `agent-browser`, all frontend/UI skills, `find-skills`, `caveman-compress` |

---

## 2. Red-Team Hardened Security & Verification Controls

All 9 vulnerabilities reproduced during red-team testing are closed structurally:

1. **No Silent Pass Without `.verify-gate.json` (`verify_gate.py`):** Dirty Git repositories without `.verify-gate.json` still undergo full working-tree `anti_cheat_hook` checks (`git diff HEAD`) and auto-detected test execution if `tests/` exists.
2. **Fail-Closed Empty Commands (`verify_gate.py`):** `.verify-gate.json` with `"commands": []` or malformed JSON triggers fail-closed exit `2` (`codex-stop`/CLI) or `"continue"` (`agy-stop`).
3. **Working-Tree Anti-Cheat (`anti_cheat_hook.py` + `verify_gate.py`):** Inspects `git diff --no-prefix HEAD` (catching BOTH staged and unstaged test deletions/tampering).
4. **Blocked `ALLOW_GUARD_CHANGE` & Interactive-Only Override:** `agent_policy_guard.py` blocks `ALLOW_GUARD_CHANGE` anywhere in agent shell commands; `anti_cheat_hook.py` ignores env overrides in non-interactive or agent sessions.
5. **Assertion Dilution & Multi-Language Coverage (`anti_cheat_hook.py`):** Blocks tautology assertions (`assert True`, `assert 1 == 1`, `assertTrue(True)`, `expect(true).toBe(true)`) and skip markers across Python, TypeScript/JavaScript (`.test.ts`/`.spec.tsx`), Go (`_test.go`), and Rust (`#[ignore]`).
6. **Protected Verification Configs (`agent_policy_guard.py`):** Blocks agent writes to `.verify-gate.json`, `.agent-env.json`, `.git/hooks/`, `~/.codex/hooks.json`, `~/.gemini/config/hooks.json`, and `~/.config/agent-workflow/guards/`.
7. **Child-Process & OS Sandbox Enforcement (`agent_policy_guard.py` + `run-bwrap.sh`):** Blocks inline interpreter secret reads (`python3 -c`, `node -e` touching `.env`/`.ssh`) at `PreToolUse`, AND enforces OS-level `--clearenv` (stripping API keys/tokens), `--unshare-net`, `--tmpfs $HOME`, `.env*` `/dev/null` masking (`EACCES`), and kernel cgroup v2 `MemoryMax=4G` + `TasksMax=256`.
8. **Direct Codex Hook Wiring (`home.nix`):** Maps `./home/harnesses/codex/hooks.json` directly to `~/.codex/hooks.json`.
9. **Honest Telemetry (`agent_ops_db.py` + `agentsview`):** Stores `NULL` token/cost fields (`telemetry_source='gate_only'`) when Stop hooks lack token payloads instead of writing misleading `0` / `$0.00`, and delegates real session token/cost analytics to `agentsview`.

---

## 3. Known Boundaries & Honest Limitations

- **Runtime Enforcement vs. Host Terminals:** Commands executed outside `run-bwrap.sh` depend on `PreToolUse` / Codex `sandbox_mode`; OS-level guarantees apply whenever commands execute inside `run-bwrap.sh` or `verify_gate.py --sandbox`.
- **Live Multi-Task A/B Cost Telemetry:** `benchmarks/run_benchmarks.py` measures deterministic static context footprint (`H3`) and live host guard/sandbox/domain execution (`H1, H2, H4, H5`). Multi-task production Cost-per-Accepted-Task comparisons require longitudinal live agent sessions analyzed via `agentsview usage`.
- **Cloud/S3 Billing Safeguards:** `ComputeBudgetGuard` enforces local wall-clock, row, memory, and estimated-cost cutoffs; cloud-scale S3/warehouse shutdowns require provider IAM/budget policies.
