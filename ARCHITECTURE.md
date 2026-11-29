# Architecture Specification

This document specifies the four-layer architecture, wired hook lifecycle, sandbox threat model, and token economics of `npcmaul/dotfiles` (v3 Clean-Slate).

---

## 1. Design Principles (7 Ground-Truth Pillars)

1. **Two Active Roles Only:** Consolidate execution to **Primary Builder (`agy`)** and **Independent Fresh-Context Validator (`codex exec -s read-only`)**. Eliminate dead multi-harness configs and hobbling ALL-CAPS prose directives.
2. **Inverse Verification Pyramid:** Deterministic code, schemas, linters (`ruff`), type/unit checks (`pytest`), and wired hooks enforce invariants first; prose (`home/AGENTS.md`) captures only non-inferable rules (`<= 60` lines).
3. **Fail-Closed Wired Gates & Exit Code 2:** Policy deny rules and verification gates are wired directly into harness lifecycle hooks (`PreToolUse`, `Stop`) and Git `pre-commit`, returning exit code `2` on failure.
4. **Context Failure Mitigations:** Mitigate context poisoning, distraction, and clash via static append-only prefixes, compact disk offloading (`PLAN_CONTRACT.md` / `STATE_OFFLOAD.md`), resets before `150k–200k` tokens, and local SQLite trace indexing.
5. **4-Layer Agent Roadmap (Learn / Guide / Review / Score):** Progressive-disclosure `SKILL.md` manifests, anti-cheating commit guards + `MAX_RETRIES=3` circuit breakers, fresh-context read-only review, and runnable 4-layer `pytest` evals.
6. **Semantic Lineage & Cache Freshness:** Local-first CRISP-DM pipelines pair DuckDB/Polars lazy execution with Markdown semantic/lineage cards, SHA256 raw-input cache-freshness validation, and entity/temporal anti-leakage assertions.
7. **Cost-per-Accepted-Task Economics:** Optimize `total_cost_usd / accepted_tasks` via 95% prompt-cache prefix stability, CLI-first filtered reads (`rg`/`fd`/`jq`), 5-metric SQLite token telemetry, and calibrated effort escalation (`medium` default -> `high` on gate failure).

---

## 2. Four-Layer System Map

### Layer 0 — Declarative User-Space Runtime & Sandbox Isolation
- **Nix Flake (`flake.nix`, `home.nix`):** Provisions `python3` (with `pytest`, `polars`, `duckdb`), `duckdb` CLI, `sqlite`, `ruff`, `ripgrep`, `fd`, `jq`, `gitleaks`, and `tmux` strictly in user-space (`~/.nix-profile/bin`).
- **Tier-1 Sandbox (`home/sandbox/run-bwrap.sh`):**
  - Wraps `bwrap` inside `systemd-run --user --scope --quiet -p MemoryMax=4G -p TasksMax=256 --` when the user systemd bus is active.
  - Isolates PID/IPC/UTS/Network namespaces (`--unshare-net` default), mounts OS trees read-only (`/usr`, `/etc`, `/nix`), replaces `$HOME` with an ephemeral `--tmpfs` (hiding `~/.ssh`, `~/.gnupg`, `~/.aws`, `~/.config/gh`, auth tokens), masks workspace `.env` with `/dev/null`, and binds only `--workspace`.
- **Tier-2 Sandbox (`home/sandbox/run-container.sh`):**
  - Rootless-compatible Docker wrapper enforcing `--memory=4g --memory-swap=4g --cpus=4 --pids-limit=256 --network=none --cap-drop=ALL --security-opt=no-new-privileges --read-only --tmpfs /tmp:rw,noexec,nosuid,size=512m`.
- **Storage Hygiene (`home/sandbox/storage-hygiene.sh`):** Dry-run by default; `--apply` runs user-space `nix-collect-garbage --delete-older-than 14d`.

### Layer 1 — Minimal Context OS & Progressive-Disclosure Skills
- **`home/AGENTS.md` (`<= 60` lines):** Symlinked to `~/.gemini/AGENTS.md` and `~/.codex/AGENTS.md`. Strictly static (zero timestamps, zero live git status, zero personal `/home/<user>` paths) to preserve implicit prompt cache hits.
- **6 Modular Skills (`skills/<name>/SKILL.md`):** Exposed at `~/.agents/skills/` and registered via `~/.gemini/config/skills.json`: `intent-and-contract`, `repo-plan-and-execute`, `checkpoint-and-handoff`, `evidence-verification`, `independent-review`, `publication-gate`.

