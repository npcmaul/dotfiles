# Two-Layer Agentic Engineering Platform (Omarchy Linux + Nix Flakes)

[![CI](https://github.com/npcmaul/dotfiles/actions/workflows/ci.yml/badge.svg)](https://github.com/npcmaul/dotfiles/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Nix Flake](https://img.shields.io/badge/Nix-Flakes%20%2B%20Home%20Manager%2026.05-5277C3.svg)](flake.nix)
[![OS: Omarchy Linux](https://img.shields.io/badge/OS-Omarchy%20Linux%20x86__64-1793D1.svg)](ARCHITECTURE.md)

A two-layer, red-team hardened **Nix Flakes + Home Manager** workstation and **Agentic Engineering Platform** engineered for **15 GiB RAM Linux laptops** across three isolated project domains: **Agentic Software Development**, **AI Agent Engineering**, and **Agentic Data Science Pipelines (CRISP-DM)**.

---

## Two-Layer Architecture

Instead of accumulating every tool and skill globally (causing Context Clash and skill hobbling), capabilities are strictly separated into two layers:

- **Layer 1 — Global Profile (`home.nix`):** Lean universal CLI, verification (`ruff`, `mypy`, `pytest`, `hypothesis`), real session transcript telemetry (`agentsview v0.48.0`), wired OS sandbox (`run-bwrap.sh` with `--clearenv` + `MemoryMax=4G`), directly wired `PreToolUse` (including domain-aware `.agent-env.json` blocking of `npx -y lavish-axi` in Data Science) + `Stop` hooks for **2 active harnesses** (`agy` Primary Builder + `codex` Fresh-Context Validator), and **7 lean non-overlapping global skills** migrated from `obra/superpowers` (5 core skills) + `mattpocock/skills` (`grilling`, `handoff`). All 6 legacy built-in skills and overlapping `brainstorming` have been removed.
- **Layer 2 — Isolated Project Environments (`home/ops/agent_env.py` + `profiles/`):** Virtual-environment-style capability isolation per project (`.agent-env.json`, `.agent-env/bin/`, `.agent-env/activate.sh`, `.agent-env/skill-lock.json`, `.agents/skills/`, `.verify-gate.json`, `.codex/hooks.json`). Enforces deterministic skill priority, conflict-group exclusion (`frontend-design` XOR `design-taste-frontend`), pre-install security auditing, and **hard domain boundaries**—including adopting `lavish-axi` for **Agentic SWE** & **AI Agent Engineering** while **programmatically blocking `lavish-axi` (exit code `2`) in Data Science**.

```mermaid
flowchart TB
    subgraph L1["Layer 1 — Global Profile (home.nix -> ~/.nix-profile & ~/.agents/skills)"]
        CLI["Universal CLI & Verification\n(ruff, mypy, pytest, hypothesis, agentsview, duckdb, gitleaks, rg, fd, jq)"]
        SANDBOX["OS Isolation\nrun-bwrap.sh (--clearenv + MemoryMax=4G + --unshare-net + .env EACCES)"]
        GUARDS["Directly Wired Hooks (agy + codex)\nPreToolUse (agent_policy_guard.py) + Stop (verify_gate.py + anti_cheat_hook.py + retry_breaker.py)"]
        GSKILLS["13 Global Skills (Zero Legacy Duplicates)\nobra/superpowers (11) + mattpocock (grilling, handoff)"]
    end

    subgraph L2["Layer 2 — Isolated Project Environments (agent_env.py)"]
        SWE["agentic-swe\n+ lavish-axi & lavish skill\n+ improve-codebase-architecture\n+ optional web/security opt-in"]
        AGT["ai-agent-engineering\n+ lavish-axi & lavish skill\n+ domain-modeling\n+ 4-Pattern Multi-Turn/Multi-Agent Evals"]
        DS["data-science (CRISP-DM)\n+ DuckDB/Polars Lazy + Dynamic KB\n+ Anti-Leakage + ComputeBudgetGuard\n- HARD FORBIDDEN: lavish-axi & UI tools"]
    end

    L1 --> SWE
    L1 --> AGT
    L1 --> DS
```

---

## Quickstart

```bash
# 1. Clone and validate the global platform
git clone https://github.com/npcmaul/dotfiles.git ~/Projects/github/npcmaul/dotfiles
cd ~/Projects/github/npcmaul/dotfiles
python3 scripts/validate_workflow.py
ruff check home scripts tests templates benchmarks
python3 -m pytest -q tests templates/ai-agent-arch/eval_4layer_template.py

# 2. Activate Layer 1 Global Profile via Home Manager (backs up existing files safely)
home-manager switch --impure -b hm-backup --flake .#default

# 3. Initialize an isolated Layer 2 Project Environment
~/.config/agent-workflow/ops/agent_env.py init --project ~/Projects/my-swe-app --domain agentic-swe
~/.config/agent-workflow/ops/agent_env.py init --project ~/Projects/my-agent --domain ai-agent-engineering
~/.config/agent-workflow/ops/agent_env.py init --project ~/Projects/my-ds-pipe --domain data-science

# 4. Activate / deactivate a project environment in your shell
source ~/Projects/my-swe-app/.agent-env/activate.sh
# ... lavish-axi is available ONLY inside SWE / AI Agent Engineering shells ...
agent_env_deactivate
```

---

## Verified Local Benchmarks (`H1–H5`)

<!-- BENCHMARK_TABLE_START -->
| Hypothesis | Empirical Measurement (Live Host) | Status |
|---|---|---|
| **H1 — Isolation & `--clearenv`** | `bwrap` bare median: `12.82 ms`; cgroup `MemoryMax=4G`: `27.7 ms`; shell VmHWM: `4756 KiB`; `~/.ssh` blocked: `True`; `.env` blocked: `True`; `--clearenv`: `True` | **PASS** |
| **H2 — Hardened Red-Team Gates** | Dilution + TS skip exit: `2`; empty `.verify-gate.json` exit: `2`; `ALLOW_GUARD_CHANGE` denied: `True`; `retry_breaker`: `[2, 2, 3]` | **PASS** |
| **H3 — Static Context Footprint** | Raw repo (`135477` tok) -> CLI filtered (`491` tok): **`-99.64%`**; Eager global skills (`11729` tok) -> Progressive 1-skill (`1869` tok): **`-84.07%`** *(static footprint; live Cost-per-Accepted-Task tracked via `agentsview`)* | **PASS** |
| **H4 — 3-Domain Readiness** | SWE working-tree anti-cheat: `True`; AI Agent 4-pattern `pytest` exit: `0`; CRISP-DM DuckDB+Polars + dynamic KB + stale-cache caught: `True` | **PASS** |
| **H5 — Two-Layer Isolation** | `lavish-axi` in SWE: `True`; in AI Agent: `True`; absent & blocked in DS: `True/True`; absent globally: `True` | **PASS** |
<!-- BENCHMARK_TABLE_END -->

Raw empirical JSON output is stored in [`benchmarks/RESULTS.md`](benchmarks/RESULTS.md).

---

## Documentation & Governance

- **Architecture, Two-Layer Isolation & Red-Team Model:** [`ARCHITECTURE.md`](ARCHITECTURE.md)
- **Architectural Decision Records:** [`docs/decisions/DECISION_LOG.md`](docs/decisions/DECISION_LOG.md)
- **Security Policy & Boundaries:** [`SECURITY.md`](SECURITY.md)
- **Contribution Guidelines:** [`CONTRIBUTING.md`](CONTRIBUTING.md)
- **Changelog:** [`CHANGELOG.md`](CHANGELOG.md)
- **Upstream Skill Provenance:** [`vendor/PROVENANCE.json`](vendor/PROVENANCE.json)
