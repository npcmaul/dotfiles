# Dotfiles & Agent Workflow System (`npcmaul/dotfiles`)

- **Purpose:** Versioned declarative Home Manager configuration and a research-grade, skill-first agent workflow knowledge system.
- **Scope:** Personal workstation user configuration (`home.nix`, `flake.nix`), canonical cross-harness agent instructions (`home/AGENTS.md`), reusable modular skills (`skills/`), workflow architecture documentation (`docs/`), and execution templates (`docs/templates/`).
- **Status:** Accepted (Baseline & Workflow System v1.0)
- **Version:** `1.0.0`
- **Source / Provenance:** Sanitized declarative Home Manager baseline expanded under explicit owner authorization with contemporary research (`docs/research/CONTEMPORARY_WORKFLOW_RESEARCH.md`) and selected architectural concepts extracted from local reference designs.
- **Related Documents:** [Workflow Index](docs/workflow/00-INDEX.md), [Canonical Global Instructions](home/AGENTS.md), [Harness Compatibility Matrix](docs/compatibility/HARNESS_COMPATIBILITY_MATRIX.md), [Decision Log](docs/decisions/DECISION_LOG.md).
- **Maintenance:** Maintained by repository owner (`npcmaul`). Structural changes require review, verification checks, and explicit commit/push approval.

---

## Overview

This repository serves two coupled purposes:

1. **Declarative User Configuration (Nix Flakes + Standalone Home Manager):** Manages global agent instruction symlinks from a single canonical source ([`home/AGENTS.md`](home/AGENTS.md)) and exposes global workflow skills to compatible AI coding harnesses.
2. **Research-Grade Agent Workflow System:** Provides a durable, progressive-disclosure operational knowledge base enabling general-purpose coding agents (Antigravity as primary lead, Codex CLI as independent validator, OpenCode and GitHub Copilot CLI as alternative executors; with Claude Code preserved) to discover rules, recover decisions, execute scoped contracts, query local Graphify (`graphifyy 0.9.122`) knowledge graphs via MCP/CLI, verify evidence, perform independent review, and safely publish work.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture-overview-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/architecture-overview-light.svg">
  <img alt="System overview: human owner with optional Muse and ChatGPT planning support, the repository, Home Manager activation, seven agent harnesses, portable skills, and trust governance" src="docs/assets/architecture-overview-light.svg" width="100%">
</picture>

### Design Philosophy: Skill-First & General-Purpose-Agent-First

Rather than building custom orchestration daemons, background schedulers, or brittle multi-agent frameworks, this system applies a layered model grounded in contemporary engineering practice:

```mermaid
flowchart TB
    L9["Layer 9 — Continuous Improvement & Evaluation"]
    L8["Layer 8 — Authority, Security & Publication Governance"]
    L7["Layer 7 — Evidence, Verification & Audit Artifacts"]
    L6["Layer 6 — Decision Records & Durable Memory"]
    L5["Layer 5 — Task Execution Contracts (scout / ship)"]
    L4["Layer 4 — Project-Specific AGENTS.md & Local Conventions"]
    L3["Layer 3 — Modular Reusable Skills (SKILL.md / ~/.agents/skills/)"]
    L2["Layer 2 — General-Purpose Agent Operating Model (Single Builder)"]
    L1["Layer 1 — Global Instructions (home/AGENTS.md via Home Manager)"]
    L9 --> L8 --> L7 --> L6 --> L5 --> L4 --> L3 --> L2 --> L1
```

> **Scope note:** This layered model belongs to the intent-engineering stage (the Muse planning/critique step) — it structures intent before execution and does not by itself define the whole system architecture shown in the overview above.

