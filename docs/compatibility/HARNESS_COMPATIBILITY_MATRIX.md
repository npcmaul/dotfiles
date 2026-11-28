# Multi-Harness Compatibility Matrix

- **Purpose:** Document verified instruction discovery, skill discovery, progressive disclosure mechanics, and compatibility limitations across harnesses on this workstation.
- **Scope:** Antigravity (CLI/App/IDE), Codex CLI, OpenCode, GitHub Copilot CLI, preserved Claude Code, uninstalled Gemini CLI, and retired Pi.
- **Status:** Validated (Verified against official vendor docs and live local runtime checks on `2026-11-28`)
- **Version:** `1.1.0`
- **Source / Provenance:** Live host symlink inspection, CLI runtime probes (`codex debug prompt-input`, `copilot skill list`, `copilot instruction list`, `opencode debug`), and official vendor documentation (`antigravity.google/docs/`, `developers.openai.com/codex/`, `opencode.ai/docs/`, `copilot help`).
- **Related Documents:** [`home.nix`](../../home.nix), [`home/AGENTS.md`](../../home/AGENTS.md), [`05-ENGINEERING-AND-SKILLS.md`](../workflow/05-ENGINEERING-AND-SKILLS.md), [`DECISION_LOG.md`](../decisions/DECISION_LOG.md).
- **Maintenance:** Update after Home Manager changes or harness CLI upgrades.

---

## 1. Compatibility Overview

> [!IMPORTANT]
> Do **not** assume every harness interprets `AGENTS.md` or `~/.agents/skills/` identically. Use native global entry points referencing canonical [`home/AGENTS.md`](../../home/AGENTS.md), keep `~/.agents/skills/` as the shared skill source where natively supported, and add minimal native adapters only where required.

| Harness | Global Instruction Entry Point | Repo Instruction Path | Global Skill Paths Discovered | Repo Skill Paths | Workstation Posture (`2026-11-28`) |
|---|---|---|---|---|---|
| **Antigravity (AGY)** | `~/.gemini/AGENTS.md` (App/CLI/IDE documented); App/CLI also read `~/.gemini/config/AGENTS.md`; modular `~/.gemini/config/rules/*.md` (frontmatter required) | `AGENTS.md`, `GEMINI.md`, `.agents/AGENTS.md`, `.agents/rules/*.md` | `~/.gemini/config/skills/` (App/CLI/IDE documented) or `~/.gemini/config/skills.json` (documented for App/CLI; runtime-verified on `agy` CLI `1.5.19`); CLI also reads `~/.gemini/antigravity-cli/skills/` & `~/.gemini/skills/` (**not** `~/.agents/skills/` globally) | `.agents/skills/`, `.agent/skills/` | **Active Primary.** `home.nix` links `~/.gemini/AGENTS.md -> home/AGENTS.md` and writes `~/.gemini/config/skills.json` pointing to `~/.agents/skills`. |
| **Codex CLI** | `~/.codex/AGENTS.md` (plus `AGENTS.override.md`) | `AGENTS.md`, `AGENTS.override.md` | `~/.agents/skills/`, `~/.codex/skills/` | `.agents/skills/` | **Active Reviewer.** `home.nix` links `~/.codex/AGENTS.md -> home/AGENTS.md`; `~/.agents/skills/` natively discovered. |
| **OpenCode** | `~/.config/opencode/AGENTS.md` (falls back to `~/.claude/CLAUDE.md` only if missing) | `AGENTS.md` (or `CLAUDE.md` fallback) walked toward root | `~/.agents/skills/`, `~/.config/opencode/skills/`, `~/.claude/skills/` | `.opencode/skills/`, `.agents/skills/`, `.claude/skills/` | **Active Alternative.** `home.nix` links `~/.config/opencode/AGENTS.md -> home/AGENTS.md`; `~/.agents/skills/` natively discovered. |
| **GitHub Copilot CLI** | `~/.copilot/copilot-instructions.md`, `~/.copilot/instructions/*.instructions.md`, `COPILOT_CUSTOM_INSTRUCTIONS_DIRS` | `AGENTS.md`, `CLAUDE.md`, `.claude/CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md` | `~/.agents/skills/` (when `COPILOT_HOME` default), `~/.copilot/skills/` | `.github/skills/`, `.agents/skills/`, `.claude/skills/` | **Active Integrated.** `home.nix` links `~/.copilot/copilot-instructions.md -> home/AGENTS.md`; `~/.agents/skills/` natively discovered. |
| **Claude Code** | `~/.claude/CLAUDE.md` | `CLAUDE.md`, `.claude/CLAUDE.md` | `~/.claude/skills/` | `.claude/skills/` | **Preserved Unchanged.** Existing `~/.claude/CLAUDE.md` declaration in `home.nix` and local `~/.claude/` state preserved untouched. |
| **Gemini CLI** | `~/.gemini/GEMINI.md` (if installed) | `GEMINI.md` | `~/.agents/skills/`, `~/.gemini/skills/` | `.agents/skills/`, `.gemini/skills/` | **Uninstalled.** Do not reinstall; preserve `~/.gemini/` data belonging to Antigravity. |
| **Pi** | `~/.pi/agent/AGENTS.md` (retired) | `AGENTS.md` | `~/.pi/agent/skills/` | Harness-specific | **Retired / Unmanaged.** Removed from `home.nix` (Decision D-008); personal data under `~/.pi/` preserved untouched. |

