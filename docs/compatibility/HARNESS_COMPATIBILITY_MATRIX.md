# Multi-Harness Compatibility Matrix

- **Purpose:** Document verified instruction discovery, skill discovery, progressive disclosure mechanics, and compatibility limitations across harnesses present on this workstation.
- **Scope:** Antigravity CLI/IDE, Codex CLI, OpenCode, Gemini CLI, GitHub Copilot CLI, Claude Code, and Pi.
- **Status:** Validated (Verified against live local symlinks and primary vendor docs on `2026-11-28`)
- **Version:** `1.0.0`
- **Source / Provenance:** Host symlink verification (`ls -la` on managed `~/.claude`, `~/.codex`, `~/.config/opencode`, `~/.pi`, `~/.gemini`, `~/.copilot`) and verified vendor docs (`CONTEMPORARY_WORKFLOW_RESEARCH.md`).
- **Related Documents:** [`home.nix`](../../home.nix), [`home/AGENTS.md`](../../home/AGENTS.md), [`05-ENGINEERING-AND-SKILLS.md`](../workflow/05-ENGINEERING-AND-SKILLS.md).
- **Maintenance:** Update after Home Manager changes or harness CLI major upgrades.

---

## 1. Compatibility Overview

> [!IMPORTANT]
> Do **not** assume universal automatic compatibility across all harnesses. Harnesses agree on `AGENTS.md` and `SKILL.md` conceptually, but differ in global filesystem paths, symlink support, consent prompts, and `allowed-tools` enforcement.

| Harness | Global Instruction Path | Repo Instruction Path | Global Skill Paths Discovered | Repo Skill Paths | Host Status (Verified `2026-11-28`) |
|---|---|---|---|---|---|
| **Antigravity (AGY)** | `~/.gemini/AGENTS.md` (and `~/.gemini/config/`) | `AGENTS.md`, `GEMINI.md`, `.agents/rules/` | `~/.agents/skills/`, `~/.gemini/config/skills/` | `.agents/skills/`, `.agent/skills/` | **Active Lead.** `~/.gemini/AGENTS.md` linked manually to `dotfiles/home/AGENTS.md`. |
| **Codex CLI** | `~/.codex/AGENTS.md` | `AGENTS.md`, `AGENTS.override.md` | `~/.agents/skills/`, `~/.codex/skills/` | `.agents/skills/` | **Active Reviewer.** `~/.codex/AGENTS.md` linked via Home Manager (`home.nix`). |
| **OpenCode** | `~/.config/opencode/AGENTS.md` | `AGENTS.md` (walked toward root) | `~/.agents/skills/`, `~/.config/opencode/skills/`, `~/.claude/skills/` | `.opencode/skills/`, `.agents/skills/`, `.claude/skills/` | **Installed.** `~/.config/opencode/AGENTS.md` linked via Home Manager (`home.nix`). |
| **Gemini CLI** | `~/.gemini/GEMINI.md` (or `AGENTS.md` via `settings.json` `fileName`) | `GEMINI.md` (or configured `AGENTS.md`) | `~/.agents/skills/` (precedence), `~/.gemini/skills/` | `.agents/skills/`, `.gemini/skills/` | **Installed.** Note: Google transitioned unpaid/Google One tiers to Antigravity CLI on `2026-06-18`. |
| **GitHub Copilot CLI** | `~/.copilot/copilot-instructions.md` or via `COPILOT_CUSTOM_INSTRUCTIONS_DIRS` | `AGENTS.md`, `.github/copilot-instructions.md` | Surface-dependent (`~/.copilot/skills/` / repo `.github/skills/` / `.agents/skills/`) | `.github/skills/`, `.agents/skills/` | **Installed.** `~/.copilot/` exists; global `home.nix` does **not** currently link `home/AGENTS.md` to `~/.copilot/copilot-instructions.md`. |
| **Claude Code** | `~/.claude/CLAUDE.md` | `CLAUDE.md` (not `AGENTS.md` natively without symlink/import) | `~/.claude/skills/` | `.claude/skills/` | **Prepared / Deferred.** `~/.claude/CLAUDE.md` linked via Home Manager (`home.nix`). |
| **Pi** | `~/.pi/agent/AGENTS.md` | `AGENTS.md` | Harness-specific | Harness-specific | **Configured.** `~/.pi/agent/AGENTS.md` linked via Home Manager (`home.nix`). |

---

## 2. Verified Compatibility Nuances & Limitations

1. **Antigravity (`~/.gemini/AGENTS.md`) Outside `home.nix`:**
   - Currently, `~/.gemini/AGENTS.md` is a direct host symlink to `~/Projects/github/npcmaul/dotfiles/home/AGENTS.md` rather than declared in `home.nix`. We preserve this working link per Decision D-001 rather than colliding with it.
2. **GitHub Copilot CLI Global Instructions:**
   - Copilot CLI discovers repository `AGENTS.md` / `.github/copilot-instructions.md` and user-level `~/.copilot/copilot-instructions.md` (plus `COPILOT_CUSTOM_INSTRUCTIONS_DIRS`), **not** `~/.codex/AGENTS.md` or `~/.gemini/AGENTS.md`.
   - Because `home.nix` does **not** currently link `home/AGENTS.md` to `~/.copilot/copilot-instructions.md`, do **not** claim Copilot CLI automatically inherits global `home/AGENTS.md` unless linked or configured via `COPILOT_CUSTOM_INSTRUCTIONS_DIRS`.
3. **`SKILL.md` Frontmatter Enforcement (`allowed-tools`):**
   - `allowed-tools` is marked **experimental** in `agentskills.io`. Some harnesses (e.g., Codex CLI / OpenCode) may treat it purely as metadata or ignore it, whereas Gemini CLI uses interactive `activate_skill` path-access consent. Never rely on `allowed-tools` alone for security.
4. **Codex Context Budget for Skills:**
   - Codex budgets ~2% of context window (~8,000 chars fallback) for the initial skill list (name, description, path). Keep global skill counts focused and descriptions concise so discovery lists are never truncated unexpectedly.
5. **Omarchy & Tool Skills in `~/.agents/skills/`:**
   - `~/.agents/skills/` currently holds OS-managed and external skills (`diagnose-crash`, `omarchy`, `omarchy-app`, `no-mistakes`). Therefore, `home.nix` links **individual** skill subdirectories (`".agents/skills/<name>"`) for the 6 canonical workflow skills (`intent-and-contract`, `repo-plan-and-execute`, `checkpoint-and-handoff`, `evidence-verification`, `independent-review`, `publication-gate`) rather than owning the `~/.agents/skills` parent directory.
6. **Claude Code & Copilot CLI Skill Exposure:**
   - `home.nix` currently links the 6 workflow skills under `~/.agents/skills/<name>` (discovered natively by AGY, Codex CLI, OpenCode, and Gemini CLI). Copilot CLI (`~/.copilot/skills/`) and Claude Code (`~/.claude/skills/`) do not automatically inherit `~/.agents/skills/` without explicit symlinks or per-project `.agents/skills/` discovery.