### Layer 2 — 100% Wired Deterministic Enforcement
| Enforcement Point | Mechanism | Wired Location | Failure Contract |
|---|---|---|---|
| **Pre-Tool Security Guard** | `home/guards/agent_policy_guard.py` + `policy-check.sh` | `home/harnesses/antigravity/hooks.json` (`PreToolUse`), `home/harnesses/codex/hooks.json` (`PreToolUse`) | Blocks secret reads/writes, `git push --force`, `git reset --hard`, `/usr/share/omarchy` writes, `pacman -Sy`/`-Rdd`; fails closed on malformed JSON (`exit 2` Codex / explicit `"deny"` AGY). |
| **Codex Prefix Rules** | `home/harnesses/codex/rules/default.rules` | `~/.codex/rules` (directory link for Codex auto-discovery) | Deterministically forbids destructive git/pacman shell prefixes. |
| **Stop / Post-Edit Verification** | `home/guards/verify_gate.py` | `home/harnesses/antigravity/hooks.json` (`Stop`), `home/harnesses/codex/hooks.json` (`Stop`), root `.verify-gate.json` | Runs `.verify-gate.json` + staged `anti_cheat_hook.py` + updates `retry_breaker.py` + logs `agent_ops_db.py`. Exits `2` in CLI/`codex-stop`; emits `{"decision":"continue"}` in `agy-stop` until `CIRCUIT_OPEN`. |
| **Circuit Breaker (`MAX_RETRIES=3`)** | `home/guards/retry_breaker.py` | Invoked by `verify_gate.py` (`~/.local/share/agent-ops/retries.json`) | Exits `2` while retries < 3; exits `3` (`CIRCUIT_OPEN`) on failure #3 to halt infinite repair loops. |
| **Anti-Cheating Git Gate** | `home/guards/anti_cheat_hook.py` | `.git/hooks/pre-commit` (via `templates/agentic-swe/pre-commit-anti-cheat.sh`), `verify_gate.py`, CI | Exits `2` on deleted test/guard files, injected `@unittest.skip`/`@pytest.mark.skip`, net assertion drops, or removed `deny`/`fail-closed` guard checks (requires explicit `ALLOW_GUARD_CHANGE=1`). |

### Layer 3 — Local SQLite Telemetry & Three Domain Templates
- **`home/ops/agent_ops_db.py` (`~/.local/share/agent-ops/telemetry.sqlite3`):** Stdlib SQLite database (zero daemons) recording `uncached_in`, `cached_in`, `cache_write`, `visible_out`, `reasoning_out`, `gate_status`, `retries`, `duration_ms`, `effort_level`, `accepted`, `est_cost_usd`, and `trace_index`.
- **`templates/agentic-swe/`:** Binary `PLAN_CONTRACT.md`, `STATE_OFFLOAD.md`, `FRESH_REVIEW_HANDOFF.md`, and `pre-commit-anti-cheat.sh`.
- **`templates/ai-agent-arch/`:** Explicit harness architecture separating authoritative SQLite facts (`schema_facts.sql`) from semantic vector recall, plus runnable 4-layer `pytest` suite (`eval_4layer_template.py`).
- **`templates/crisp-dm-ds/`:** Markdown semantic/lineage card (`DATA_SEMANTIC_LINEAGE_CARD.md`) + runnable Polars `LazyFrame` & memory-capped DuckDB pipeline (`data_contract_and_gates.py`) enforcing SHA256 cache-freshness and entity/temporal anti-leakage.
- **`templates/effort-sweep/`:** 20-task empirical protocol (`medium` vs. `high` Cost-per-Accepted-Task calibration).

---

## 3. Sandbox Threat Model

| Threat Vector | Mitigation in `run-bwrap.sh` | Residual Boundary |
|---|---|---|
| Reading `~/.ssh`, `~/.gnupg`, `~/.aws`, auth tokens | Host `$HOME` shadowed by empty `--tmpfs` | Only explicitly bound `--workspace` is visible |
| Reading workspace `.env` secrets | Automatically masked via `--ro-bind /dev/null <workspace>/.env` | Non-standard secret filenames require `agent_policy_guard.py` |
| Data exfiltration over network | `--unshare-net` enabled by default | Disabled only when operator passes `--allow-net` |
| OOM / fork-bomb triggering SSD swap thrashing | Kernel cgroup v2 `MemoryMax=4G` + `TasksMax=256` via `systemd-run --user --scope` | Requires active user systemd session (falls back cleanly with `--no-cgroup` in CI) |
| Mutating `/usr`, `/etc`, `/nix` | Mounted `--ro-bind` | Kernel/host exploits require VM-grade isolation outside laptop scope |

---

## 4. Token Economics & Cache Stability

On late-2026 frontier models (e.g., Gemini 4 Neon: `$3.00/1M` fresh input, `$0.15/1M` cached input [95% discount], `$15.00/1M` visible/reasoning output):
- Every volatile token injected into static prefixes invalidates downstream prompt caching.
- Every early-turn raw file/log dump compounds across all subsequent turns; CLI-first filtering (`rg`, `fd`, `jq`, `git diff --stat`) cuts input footprint deterministically.
- Defaulting routine work to `medium` effort and escalating to `high` strictly on gate failure minimizes `Cost-per-Accepted-Task = total_cost_usd / accepted_tasks`.
