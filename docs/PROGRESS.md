# Development Progress

- **Purpose:** Chronological milestone log for this Omarchy + Nix + Home Manager environment and its agent workflow system.
- **Scope:** Workstation environment and `npcmaul/dotfiles` workflow system evolution.
- **Status:** Accepted (Baseline sanitized `2026-11-28`; Workflow System v1.0 active on `PUBLIC` repository)
- **Version:** `1.2.0`
- **Source / Provenance:** Sanitized baseline milestones (`2026-11-08` to `2026-11-10`) and Workflow System v1.0 (`2026-11-28`).
- **Related Documents:** [`README.md`](../README.md), [`docs/workflow/00-INDEX.md`](workflow/00-INDEX.md), [`docs/decisions/DECISION_LOG.md`](decisions/DECISION_LOG.md).
- **Maintenance:** Append verified milestones without introducing machine-specific private identifiers or credentials.

This document tracks the development of this Omarchy + Nix + Home Manager
environment and the workflow built around it.

## Environment

- Workstation: x86_64 Linux laptop
- OS environment: Omarchy (Arch Linux based)
- Architecture: x86_64
- Shell: Bash
- Terminal: Foot
- Editor: Neovim with LazyVim
- Terminal multiplexer: tmux
- Configuration management: Nix Flakes + standalone Home Manager

## Completed milestones

### 1. Reproducibility foundation

- [x] Nix and standalone Home Manager configured.
- [x] Home Manager Flake created and parameterized for public/private identity separation.
- [x] Configuration repository initialized.
- [x] Initial configuration committed and pushed to GitHub.
- [x] Shared agent instructions maintained in `home/AGENTS.md`.

### 2. Shared agent context

- [x] Shared AGENTS.md source created.
- [x] Claude Code instruction path prepared.
- [x] Codex instruction path integrated.
- [x] OpenCode instruction path integrated.
- [x] Pi instruction path integrated.
- [x] Antigravity CLI instruction path linked through `~/.gemini/AGENTS.md`.

### 3. Agent experience

- [x] Codex native login smoke-tested.
- [x] OpenCode reads shared agent instructions.
- [x] Pi configured with custom inference provider.
- [x] Antigravity CLI installed and smoke-tested.
- [x] Claude Code deferred.
- [x] Pi durable-subagents extension removed from the intended setup.

Notes:
- External inference provider quota limits were observed during testing.
- Antigravity CLI is the currently tested alternative.
- Do not assume that all catalogued models or providers are available.

### 4. Developer experience

- [x] Git repository and GitHub remote configured.
- [x] tmux installed and Omarchy configuration inspected.
- [x] tmux session persistence and detach tested.
- [x] Ctrl+B followed by d confirmed as a working detach shortcut.
- [x] Neovim and LazyVim keybindings tested.
- [x] Omarchy tdl development layout tested with OpenCode.

Notes:
- Ctrl+Space detach was inconsistent during testing.
- The tested working fallback is Ctrl+B followed by d.
- The tdl layout combines editor, agent, and terminal panes.
- A tmux layout is workflow integration, not a security sandbox.

### 5. Agent Workflow System v1.0 & Privacy Remediation (`2026-11-28`)

- [x] Research-grade modular workflow documentation (`docs/workflow/00-INDEX.md` through `06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md`) covering Domains A–J.
- [x] Verified primary-source research ledger (`docs/research/CONTEMPORARY_WORKFLOW_RESEARCH.md`) and reference extraction.
- [x] Multi-harness compatibility matrix (`docs/compatibility/HARNESS_COMPATIBILITY_MATRIX.md`).
- [x] Portable `agentskills.io`-compliant workflow skills (`skills/`), linked via Home Manager to `~/.agents/skills/`.
- [x] Reusable Markdown templates (`docs/templates/`) and workflow Decision Log (`docs/decisions/DECISION_LOG.md`).
- [x] Public/private Nix separation (`flake.nix` `mkHome` + dynamic env resolution) and full Git history privacy remediation (`npcmaul` noreply identity).
- [x] Traceability matrix, adversarial audit, and full-history security validation (`docs/validation/TRACEABILITY_AND_AUDIT.md`).

### 6. Workflow System v1.1 Integration — Option B & Trust Stack (`2026-11-28`)