- **Global instructions stay thin:** [`home/AGENTS.md`](home/AGENTS.md) stays concise and navigational so it does not consume working memory ("context rot").
- **Procedures live in skills:** Executable workflows live in `skills/<name>/SKILL.md` following the open [Agent Skills specification](https://agentskills.io/specification) so harnesses load them progressively only when triggered.
- **Reference knowledge lives in `docs/`:** Deep rationale, failure modes, trade-offs, and research provenance live in modular markdown documents loaded on demand.

---

## Quick Navigation

| Area | Entry Point | Description |
|---|---|---|
| **Workflow Hub** | [`docs/workflow/00-INDEX.md`](docs/workflow/00-INDEX.md) | Master reading order and domain map (Domains A–J) |
| **Global Instructions** | [`home/AGENTS.md`](home/AGENTS.md) | Canonical rules symlinked to agent harnesses |
| **Foundations** | [`docs/workflow/01-FOUNDATIONS.md`](docs/workflow/01-FOUNDATIONS.md) | Model/Harness/Skills stack, progressive disclosure, epistemic model |
| **Intent & Planning** | [`docs/workflow/02-INTENT-AND-PLANNING.md`](docs/workflow/02-INTENT-AND-PLANNING.md) | Intent briefs, contradiction detection, acceptance criteria |
| **Execution & Collaboration** | [`docs/workflow/03-EXECUTION-AND-COLLABORATION.md`](docs/workflow/03-EXECUTION-AND-COLLABORATION.md) | Execution contracts, `scout` vs `ship`, sequential review |
| **Authority & Security** | [`docs/workflow/04-AUTHORITY-AND-SECURITY.md`](docs/workflow/04-AUTHORITY-AND-SECURITY.md) | Approval matrix, sandboxing limits, publication gates |
| **Engineering & Skills** | [`docs/workflow/05-ENGINEERING-AND-SKILLS.md`](docs/workflow/05-ENGINEERING-AND-SKILLS.md) | TDD, verification, skill authoring, pinning, supply-chain audit |
| **Knowledge, Git & Improvement** | [`docs/workflow/06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md`](docs/workflow/06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md) | Durable memory, worktree isolation, continuous refinement |
| **Research Ledger** | [`docs/research/CONTEMPORARY_WORKFLOW_RESEARCH.md`](docs/research/CONTEMPORARY_WORKFLOW_RESEARCH.md) | Verified primary citations, dates, trade-offs, reference extraction |
| **Compatibility Matrix** | [`docs/compatibility/HARNESS_COMPATIBILITY_MATRIX.md`](docs/compatibility/HARNESS_COMPATIBILITY_MATRIX.md) | Verified discovery paths and gaps across 7 harnesses |
| **Decision Log** | [`docs/decisions/DECISION_LOG.md`](docs/decisions/DECISION_LOG.md) | Architectural Decision Records (ADRs) for this system |
| **Validation & Audit** | [`docs/validation/TRACEABILITY_AND_AUDIT.md`](docs/validation/TRACEABILITY_AND_AUDIT.md) | Requirements matrix and adversarial review results |
| **Templates** | [`docs/templates/`](docs/templates/) | Intent Brief, Execution Contract, Executor Plan, Checkpoint, Handoff, Review, ADR templates |
| **Workflow Skills** | [`skills/`](skills/) | 6 canonical portable `SKILL.md` operational workflows |
| **Workflow Validator** | [`scripts/validate_workflow.py`](scripts/validate_workflow.py) | Stdlib structural, link, `SKILL.md`, and consistency checker |

---

## Core Skills Inventory (6 Canonical Skills)

| Skill | Purpose | Location |
|---|---|---|
| `intent-and-contract` | Elicit intent (`G1–G5`), separate facts/assumptions, detect contradictions, classify `GREEN`/`YELLOW`/`RED`, bind contracts | [`skills/intent-and-contract/SKILL.md`](skills/intent-and-contract/SKILL.md) |
| `repo-plan-and-execute` | Inspect real codebase, author executor-owned execution plan, execute bounded `ship` work | [`skills/repo-plan-and-execute/SKILL.md`](skills/repo-plan-and-execute/SKILL.md) |
| `checkpoint-and-handoff` | Run Option B checkpoints (`C1–C5`, non-waiver rule) and write claim-lineage handoffs | [`skills/checkpoint-and-handoff/SKILL.md`](skills/checkpoint-and-handoff/SKILL.md) |
| `evidence-verification` | Enforce Trust Stack upward corrections, verification-before-completion, and honest reporting | [`skills/evidence-verification/SKILL.md`](skills/evidence-verification/SKILL.md) |
| `independent-review` | Execute sequential read-only precision-first review with security-conservative safeguards | [`skills/independent-review/SKILL.md`](skills/independent-review/SKILL.md) |
| `publication-gate` | Audit Git diffs, full commit history, secrets, and licenses before commits, pushes, or public exposure | [`skills/publication-gate/SKILL.md`](skills/publication-gate/SKILL.md) |

**How the six skills compose — the Option B execution lifecycle:**

```mermaid
flowchart LR
    A["Human Intent<br/>Grill-Light G1–G5"] --> B["Execution Contract<br/>GREEN / YELLOW / RED"]
    B --> C["Executor Plan<br/>inspect repo first"]
    C --> D["Bounded Execution<br/>scout / ship"]
    D --> E["Checkpoint C1–C5<br/>non-waiver rule"]
    E --> F["Evidence Verification<br/>Trust Stack corrections"]
    F --> G["Independent Review<br/>read-only, sequential"]
    G --> H["Publication Gate<br/>secrets · history · licenses"]
    H --> I["Human Acceptance"]
    E -. "C1 = NO / PARTLY: blocked, fix or re-scope" .-> D
```

---

## Declarative Host Integration (`home.nix`) & Private Separation

[`flake.nix`](flake.nix) and [`home.nix`](home.nix) separate public configuration from host-local user identity:
- `home.username` and `home.homeDirectory` are **not** hardcoded in Git.
- Running `home-manager switch --impure --flake ~/Projects/github/npcmaul/dotfiles#default` reads `$USER` and `$HOME` dynamically at evaluation time.
- Pure evaluations (`nix flake check` or CI builds without `--impure`) safely fall back to `"user"` / `"/home/user"`.
- For pure-flake host overrides or machine-specific packages, pass `username` and `extraModules` to `outputs.lib.mkHome` from an untracked, gitignored `local/` flake (never committed).

[`home.nix`](home.nix) manages native global instruction entry points from [`home/AGENTS.md`](home/AGENTS.md) (`~/.gemini/AGENTS.md`, `~/.codex/AGENTS.md`, `~/.config/opencode/AGENTS.md`, `~/.copilot/copilot-instructions.md`, and preserved `~/.claude/CLAUDE.md`), exposes the 6 canonical workflow skills under `~/.agents/skills/<name>` without colliding with OS-managed or tool-specific skills (`omarchy`, `diagnose-crash`, `omarchy-app`, `no-mistakes`), links shared deterministic policy guards (`~/.config/agent-workflow/guards/`) alongside additive native guardrails (`.gemini/config/hooks.json`, `.codex/rules/`, `.config/opencode/plugins/dotfiles-policy-guard.js`, `.copilot/hooks/dotfiles-policy-guard.json`), and wires Antigravity global skill discovery via `~/.gemini/config/skills.json`. Codex rules use one directory-level link so its Nix-store target contains regular `.rules` files. Non-secret reference baselines for mutable harness settings live in [`home/harnesses/`](home/harnesses/).

> [!IMPORTANT]
> Read [`docs/compatibility/HARNESS_COMPATIBILITY_MATRIX.md`](docs/compatibility/HARNESS_COMPATIBILITY_MATRIX.md) before assuming any harness automatically discovers every instruction or skill path identically.

---

## Quickstart (Verification & Activation)

```bash
# 1. Inspect repository state
git status --short

# 2. Check Markdown whitespace and diff hygiene
git diff --check

# 3. Scan working tree and full Git history for secrets (if gitleaks is installed)
gitleaks detect --source . -v

# 4. Run structural workflow validator, unit tests, and hygiene/privacy check
python3 scripts/validate_workflow.py
python3 -m unittest discover -s tests -v
bash skills/publication-gate/scripts/audit_repo_hygiene.sh

# 5. Validate pure Nix flake check & build (without mutating live system)
nix flake check
nix build --no-link .#homeConfigurations.default.activationPackage

# 6. Activate Home Manager on the host using current $USER and $HOME
home-manager switch --impure --flake ~/Projects/github/npcmaul/dotfiles#default
```

**The same sequence as a flow:**

```mermaid
flowchart LR
    S1["1 — Inspect<br/>git status --short"] --> S2["2 — Hygiene<br/>git diff --check"]
    S2 --> S3["3 — Secret scan<br/>gitleaks detect"]
    S3 --> S4["4 — Validate<br/>validate_workflow.py + hygiene audit"]
    S4 --> S5["5 — Pure build<br/>nix build --no-link"]
    S5 --> S6["6 — Activate<br/>home-manager switch --impure"]
```
