<div align="center">

<img src="docs/assets/hero-foundation-pipeline-dark.svg" alt="Omarchy Linux and Nix foundation, the gated W0-W8 pipeline, all 14 vendored skills, and the platform toolchain" width="100%">

# Agentic Engineering Workflow Platform

**Deterministic engineering workflow system for AI coding agents — Nix Flakes + Home Manager, wired fail-closed guards, two-layer capability isolation.**

[![CI](https://github.com/npcmaul/dotfiles/actions/workflows/ci.yml/badge.svg)](https://github.com/npcmaul/dotfiles/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Nix Flake](https://img.shields.io/badge/Nix-Flakes%20%2B%20Home%20Manager%2026.05-5277C3.svg)](flake.nix)
[![Writing Standard: ASD-STE100](https://img.shields.io/badge/Docs-ASD--STE100-0A66C2.svg)](docs/appendices/APPENDICES.md#appendix-b--engineering-terminology)

[Principles](#2-core-engineering-principles) · [Architecture](#4-high-level-system-architecture-and-execution-lifecycle) · [Benchmarks](#6-empirical-validation-summary) · [Quickstart](#7-quickstart) · [Documentation](#8-engineering-documentation-reading-order) · [References](#10-references-and-acknowledgements)

</div>

This repository implements a deterministic engineering workflow system for AI coding agents on Linux (`x86_64`, 15 GiB RAM host ceiling).
The documentation describes the complete engineering workflow, its architectural units, its validation contracts, and its empirical evidence.
It does not serve as a passive dotfiles inventory.

---

## 1. System Purpose and Scope

### 1.1 Purpose

The system governs how a human engineer and two AI agent roles plan, implement, verify, review, and deliver technical work.
It replaces prose-only agent instructions with executable policy guards, operating-system sandboxing, anti-cheating checks, circuit breakers, and isolated project environments.

### 1.2 Engineering Problems Addressed

1. **Verification Theater:** Agents report success after running partial or weakened checks. The system enforces fail-closed stop gates and multi-language anti-cheating inspection.
2. **Context Clash and Skill Hobbling:** Loading all domain tools and skills globally degrades model accuracy and increases token cost. The system splits capabilities into a lean Global Layer and isolated Project Environments.
3. **Host Secret and Memory Exposure:** Unsandboxed child processes can read credentials or exhaust 15 GiB host memory. The system executes untrusted checks inside Bubblewrap namespaces and systemd user cgroups (`MemoryMax=4G`, `TasksMax=256`, `--unshare-net`, `--clearenv`).
4. **Unbounded Retry Loops:** Agents repeat failing fixes indefinitely. The Circuit Breaker halts execution after `3` consecutive failures on one gate (`CIRCUIT_OPEN`).
5. **Unmeasured Token Burn:** Prose efficiency claims lack empirical grounding. The system records gate outcomes in local SQLite and measures real session token and USD cost via `agentsview`.

### 1.3 Scope and System Boundaries

- **Inside System Boundary:** User-space declarative provisioning (`home.nix`), two active agent harnesses (`agy` and `codex`), deterministic pre-execution and stop hooks, user-space OS sandboxing (`run-bwrap.sh`), three isolated Layer 2 project domains, domain templates, structural validators, and local telemetry.
- **Outside System Boundary:** Operating-system kernel, GPU drivers, display manager, desktop environment, system `/etc` services, remote Git hosting platforms, cloud warehouse IAM billing controls, and upstream model provider APIs.

---

## 2. Core Engineering Principles

1. **Deterministic Enforcement Before Prose:** Executable guards, static types, linters, tests, and OS namespaces enforce invariants before instruction text.
2. **Two Active Roles Only:** The **Primary Builder** (`agy`) edits code inside an assigned Git worktree. The **Independent Validator** (`codex exec -s read-only`) audits diffs in a fresh, read-only context.
3. **Two-Layer Capability Isolation:** The Global Layer holds only cross-domain primitives and `5` universal skills. Domain tools and domain skills live strictly inside each Project Environment.
4. **Fail-Closed Defaults:** Missing, empty, or malformed hook payloads and verification configs return blocking exit code `2` or explicit deny decisions.
5. **Append-Only Static Prefix:** Global instructions (`home/AGENTS.md`, `31` lines) contain zero timestamps or volatile state so prompt caches stay warm.
6. **Evidence Before Completion:** Every capability claim carries an explicit status (`VERIFIED`, `PARTIALLY VERIFIED`, `PROPOSED`, `UNVALIDATED`, or `REJECTED`).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/two-role-workflow-dark.svg">
  <img alt="Two active roles: Primary Builder (agy) and Independent Validator (codex read-only)" src="docs/assets/two-role-workflow-light.svg" width="100%">
</picture>

---

## 3. Main Workflow Domains

| Domain Identifier | Engineering Focus | Mandatory Project Capabilities | Hard Exclusions (Exit Code `2`) |
|---|---|---|---|
| `agentic-swe` | Software APIs, CLIs, services, optional web UI | `lavish-axi` (priority #1 visual artifact editor), `lavish` skill, `improve-codebase-architecture`, `writing-plans`, `executing-plans`, `using-git-worktrees` | `find-skills`, `caveman-compress`, conflicting UI skills (`frontend-design` XOR `design-taste-frontend`) |
| `ai-agent-engineering` | Agent nodes, tool routing, multi-turn and multi-agent evals | `lavish-axi` (priority #1 visual artifact editor), `lavish` skill, `domain-modeling`, `writing-skills`, `hypothesis`, 4-pattern `pytest` eval suite, `agentsview` | `agent-browser`, all frontend/UI skills, `find-skills`, `caveman-compress` |
| `data-science` | CRISP-DM pipelines, DuckDB and Polars lazy analytics | DuckDB (`4GB` cap), Polars streaming (`sink_parquet`), SHA256 cache-freshness, temporal anti-leakage, dynamic `DATA_SEMANTIC_LINEAGE_CARD.md`, `ComputeBudgetGuard` | `lavish-axi`, `lavish` skill, `agent-browser`, all frontend/UI skills, `find-skills`, `caveman-compress` |

---

## 4. High-Level System Architecture and Execution Lifecycle

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/system-architecture-dark.svg">
  <img alt="Two-layer platform architecture and W0-W8 execution lifecycle" src="docs/assets/system-architecture-light.svg" width="100%">
</picture>

### Major Architectural Responsibilities

| Architectural Unit | Primary Responsibility | Canonical Specification |
|---|---|---|
| **Global Provisioning (`home.nix`)** | Installs universal CLI, verification binaries, `5` global skills, and harness hooks in user-space | [ARCHITECTURE.md](ARCHITECTURE.md) |
| **Project Environment Manager (`agent_env.py`)** | Provisions isolated Layer 2 tools, skills, lockfiles, and domain exclusions | [docs/03-COMPONENT-CONTRACTS.md](docs/03-COMPONENT-CONTRACTS.md) |
| **Policy Guard (`agent_policy_guard.py`)** | Evaluates every shell, read, and write tool call before execution (`PreToolUse`) | [docs/03-COMPONENT-CONTRACTS.md](docs/03-COMPONENT-CONTRACTS.md) |
| **OS Sandbox (`run-bwrap.sh`)** | Isolates child processes via Bubblewrap namespaces and systemd `MemoryMax=4G` cgroup v2 | [docs/03-COMPONENT-CONTRACTS.md](docs/03-COMPONENT-CONTRACTS.md#5-run-bwrap) |
| **Verification Gate (`verify_gate.py`)** | Orchestrates working-tree anti-cheat, `.verify-gate.json` checks, retries, and gate logs | [docs/03-COMPONENT-CONTRACTS.md](docs/03-COMPONENT-CONTRACTS.md) |
| **Telemetry Ledger (`agent_ops_db.py` + `agentsview`)** | Records gate verdicts honestly (`gate_only`) and computes real transcript token/USD cost | [docs/03-COMPONENT-CONTRACTS.md](docs/03-COMPONENT-CONTRACTS.md) |

---

## 5. External Dependencies

- **Required Host Primitives:** Linux kernel with user namespaces (`bwrap`), `systemd --user` cgroups v2, `git`, `bash`, and Nix with Flakes enabled (`home-manager`).
- **Declaratively Pinned Layer 1 Packages (`home.nix`):** `python3` (`pytest`, `mypy`, `hypothesis`, `duckdb`, `polars`), `ruff`, `duckdb` CLI, `sqlite`, `ripgrep`, `fd`, `jq`, `gitleaks`, `tmux`, and `agentsview v0.48.0`.
- **Active Agent Harnesses:** Antigravity CLI (`agy`) and OpenAI Codex CLI (`codex`).
- **Layer 2 Conditional Runtime:** `node`/`npx` inside `agentic-swe` and `ai-agent-engineering` for pinned `lavish-axi@0.1.99` and optional `agent-browser`.

---

## 6. Empirical Validation Summary

### 6.1 Automated Host Benchmarks (`H1–H5`) — `VERIFIED`

<!-- BENCHMARK_TABLE_START -->
| Hypothesis | Empirical Measurement (Live Host) | Status |
|---|---|---|
| **H1 — Isolation & `--clearenv`** | `bwrap` bare median: `12.82 ms`; cgroup `MemoryMax=4G`: `27.7 ms`; shell VmHWM: `4756 KiB`; `~/.ssh` blocked: `True`; `.env` blocked: `True`; `--clearenv`: `True` | **PASS** |
| **H2 — Hardened Red-Team Gates** | Dilution + TS skip exit: `2`; empty `.verify-gate.json` exit: `2`; `ALLOW_GUARD_CHANGE` denied: `True`; `retry_breaker`: `[2, 2, 3]` | **PASS** |
| **H3 — Static Context Footprint** | Raw repo (`135477` tok) -> CLI filtered (`491` tok): **`-99.64%`**; Eager global skills (`11729` tok) -> Progressive 1-skill (`1869` tok): **`-84.07%`** *(static footprint; live Cost-per-Accepted-Task tracked via `agentsview`)* | **PASS** |
| **H4 — 3-Domain Readiness** | SWE working-tree anti-cheat: `True`; AI Agent 4-pattern `pytest` exit: `0`; CRISP-DM DuckDB+Polars + dynamic KB + stale-cache caught: `True` | **PASS** |
| **H5 — Two-Layer Isolation** | `lavish-axi` in SWE: `True`; in AI Agent: `True`; absent & blocked in DS: `True/True`; absent globally: `True` | **PASS** |
<!-- BENCHMARK_TABLE_END -->

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/benchmark-scoreboard-dark.svg">
  <img alt="Benchmark scoreboard H1-H5: all hypotheses PASS on the live host" src="docs/assets/benchmark-scoreboard-light.svg" width="100%">
</picture>

### 6.2 Live 3-Domain End-to-End Smoke Benchmark — `VERIFIED`

| Domain | Deterministic Gate (`verify_gate.py` + `run-bwrap.sh`) | Measured Peak RSS (`os.wait4`) | Peak Session Context (`agentsview`) | Domain Isolation Check |
|---|---|---|---|---|
| `agentic-swe` | **PASS** (`834 ms`, `retries=0`) | `19.63 MiB` (`< 4096 MiB`) | `18,767` tok (baseline review) | `lavish-axi` active (`AGENT_VISUAL_EDITOR=lavish-axi`) |
| `ai-agent-engineering` | **PASS** (`652 ms`, `retries=0`) | `19.62 MiB` (`< 4096 MiB`) | `28,350` tok (review run) | `lavish-axi` active; `agent-browser` excluded |
| `data-science` (60,000 rows) | **PASS** (`980 ms`, pipeline `0.23 s`, `retries=0`) | `17.02 MiB` (pipeline) / `19.67 MiB` (gate) | `0` LLM tok (local Polars + DuckDB) | `lavish-axi` & `npx -y lavish-axi` blocked (`exit 2` / `deny`) |

> **Empirical Rollback Record (`D-017`):** `kunchenguid/no-mistakes v1.111.0` was evaluated live and **REJECTED / ROLLED BACK** because its `review` step measured `+289%` wall time (`67.05 s` vs `17.22 s`) and `+408%` input / `+447%` output tokens versus `codex exec -s read-only`, breaching the `<= +30%` overhead guardrail. See [Appendix D](docs/appendices/APPENDICES.md#appendix-d--validation-and-test-evidence) and [D-017](docs/decisions/DECISION_LOG.md#d-017--evaluate-and-rollback-no-mistakes-after-live-overhead-guardrail-breach).

---

## 7. Quickstart

Run these four observable commands to verify, provision Layer 1, and initialize an isolated Layer 2 Project Environment (full step-by-step lifecycle in [Operational Procedures](docs/05-OPERATIONAL-PROCEDURES.md)):

```bash
# 1. Clone and run structural, lint, and unit verification
git clone https://github.com/npcmaul/dotfiles.git ~/Projects/github/npcmaul/dotfiles
cd ~/Projects/github/npcmaul/dotfiles
python3 scripts/validate_workflow.py && ruff check . && python3 -m pytest -q tests

# 2. Provision Layer 1 Global Profile via Nix Home Manager (creates safe .hm-backup files)
home-manager switch --impure -b hm-backup --flake .#default

# 3. Initialize an isolated Layer 2 Project Environment (agentic-swe | ai-agent-engineering | data-science)
~/.config/agent-workflow/ops/agent_env.py init --project ~/Projects/my-app --domain agentic-swe
~/.config/agent-workflow/ops/agent_env.py verify-isolation --project ~/Projects/my-app

# 4. Activate domain capabilities in the project shell (deactivate with `agent_env_deactivate`)
source ~/Projects/my-app/.agent-env/activate.sh
```

---

## 8. Engineering Documentation Reading Order

Read these documents in sequence to understand the complete workflow without reverse-engineering the codebase:

1. **System Overview (This Document):** Purpose, boundaries, principles, quickstart, and empirical summary.
2. **[Engineering Concepts and Foundations](docs/01-CONCEPTS-AND-FOUNDATIONS.md):** Core mechanisms from simple to complex.
3. **[End-to-End Workflow](docs/02-END-TO-END-WORKFLOW.md):** Chronological 9-stage lifecycle (`W0` through `W8`).
4. **[Architecture and Control Flow](ARCHITECTURE.md):** 5-level architectural decomposition and runtime control flow diagrams.
5. **[Component and Interface Contracts](docs/03-COMPONENT-CONTRACTS.md):** Inputs, outputs, state ownership, and security boundaries of all `10` units.
6. **[Validation and Engineering Assurance](docs/04-VALIDATION-AND-ASSURANCE.md):** All `9` verification layers, coverage limits, and evidence tags.
7. **[Operational Procedures](docs/05-OPERATIONAL-PROCEDURES.md):** Step-by-step observable procedures (`OP-01` through `OP-10`).
8. **[Architectural Evolution](docs/06-ARCHITECTURAL-EVOLUTION.md):** Extension points, migration rules, and regression safeguards.
9. **[Appendices A–G](docs/appendices/APPENDICES.md):** Source registry, traceability matrix, ASD-STE100 glossary, empirical logs, and known limitations.

---

## 9. Governance, Security, and Licensing

- **Architectural Decision Records:** [docs/decisions/DECISION_LOG.md](docs/decisions/DECISION_LOG.md) (`D-001` through `D-019`)
- **Security Policy & Responsible Disclosure:** [SECURITY.md](SECURITY.md)
- **Contribution Guidelines & CI Requirements:** [CONTRIBUTING.md](CONTRIBUTING.md)
- **Release History:** [CHANGELOG.md](CHANGELOG.md)
- **Upstream Skill Provenance:** [vendor/PROVENANCE.json](vendor/PROVENANCE.json)
- **Raw Empirical Benchmark Logs:** [benchmarks/RESULTS.md](benchmarks/RESULTS.md)
- **License:** [MIT License](LICENSE)

---

## 10. References and Acknowledgements

This platform stands on upstream open-source work. The table below summarizes every external source, what this repository adopted from it, and its provenance classification. The full 12-field registry (versions, commits, evidence, access dates) lives in [Appendix A — Source and Reference Registry](docs/appendices/APPENDICES.md#appendix-a--source-and-reference-registry); machine-readable skill provenance lives in [`vendor/PROVENANCE.json`](vendor/PROVENANCE.json), and vendored code keeps its upstream `LICENSE` file inside [`vendor/`](vendor/).

| Source | Author / Organization | What This Repository Adopted | Provenance | License |
|---|---|---|---|---|
| [obra/superpowers](https://github.com/obra/superpowers) | Jesse Vincent (`obra`) | 8 skills: `test-driven-development`, `systematic-debugging`, `verification-before-completion` (Layer 1); `writing-plans`, `executing-plans`, `using-git-worktrees`, `receiving-code-review`, `writing-skills` (Layer 2) | ADAPTED | MIT |
| [mattpocock/skills](https://github.com/mattpocock/skills) | Matt Pocock (`mattpocock`) | `grilling` and `handoff` (Layer 1); `domain-modeling`, `diagnosing-bugs`, `improve-codebase-architecture` (Layer 2) | ADAPTED | MIT |
| [kunchenguid/lavish-axi](https://github.com/kunchenguid/lavish-axi) | Kun Cheng (`kunchenguid`) | `lavish` skill verbatim + pinned `lavish-axi@0.1.99` visual review CLI, Layer 2 `agentic-swe` and `ai-agent-engineering` only (forbidden in `data-science`) | DIRECTLY ADOPTED | MIT |
| [kunchenguid/firstmate](https://github.com/kunchenguid/firstmate) | Kun Cheng (`kunchenguid`) | Codex exit-code-2 `stderr` deny transport, turn-end backstop, and worktree separation concepts | INSPIRED BY | MIT |
| [kunchenguid/no-mistakes](https://github.com/kunchenguid/no-mistakes) | Kun Cheng (`kunchenguid`) | Evaluated `v1.111.0` as a push gate; rolled back after breaching the `<= +30%` overhead guardrail (`D-017`) | EVALUATED — REJECTED | MIT |
| [kenn-io/agentsview](https://github.com/kenn-io/agentsview) | Wes McKinney / Kenn (`kenn-io`) | Real transcript token and USD cost analytics (`v0.48.0`), pinned in `home.nix` | DIRECTLY ADOPTED | MIT |
| [Anthropic Engineering Guidance](https://www.anthropic.com/engineering/building-effective-agents) | Anthropic | Agent simplicity, progressive disclosure, static prompt caching, and verification-loop guidance | INSPIRED BY | — |
| [Agent Skills Specification](https://agentskills.io) | Agent Skills Open Standard | Portable `SKILL.md` frontmatter and directory discovery layout | ADAPTED | — |
| [containers/bubblewrap](https://github.com/containers/bubblewrap) + [systemd](https://www.freedesktop.org/software/systemd/man/systemd-run.html) | containers / systemd | Namespace isolation combined with cgroup v2 `MemoryMax` / `TasksMax` scopes in `run-bwrap.sh` | COMBINED | — |
| [NixOS/nixpkgs](https://github.com/NixOS/nixpkgs) + [nix-community/home-manager](https://github.com/nix-community/home-manager) | NixOS / nix-community | Declarative user-space provisioning, pinned by `flake.lock` | DIRECTLY ADOPTED | MIT |
| [CRISP-DM](https://duckdb.org/docs/) + [DuckDB](https://duckdb.org/docs/) + [Polars](https://docs.pola.rs/) | CRISP-DM Consortium / DuckDB / Polars | Lazy streaming data-science pipeline methodology and engines for the `data-science` domain | COMBINED | — |
| [ASD-STE100](https://www.asd-ste100.org/) | ASD (AeroSpace and Defence Industries Association of Europe) | Controlled documentation standard for this repository's engineering publication | ADAPTED | — |

The platform core itself — `agent_env.py`, `agent_policy_guard.py`, `anti_cheat_hook.py`, `verify_gate.py`, `retry_breaker.py`, and `validate_workflow.py` — is independently designed in this repository (registry entry `S-14`).
