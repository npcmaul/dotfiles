# Multi-Harness Compatibility Matrix

- **Purpose:** Document verified instruction discovery, skill discovery, progressive disclosure mechanics, and compatibility limitations across harnesses on this workstation.
- **Scope:** Antigravity (CLI/App/IDE), Codex CLI, OpenCode, GitHub Copilot CLI, preserved Claude Code, uninstalled Gemini CLI, and retired Pi.
- **Status:** Validated (Verified against official vendor docs and live local runtime checks on `2026-11-28`)
- **Version:** `1.2.0`
- **Source / Provenance:** Live host symlink inspection, CLI runtime probes (`codex debug prompt-input`, `copilot skill list`, `copilot instruction list`, `opencode debug`), Graphify `0.9.122` MCP runtime tests, and official vendor documentation (`antigravity.google/docs/`, `developers.openai.com/codex/`, `opencode.ai/docs/`, `copilot help`).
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

---

## 3. Local MCP & Graphify Integration (`graphifyy 0.9.122`)

All four active harnesses connect over stdio to `~/.local/bin/graphify-mcp` (installed via `uv tool install "graphifyy[mcp,watch,pdf,leiden]"`) and share project graphs and `graphify save-result`/`reflect` memory through `<worktree>/graphify-out/` using the `project_path` parameter. None of these user-owned MCP files are managed by `home.nix`.

| Harness | Native MCP Config Path | Configured Mode & Permissions | Observed Runtime Status (`2026-11-28`) |
|---|---|---|---|
| **Antigravity (`agy`)** | `~/.gemini/config/mcp_config.json` (`mcpServers.graphify`) | Stdio; interactive/session MCP permissions | **Verified** via in-session `call_mcp_tool`; **partially verified** headless `agy -p` (denied without `mcp(graphify/*)` allow rule, timed out at 60s when granted via `--settings`). |
| **Codex CLI** | `~/.codex/config.toml` (`[mcp_servers.graphify]`) | Stdio; `approval_mode = "approve"` on 9 read-only graph tools (`list_prs`/`get_pr_impact`/`triage_prs` remain gated) | **Verified** via `codex exec -s read-only` (without `-c` overrides); existing `keenable`, `cua_repl`, `node_repl` preserved. |
| **OpenCode** | `~/.config/opencode/opencode.json` (`mcp.servers.graphify`) | Stdio (`type: "local"`); existing `keenable` and `websearch: deny` preserved | **Verified** via `opencode run --standalone` and `opencode.log` (`mcp connected server=graphify tools=12`); note `opencode mcp list` CLI intermittently reports `No MCP servers configured` before daemon init. |
| **GitHub Copilot CLI** | `~/.copilot/mcp-config.json` (`mcpServers.graphify`) | Stdio (`type: "local"`, `tools: ["*"]`); builtin `github-mcp-server` preserved | **Verified** via `copilot -p ... --allow-tool='graphify'` and `copilot mcp list`. |

- **Capability Boundary:** `graphify-mcp` exposes 12 read-only tools and 6 `graphify://*` resources (no `remember`/`recall` MCP write tools); memory writes run via `graphify save-result` and `graphify reflect` CLI commands.
- **Current Corpus Coverage:** `--code-only` AST indexing runs locally with zero LLM calls and zero external uploads, skipping Markdown docs (`29` in `dotfiles`, `14` in `thesis-companion-kick-01`) and Nix files (`.nix`, `flake.lock`).

---

## 4. Harness Permissions, Sandboxing & Deterministic Hook Enforcement (`2026-11-28`)

`home.nix` exposes non-secret deterministic guardrails (`~/.config/agent-workflow/guards/`) and additive native adapters without clobbering mutable auth/session files:

| Harness | Native Guardrail Managed by `home.nix` | Native Permission / Sandbox Posture | Verified Runtime Constraints & Unsupported Gaps |
|---|---|---|---|
| **Antigravity (`agy` `1.5.19`)** | `~/.gemini/config/hooks.json` (`PreToolUse` -> `policy-check.sh --harness agy`) | Hook output must always include an explicit `decision` (`allow` or `deny`); `{}` is invalid for `PreToolUse`. | Reference [`settings.baseline.json`](../../home/harnesses/antigravity/settings.baseline.json): `agentMode="auto"`, `enableTerminalSandbox=true`, `toolPermission="proceed-in-sandbox"`, explicit `permissions.deny`/`ask`/`allow` (`Deny > Ask > Allow`) | Linux binary `agy` resolves symlink to `comm=antigravity`; `PreToolUse` stdout `{"decision":"deny"}` and headless `--settings` verified (note: `$schema` is rejected by `agy 1.5.19` CLI `--settings` and omitted). `~/.gemini/antigravity-cli/settings.json` stays mutable locally (not Nix-symlinked). |
| **Codex CLI (`0.172.0`)** | `~/.codex/rules/default.rules` (`prefix_rule` `forbidden`/`prompt`/`allow`) | `sandbox_mode="workspace-write"`, `approval_policy="on-request"`, `[features] hooks=true` ([`config.baseline.toml`](../../home/harnesses/codex/config.baseline.toml), [`hooks.json`](../../home/harnesses/codex/hooks.json)) | Verified via `codex execpolicy check --rules ...`; `default.rules` enforces `forbidden` for common force/delete push forms, `--hard`, `pacman -Rdd`, and `--sync --refresh` on matching literal command prefixes. Prefix rules cannot comprehensively match arbitrary refspecs or combined short flags; the optional `PreToolUse` hook in [`hooks.json`](../../home/harnesses/codex/hooks.json) provides broader shell-command inspection when manually merged into the existing user hook configuration (its current matcher is `Bash` only; it does not guard built-in file edits) (it remains opt-in so existing `~/.codex/hooks.json` and trust hashes are not overwritten). Read-only validator runs cleanly via `codex exec -s read-only`. |
| **OpenCode (`v2.4.2`)** | `~/.config/opencode/plugins/dotfiles-policy-guard.js` (`tool.execute.before` / `setup` bridge) | Reference [`opencode.baseline.json`](../../home/harnesses/opencode/opencode.baseline.json) (`permissions` array `{action, resource, effect}`) | Uses v2 `permissions` ruleset + `update` schema (`permission` object deprecated); `dotfiles-policy-guard.js` bridge verified via Node test. Live `~/.config/opencode/opencode.json` retains API keys outside Git. |
| **GitHub Copilot CLI (`1.0.117`)** | `~/.copilot/hooks/dotfiles-policy-guard.json` (`preToolUse` -> `policy-check.sh --harness copilot`) | Reference [`permissions.baseline.json`](../../home/harnesses/copilot/permissions.baseline.json); CLI flags `--deny-tool`/`--allow-tool`, `--experimental` | `copilot help permissions` confirms `shell(gh pr)` matches single subcommand tokens (cannot allow `gh pr create` without `gh pr merge`), so [`agent_policy_guard.py`](../../home/guards/agent_policy_guard.py) enforces full-command inspection. **Unsupported** as a Firstmate crew harness. |