---

## 2. Verified Compatibility Nuances & Adapters

1. **Antigravity Global Skill Discovery Adapter (`~/.gemini/config/skills.json`):**
   - Antigravity does **not** load `~/.agents/skills/` globally across arbitrary repositories; it only loads `.agents/skills/` from workspace directories and ancestors up to the Git root (which previously masked the gap when invoked from `~`).
   - Instead of duplicating skill folders into `~/.gemini/config/skills/`, `home.nix` generates `~/.gemini/config/skills.json` pointing to `${homeDirectory}/.agents/skills` (note: Antigravity does not expand `~` in `skills.json` entries, so Home Manager resolves `homeDirectory` at evaluation time without hardcoding personal paths in Git).
   - *Surface verification scope:* `skills.json` global discovery is **runtime-verified on Antigravity CLI (`agy` `1.5.19`)** and documented by Antigravity for App and CLI (`customization-discovery.md`); Antigravity IDE (`~/.antigravity-ide`) was not separately probed at runtime for `skills.json` vs `~/.gemini/config/skills/`.
2. **Antigravity Global Rules (`~/.gemini/AGENTS.md`):**
   - `~/.gemini/AGENTS.md` is supported across Antigravity CLI, Antigravity App, and Antigravity IDE as plain `always_on` Markdown without requiring YAML frontmatter (whereas `~/.gemini/config/rules/*.md` silently discards files lacking `trigger:` frontmatter).
   - Managing `~/.gemini/AGENTS.md` in `home.nix` keeps Antigravity App, CLI, and IDE aligned with `home/AGENTS.md` while leaving `~/.gemini/antigravity-cli/`, `~/.gemini/config/config.json`, and `~/.gemini/config/projects/` untouched.
3. **GitHub Copilot CLI Native Entry Point & Skills:**
   - Copilot CLI (`1.0.117`) natively discovers `~/.agents/skills/` as personal skills (verified via `copilot skill list` outside any repository), so no duplicate skill symlinks under `~/.copilot/skills/` are needed.
   - Because Copilot CLI reads `~/.copilot/copilot-instructions.md` rather than `~/.codex/AGENTS.md` or `~/.gemini/AGENTS.md` for global personal instructions, `home.nix` links `.copilot/copilot-instructions.md` directly to `./home/AGENTS.md`.
4. **Distinct Instruction Semantics Across Harnesses:**
   - **OpenCode** falls back to `~/.claude/CLAUDE.md` only when `~/.config/opencode/AGENTS.md` is absent and watches instruction files dynamically; **Codex CLI** supports `AGENTS.override.md` precedence; **Antigravity** caps single rule files at `24 KB` and shares a `20,000`-token rules budget; **Copilot CLI** treats project `CLAUDE.md`/`GEMINI.md`/`AGENTS.md` cumulatively alongside personal `~/.copilot/copilot-instructions.md`.
5. **Omarchy & Tool Skills in `~/.agents/skills/`:**
   - `~/.agents/skills/` holds OS-managed and external skills (`diagnose-crash`, `omarchy`, `omarchy-app`, `no-mistakes`) alongside the 6 Home Manager-linked workflow skills. `home.nix` links individual `.agents/skills/<name>` entries rather than replacing the parent directory.
6. **`SKILL.md` Frontmatter (`allowed-tools`) & Codex Context Budget:**
   - `allowed-tools` remains experimental in `agentskills.io` and is not uniformly enforced; never rely on it for OS/tool security.
   - Codex budgets ~2% of its context window (~8,000 chars fallback) for initial skill listings, so keep global skill count lean and descriptions concise.
