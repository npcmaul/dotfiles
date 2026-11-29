# Agentic Engineering Workflow Platform

[![CI](https://github.com/npcmaul/dotfiles/actions/workflows/ci.yml/badge.svg)](https://github.com/npcmaul/dotfiles/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Nix Flake](https://img.shields.io/badge/Nix-Flakes%20%2B%20Home%20Manager%2026.05-5277C3.svg)](flake.nix)
[![Writing Standard: ASD-STE100](https://img.shields.io/badge/Docs-ASD--STE100-0A66C2.svg)](docs/appendices/APPENDICES.md#appendix-b--engineering-terminology)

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

---

## 3. Main Workflow Domains

| Domain Identifier | Engineering Focus | Mandatory Project Capabilities | Hard Exclusions (Exit Code `2`) |
|---|---|---|---|
| `agentic-swe` | Software APIs, CLIs, services, optional web UI | `lavish-axi` (priority #1 visual artifact editor), `lavish` skill, `improve-codebase-architecture`, `writing-plans`, `executing-plans`, `using-git-worktrees` | `find-skills`, `caveman-compress`, conflicting UI skills (`frontend-design` XOR `design-taste-frontend`) |
| `ai-agent-engineering` | Agent nodes, tool routing, multi-turn and multi-agent evals | `lavish-axi` (priority #1 visual artifact editor), `lavish` skill, `domain-modeling`, `writing-skills`, `hypothesis`, 4-pattern `pytest` eval suite, `agentsview` | `agent-browser`, all frontend/UI skills, `find-skills`, `caveman-compress` |
| `data-science` | CRISP-DM pipelines, DuckDB and Polars lazy analytics | DuckDB (`4GB` cap), Polars streaming (`sink_parquet`), SHA256 cache-freshness, temporal anti-leakage, dynamic `DATA_SEMANTIC_LINEAGE_CARD.md`, `ComputeBudgetGuard` | `lavish-axi`, `lavish` skill, `agent-browser`, all frontend/UI skills, `find-skills`, `caveman-compress` |

---

## 4. High-Level System Architecture and Execution Lifecycle

```mermaid
flowchart LR
    U["Human Engineer"] --> W1["W1: Init Project Environment<br/>(agent_env.py)"]
    W1 --> W2["W2: Grill Requirements<br/>(grilling skill)"]
    W2 --> W3["W3: Plan & Worktree<br/>(writing-plans / worktree)"]
    W3 --> W4["W4: Guarded Build<br/>(Primary Builder: agy)"]
    W4 --> P["PreToolUse Gate<br/>(agent_policy_guard.py)"]
    P -->|Allow| W5["W5: Inner-Loop Verify<br/>(verify_gate.py + run-bwrap.sh)"]
    P -->|Deny / Exit 2| W4
    W5 --> AC["Anti-Cheat & Breaker<br/>(anti_cheat_hook.py + retry_breaker.py)"]
    AC -->|Retry 1..2| W4
    AC -->|CIRCUIT_OPEN at 3| ESC["Escalate to Human"]
    AC -->|PASS| W6["W6: Independent Review<br/>(codex exec -s read-only)"]
    W6 -->|Findings| W4
    W6 -->|Approve| W7["W7: Telemetry & Handoff<br/>(agentsview + agent_ops_db.py)"]
    W7 --> W8["W8: Hygiene & Delivery<br/>(audit_repo_hygiene.sh + gitleaks)"]
```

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

- **Architectural Decision Records:** [docs/decisions/DECISION_LOG.md](docs/decisions/DECISION_LOG.md) (`D-001` through `D-018`)
- **Security Policy & Responsible Disclosure:** [SECURITY.md](SECURITY.md)
- **Contribution Guidelines & CI Requirements:** [CONTRIBUTING.md](CONTRIBUTING.md)
- **Release History:** [CHANGELOG.md](CHANGELOG.md)
- **Upstream Skill Provenance:** [vendor/PROVENANCE.json](vendor/PROVENANCE.json)
- **Raw Empirical Benchmark Logs:** [benchmarks/RESULTS.md](benchmarks/RESULTS.md)
- **License:** [MIT License](LICENSE)