- [x] Integrated Intent / Execution Contract / Executor Execution Plan separation (`EXECUTOR_PLAN.md`, `repo-plan-and-execute`).
- [x] Integrated Option B Grill-Light (`G1–G5`) and Checkpoint (`C1–C5`) protocol with `K4-01`, `K4-02`, and `K4-25` safeguards (`CHECKPOINT.md`, `checkpoint-and-handoff`).
- [x] Migrated risk model to `GREEN` / `YELLOW` / `RED` while preserving former `CRITICAL` controls.
- [x] Added 5-Layer Trust Stack upward-correction rules, security-conservative independent review rules, and stdlib validator (`scripts/validate_workflow.py`).

### 7. Multi-Harness Integration & Pi Cleanup (`2026-11-28`)

- [x] Removed retired Pi declaration (`.pi/agent/AGENTS.md`) from `home.nix` while preserving personal `~/.pi/` data.
- [x] Added native Home Manager global instruction entry points for Antigravity (`~/.gemini/AGENTS.md`) and GitHub Copilot CLI (`~/.copilot/copilot-instructions.md`), preserving Claude (`~/.claude/CLAUDE.md`) and keeping Gemini CLI uninstalled.
- [x] Added Antigravity global skill discovery adapter (`~/.gemini/config/skills.json` -> `${homeDirectory}/.agents/skills`) so all four active harnesses share `~/.agents/skills/`.
- [x] Updated compatibility matrix, decision log (D-008), engineering skill docs, and README against verified runtime discovery behavior.

### 8. Graphify Knowledge Layer & Multi-Harness Architecture Revision (`2026-11-28`)

- [x] Installed `graphifyy 0.9.122` (`mcp`, `watch`, `pdf`, `leiden`) locally via `uv tool` and integrated `graphify-mcp` across Antigravity, Codex CLI, OpenCode, and GitHub Copilot CLI.
- [x] Indexed bounded repositories (`dotfiles`, `thesis-companion-kick-01`) locally (`--code-only`, zero LLM calls), excluding `graphify-out/` via `.git/info/exclude`, and validated cross-harness MCP queries, `save-result`/`reflect` shared memory, and worktree isolation.
- [x] Updated `home/AGENTS.md`, all 6 portable skills, workflow docs (`03`, `06`), `WORKTREE.md`, `HARNESS_COMPATIBILITY_MATRIX.md`, `DECISION_LOG.md` (D-009), and templates with explicit `IMPLEMENTED`/`PROPOSED`/`NOT IMPLEMENTED` orchestration boundaries.

### 9. Agentic Development Environment Transformation (`2026-11-28`)

- [x] Clarified 4-layer configuration hierarchy and trimmed [`home/AGENTS.md`](../home/AGENTS.md) to concise non-inferable user-profile rules.
- [x] Added shared deterministic policy guard ([`agent_policy_guard.py`](../home/guards/agent_policy_guard.py)) plus Home Manager adapters for Antigravity (`.gemini/config/hooks.json`), Codex (`.codex/rules/default.rules`), OpenCode (`.config/opencode/plugins/dotfiles-policy-guard.js`), and GitHub Copilot (`.copilot/hooks/dotfiles-policy-guard.json`) without clobbering mutable local configs or credentials.
- [x] Added deterministic validator extensions (`scripts/validate_workflow.py`), stdlib unit tests (`tests/`), and GitHub Actions CI (`.github/workflows/ci.yml`).
- [x] Follow-up hardening: fail-closed malformed/unknown hook envelopes; inspect common `sudo`, `env`, `timeout`, and shell `-c` wrappers; block destructive push options/refspecs; distinguish Codex and Claude-style Copilot hook payloads; add regression tests and document Codex prefix-rule limitations.
- [x] Fixed Antigravity runtime compatibility: `PreToolUse` requires an explicit `decision`; shared guard now emits `{"decision":"allow"}` for safe AGY calls instead of `{}`, with regression tests for safe command and file-read paths.
- [x] Fixed OpenCode 2 plugin hook registration in [`dotfiles-policy-guard.js`](../home/harnesses/opencode/dotfiles-policy-guard.js) (`ctx.tool.hook("execute.before", ...)` reading `event.input ?? event.args`) and documented verified Codex `0.172.0` symlink/trust-hash caveats.

## In progress

### 6. Project isolation and workflow

- [x] Linked Git worktree documentation and practices established.
- [ ] Ongoing workflow evaluation and skill refinement from real execution.

## Working principles

- Keep project repositories separate from dotfiles.
- Keep secrets, API keys, and machine-local identities out of Git.
- Prefer small, verifiable changes.
- Review diffs before committing.
- Do not treat Git worktrees as security sandboxes.
- Test one agent and one task before attempting parallel agents.
