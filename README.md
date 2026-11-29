# Agentic Dotfiles for Omarchy Linux (Nix Flakes + Wired Deterministic Guards)

[![CI](https://github.com/npcmaul/dotfiles/actions/workflows/ci.yml/badge.svg)](https://github.com/npcmaul/dotfiles/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Nix Flake](https://img.shields.io/badge/Nix-Flakes%20%2B%20Home%20Manager%2026.05-5277C3.svg)](flake.nix)
[![OS: Omarchy Linux](https://img.shields.io/badge/OS-Omarchy%20Linux%20x86__64-1793D1.svg)](ARCHITECTURE.md)

A clean-slate, user-space **Nix Flakes + Home Manager** workstation and deterministic **AI Coding Agent Harness** engineered for **15 GiB RAM Linux laptops**. Every rule is enforced by wired runtime hooks, kernel cgroup v2/bubblewrap sandboxing, anti-cheating Git gates, and local SQLite 5-metric token telemetry—with zero background daemons and zero OS package-manager mutations.

---

## Why This Architecture Exists

Most agent dotfiles accumulate unverified prose instructions, dead harness configs, and passive scripts that models can ignore. This repository enforces a four-layer deterministic control plane:

1. **Freeze to 2 Active Roles:** One **Primary Builder** (`agy` / Antigravity) and one **Independent Fresh-Context Validator** (`codex exec -s read-only`), eliminating multi-harness drift and RAM contention.
2. **100% Wired Lifecycle Enforcement:** `PreToolUse` security deny rules (`agent_policy_guard.py`), `Stop` verification gates (`verify_gate.py` returning exit code `2`), circuit breakers (`MAX_RETRIES=3`), and Git `pre-commit` anti-cheating hooks (`anti_cheat_hook.py`) are wired directly into harness configs.
3. **User-Space Cgroup v2 + Bubblewrap Sandbox:** `run-bwrap.sh` pairs Linux namespaces (`--unshare-net`, `--unshare-pid`, tmpfs `$HOME`, `.env` masking) with `systemd-run --user --scope -p MemoryMax=4G -p TasksMax=256`—delivering kernel memory caps without Docker or root.
4. **Cost-per-Accepted-Task & Prompt Cache Discipline:** Static append-only `home/AGENTS.md` (`38` lines), CLI-first filtered outputs (`rg`/`fd`/`jq`), progressive-disclosure `SKILL.md` modules, and local SQLite 5-metric token telemetry (`uncached_in`, `cached_in`, `cache_write`, `visible_out`, `reasoning_out`, `gate_status`, `retries`, `duration_ms`).

```mermaid
flowchart TB
    subgraph L0["Layer 0 — User-Space Nix & Sandbox Isolation"]
        NIX["flake.nix + home.nix\n(duckdb, polars, pytest, ruff, rg, fd, jq, gitleaks, sqlite, tmux)"]
        BWRAP["run-bwrap.sh\n(systemd-run MemoryMax=4G + bwrap --unshare-net + tmpfs HOME)"]
        DOCKER["run-container.sh\n(4g / 4cpu / 256pids / network=none)"]
    end

    subgraph L1["Layer 1 — Static Context OS & Skills"]
        AGENTS["home/AGENTS.md\n(<= 60 lines, static append-only prefix)"]
        SKILLS["6 Modular SKILL.md\n(progressive disclosure)"]
    end

    subgraph L2["Layer 2 — 100% Wired Deterministic Gates"]
        PRE["PreToolUse Hook\nagent_policy_guard.py"]
        STOP["Stop / Post-Edit Hook\nverify_gate.py (exit 2)"]
        BREAKER["retry_breaker.py\n(MAX_RETRIES=3 -> CIRCUIT_OPEN)"]
        ANTICHEAT["anti_cheat_hook.py\n(Git pre-commit + Stop gate)"]
    end

    subgraph L3["Layer 3 — Local Telemetry & 3 Runnable Domains"]
        OPS["agent_ops_db.py\n(~/.local/share/agent-ops/telemetry.sqlite3)"]
        SWE["templates/agentic-swe/"]
        AGT["templates/ai-agent-arch/\n(SQLite Facts + 4-Layer pytest)"]
        DS["templates/crisp-dm-ds/\n(DuckDB + Polars Lazy + Anti-Leakage)"]
    end

    L0 --> L1 --> L2 --> L3
    STOP --> BREAKER
    STOP --> ANTICHEAT
    STOP --> OPS
```

---

## Hardware Envelope

Calibrated and empirically verified on an Omarchy Linux laptop:

| Resource | Verified Host Baseline | Enforced Guardrail |
|---|---|---|
| **CPU** | Intel Core i7-12650H (10c / 16t) | `--cpus=4` container / `TasksMax=256` user cgroup |
| **RAM & Swap** | 15 GiB RAM + 30 GiB Hybrid Swap (15.3 GiB ZRAM prio 100 + 15.3 GiB NVMe swapfile prio 0) | `MemoryMax=4G` per sandbox; `<= 2` concurrent agent/LSP sessions; zero background daemons |
| **GPU** | NVIDIA GeForce RTX 2050 (4 GiB VRAM) | Remote frontier APIs + lightweight local CPU/SQLite/DuckDB tooling |
| **OS Boundary** | Omarchy Linux (`x86_64`, Linux 7.2) | 100% user-space (`~` + Nix); zero `pacman`, `sudo`, `/usr/share/omarchy`, or `/etc/*` mutations |

---

## 3-Minute Quickstart

```bash
# 1. Clone the repository
git clone https://github.com/npcmaul/dotfiles.git ~/Projects/github/npcmaul/dotfiles
cd ~/Projects/github/npcmaul/dotfiles

# 2. Verify structural integrity, lint, tests, and Nix evaluation
python3 scripts/validate_workflow.py
python3 -m unittest discover -s tests -v
nix flake check --no-build

# 3. Activate declaratively in user-space (backs up conflicting files safely)
home-manager switch --impure -b hm-backup --flake .#default

# 4. Initialize local SQLite telemetry & run live host benchmarks
~/.config/agent-workflow/ops/agent_ops_db.py init
python3 benchmarks/run_benchmarks.py
```

### Enable Anti-Cheating Git Hook in Any Repository

```bash
cp templates/agentic-swe/pre-commit-anti-cheat.sh /path/to/repo/.git/hooks/pre-commit
chmod +x /path/to/repo/.git/hooks/pre-commit
```

---

## 2-Role Workflow Walkthrough

1. **Primary Builder (`agy`):** Reads static `home/AGENTS.md`, loads only task-relevant `SKILL.md` on demand, runs untrusted commands via `~/.config/agent-workflow/sandbox/run-bwrap.sh`, and is gated continuously by wired `PreToolUse` (`agent_policy_guard.py`) and `Stop` (`verify_gate.py` -> `.verify-gate.json` + `anti_cheat_hook.py` + `retry_breaker.py` + `agent_ops_db.py`).
2. **Independent Fresh-Context Validator (`codex exec -s read-only`):** Runs sequentially in a clean read-only session to audit diffs, verify post-edit command evidence, and issue an adversarial verdict (`ACCEPT` / `CHANGES_REQUESTED` / `REJECT`).

---

## Verified Local Benchmarks (`H1–H4`)

<!-- BENCHMARK_TABLE_START -->
| Hypothesis | Empirical Measurement (Live Host) | Status |
|---|---|---|
| **H1 — Isolation & Safety** | `bwrap` bare median: `9.45 ms`; cgroup `MemoryMax=4G`: `23.89 ms`; shell VmHWM: `4868 KiB`; `~/.ssh` blocked: `True`; `.env` masked: `True` | **PASS** |
| **H2 — Exit-Code-2 & Breaker** | `anti_cheat_hook` exit: `2`; `verify_gate` fail exit: `2`; `retry_breaker` 3-fail sequence: `[2, 2, 3]` | **PASS** |
| **H3 — Token Footprint** | Raw repo (`59771` tok) -> CLI filtered (`871` tok): **`-98.54%`**; Eager context (`6246` tok) -> Progressive (`1470` tok): **`-76.46%`** | **PASS** |
| **H4 — 3-Domain Readiness** | SWE anti-cheat: `True`; AI Agent 4-layer `pytest` exit: `0`; CRISP-DM DuckDB+Polars lazy + stale-cache caught: `True` | **PASS** |
<!-- BENCHMARK_TABLE_END -->

Full raw empirical measurements are recorded in [`benchmarks/RESULTS.md`](benchmarks/RESULTS.md).

---

## Documentation & Governance

- **Deep Architecture & Threat Model:** [`ARCHITECTURE.md`](ARCHITECTURE.md)
- **Architectural Decision Records:** [`docs/decisions/DECISION_LOG.md`](docs/decisions/DECISION_LOG.md)
- **Security Policy & Boundaries:** [`SECURITY.md`](SECURITY.md)
- **Contribution Guidelines:** [`CONTRIBUTING.md`](CONTRIBUTING.md)
- **Changelog:** [`CHANGELOG.md`](CHANGELOG.md)

---

## Troubleshooting

- **`home-manager switch` file collision:** Pass `-b hm-backup` to back up existing unmanaged files automatically. Roll back any activation via `home-manager generations` and running `<store-path>/activate`.
- **`run-bwrap.sh` in headless CI without user systemd bus:** Pass `--no-cgroup` to execute pure bubblewrap namespaces without `systemd-run --user`.
- **`run-container.sh` permission denied on Docker socket:** Use `run-bwrap.sh` (default Tier-1 isolation) or enable rootless Docker manually on the host (`rootlesskit` + `slirp4netns` + `dockerd-rootless-setuptool.sh install`).
- **Authorized guard/test edits blocked by `anti_cheat_hook.py`:** Prefix the commit command with `ALLOW_GUARD_CHANGE=1` only after explicit human review.
