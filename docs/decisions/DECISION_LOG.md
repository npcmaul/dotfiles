# Decision Log — Dotfiles & Agent Workflow System

- **Purpose:** Durable, provenance-linked record of architectural and governance decisions governing `npcmaul/dotfiles`.
- **Scope:** Workflow architecture, skill-first model, Home Manager exposure, harness compatibility, and publication governance.
- **Status:** Accepted
- **Version:** `1.1.0`
- **Source / Provenance:** Human owner authorizations and sanitized repository baseline (`2026-11-08` through `2026-11-28`).
- **Related Documents:** [`docs/workflow/00-INDEX.md`](../workflow/00-INDEX.md), [`docs/research/CONTEMPORARY_WORKFLOW_RESEARCH.md`](../research/CONTEMPORARY_WORKFLOW_RESEARCH.md).
- **Maintenance:** Append new decisions chronologically (`D-00X`). Never silently rewrite superseded decisions; mark them `SUPERSEDED` and reference the replacement.

---

## Summary Table

| ID | Decision | Status | Rationale |
|---|---|---|---|
| **D-001** | Keep `home/AGENTS.md` as the concise canonical global instruction source | ACCEPTED | Prevents instruction drift across harnesses while keeping startup context lean |
| **D-002** | Adopt Skill-First, General-Purpose-Agent-First architecture over custom orchestration runtime | ACCEPTED | Eliminates daemon/scheduler bloat; aligns with `agentskills.io` progressive disclosure |
| **D-003** | Extract lightweight file-based governance patterns from `agent-workspace`, omit runtime engine | ACCEPTED | Preserves authority gates, `scout`/`ship` scope, and handoff discipline without unbuilt event-sourcing complexity |
| **D-004** | Expose core workflow skills via `home.nix` to `~/.agents/skills/<name>` | ACCEPTED | Enables cross-harness discovery (AGY, Codex, OpenCode, Gemini CLI) without colliding with Omarchy skills |
| **D-005** | Gate `npcmaul/dotfiles` public visibility on full-history security audit | ACCEPTED | Clean HEAD is insufficient; Git history must be verified clean before public exposure |
| **D-006** | Separate public Home Manager config from private host identity and rewrite history cleanly | ACCEPTED | Eliminates local usernames, home paths, hardware models, and personal email from public Git history while keeping Home Manager functional |
| **D-007** | Integrate Option B workflow, 6 portable skills, GREEN/YELLOW/RED autonomy, and deterministic validator | ACCEPTED | Operationalizes Intent/Contract/Executor-Plan split, Option B Grill-Light & Checkpoint safeguards, Trust Stack, and stdlib validator without installing tools or activating Home Manager automatically |
| **D-008** | Align active harness native entry points (AGY, Codex, OpenCode, Copilot), add AGY `skills.json` adapter, and retire Pi | ACCEPTED | Closes verified Antigravity and Copilot discovery gaps while preserving Claude, Antigravity `.gemini` state, and personal `~/.pi/` data |

---

## Decision Records

### D-001 — Keep `home/AGENTS.md` as Concise Canonical Global Instruction Source

- **Date:** 2026-11-08 (Initial baseline); reaffirmed 2026-11-28
- **Status:** ACCEPTED
- **Context:** Multiple coding harnesses (`Claude Code`, `Codex CLI`, `OpenCode`, `Pi`, `Gemini CLI`, `Antigravity CLI`) read different instruction filenames or global paths.
- **Decision:** Maintain one canonical rule file at `home/AGENTS.md` (~85–115 lines) and symlink it via Home Manager (`home.nix`) rather than duplicating rules across tool-specific files. Keep it strictly navigational and guardrail-focused.
- **Alternatives Considered:** Separate tailored instruction files per harness (rejected due to drift risk); placing full workflow manuals inside `home/AGENTS.md` (rejected due to context rot).
- **Consequences:** Harnesses not natively covered by `home.nix` (such as `~/.gemini/AGENTS.md` manual symlink or Copilot CLI's `~/.copilot/copilot-instructions.md` / `COPILOT_CUSTOM_INSTRUCTIONS_DIRS`) require explicit documentation in [`HARNESS_COMPATIBILITY_MATRIX.md`](../compatibility/HARNESS_COMPATIBILITY_MATRIX.md).
- **Provenance:** Initial baseline commit, `home.nix`.

---

### D-002 — Adopt Skill-First, General-Purpose-Agent-First Architecture

- **Date:** 2026-11-28
- **Status:** ACCEPTED
- **Context:** The owner mandated transforming `dotfiles` into a research-grade workflow system without building a complex orchestration platform unless justified.
- **Decision:** Standardize on general-purpose agent harnesses augmented by modular `SKILL.md` workflows (`agentskills.io` v2026 spec), single active builder by default, and sequential independent review.
- **Alternatives Considered:** Building a custom Python orchestrator daemon and multi-agent swarm engine (rejected for excessive operational overhead, memory cost, and premature abstraction).
- **Consequences:** Deterministic checks (secret scanning, diff hygiene, test runs) must be implemented via explicit scripts/CLI tools invoked by skills rather than relying solely on prose instructions.
- **Provenance:** Workflow Mandate Section 1 & Phase 2; Anthropic (*Building effective agents*, *Agent Skills*); `agentskills.io`.

---

### D-003 — Extract Governance Patterns from `agent-workspace`; Omit Custom Runtime Engine

- **Date:** 2026-11-28
- **Status:** ACCEPTED
- **Context:** `~/Projects/agent-workspace` (reference only) explored both strong human-authority governance (`scout`/`ship` scopes, immutable approval bindings, fail-closed checks, structured handoffs) and a speculative runtime design (JSONL event sourcing, `flock` locking, 12-state finite state machines, integration state machines).
- **Decision:** Adopt the lightweight governance concepts, epistemic distinctions, `scout`/`ship` scoping, and Markdown templates (`INTENT_BRIEF`, `EXECUTION_CONTRACT`, `HANDOFF`, `INDEPENDENT_REVIEW`) as human/agent-readable workflows. Do **not** adopt the unimplemented JSONL event-sourcing engine, custom lock protocol, or runtime daemon specs.
- **Alternatives Considered:** Porting `agent-workspace` JSON schemas and runtime specifications wholesale into `dotfiles` (rejected: violates skill-first design and creates unvalidated complexity).
- **Consequences:** `agent-workspace` remains untouched as read-only historical reference; `dotfiles` carries only validated, executable workflows.
- **Provenance:** Phase 0 reference audit of `~/Projects/agent-workspace`.

---

### D-004 — Expose Core Workflow Skills via `home.nix` to `~/.agents/skills/<name>`

- **Date:** 2026-11-28
- **Status:** ACCEPTED
- **Context:** Host audit showed `~/.agents/skills/` already holds OS-provided and tool skills (`omarchy`, `diagnose-crash`, `omarchy-app`, `no-mistakes`), and primary research confirmed `~/.agents/skills/` is the interoperable discovery directory across AGY, Codex CLI, OpenCode, and Gemini CLI.
- **Decision:** Store portable workflow skills in `dotfiles/skills/<skill-name>/` and symlink individual skill directories into `~/.agents/skills/<name>` via `home.nix` rather than symlinking the parent `~/.agents/skills` folder.
- **Alternatives Considered:** Symlinking all of `~/.agents/skills` (rejected: would clobber Omarchy and `no-mistakes` skills); storing skills only inside `dotfiles/.agents/skills/` (rejected: agents running in other project repositories would not discover them globally).
- **Consequences:** Preserves existing host skills cleanly; makes core workflow skills globally discoverable after Home Manager switch. Note: Copilot CLI and Claude Code may require separate user skill paths as noted in [`HARNESS_COMPATIBILITY_MATRIX.md`](../compatibility/HARNESS_COMPATIBILITY_MATRIX.md).
- **Provenance:** Verified host directory inspection + `geminicli.com`, `opencode.ai`, `learn.chatgpt.com`, `antigravity.google` docs.

---

### D-005 — Gate `npcmaul/dotfiles` Public Visibility on Full-History Security Audit

- **Date:** 2026-11-28
- **Status:** ACCEPTED
- **Context:** Owner conditionally authorized transitioning `npcmaul/dotfiles` from `PRIVATE` to `PUBLIC` for the Workflow System v1.0 milestone, strictly contingent on passing Phase 6 publication security gates.
- **Decision:** Require (1) full working-tree + Git-history secret scan (`gitleaks detect --source . -v`), (2) inspection of all historical commits for private machine values or credentials, (3) verification that history is clean, and (4) verification of `.gitignore` and attribution/license posture. This record does **not** grant standing authorization for future visibility changes on any other repository.
- **Alternatives Considered:** Scanning only HEAD (rejected: historical commits remain publicly readable once published).
- **Consequences:** Triggered full-history privacy remediation under D-006 once personal username, hardware model, provider notes, and personal email were found in historical commits.
- **Provenance:** GitHub security documentation; Workflow Mandate Phase 6.

---

### D-006 — Public/Private Nix Separation and Complete History Sanitization

- **Date:** 2026-11-28
- **Status:** ACCEPTED
- **Context:** Initial commits contained a hardcoded local OS username, absolute home path, personal Git email, workstation hardware model, and provider quota notes. With `npcmaul/dotfiles` public, keeping those in Git history violates publication privacy standards.
- **Decision:** Parameterize `flake.nix` (`lib.mkHome` + `homeConfigurations.default` reading `USER`/`HOME` under `--impure` with generic pure fallbacks `"user"`/`"/home/user"`), ignore `local/` and `local.nix` in `.gitignore`, sanitize `docs/PROGRESS.md` and provenance docs, and rewrite the entire Git history under the privacy-preserving GitHub noreply identity (`npcmaul <171532778+npcmaul@users.noreply.github.com>`).
- **Alternatives Considered:** Only editing HEAD (rejected: historical objects remain accessible in Git); storing a dummy username without dynamic resolution (rejected: would break the owner's local `home-manager switch` workflow).
- **Consequences:** Both pure flake checks and host `--impure` Home Manager switches work cleanly while keeping local identity and machine details completely out of public Git history.
- **Provenance:** Explicit owner authorization for complete privacy sanitization and `--force-with-lease` push on `2026-11-28`.

---

### D-007 — Integrate Option B Workflow, Six Portable Skills, Risk Migration, and Deterministic Validator

- **Date:** 2026-11-28
- **Status:** ACCEPTED
- **Context:** Phase 0/1 synthesis of contemporary workflow research highlighted gaps in executor-owned planning separation, Option B Grill-Light (`G1–G5`) and Checkpoint (`C1–C5`) rigor, Trust Stack upward-correction rules, security-conservative independent review, and automated structural validation.
- **Decision:**
  1. Expand canonical portable skills from 4 to **6** (`intent-and-contract`, `repo-plan-and-execute`, `checkpoint-and-handoff`, `evidence-verification`, `independent-review`, `publication-gate`) under `skills/` and expose the 2 additions in `home.nix` without running `home-manager switch` automatically.
  2. Adopt Option B Grill-Light (`G3` mandatory whenever triggered; `G4` mandatory for factual/evidence work or explicitly `N/A`; `GREEN` tasks may run with 0 questions) and Checkpoint (`C1 = NO/PARTLY` blocks progression; checkpoint approval never waives failed mandatory verification; supply inputs screened against `K4-25`).
  3. Migrate risk labels to `GREEN` / `YELLOW` / `RED` while preserving all former `CRITICAL` controls (explicit authorization, destructive-op backup/recovery plan where applicable, full verification).
  4. Enforce evidence-backed, precision-conscious independent review that retains uncertain security/policy issues as `UNRESOLVED`.
  5. Add stdlib-only deterministic structural validator `scripts/validate_workflow.py` (no external tools or orchestration runtime added).
- **Alternatives Considered:** Keeping 4 skills by overloading `intent-and-contract` (rejected for clarity across planning vs checkpointing); building LLM-judge or prompt-compiler infrastructure (rejected per constraints).
- **Consequences:** Cleaner separation of human intent, bounded contract, and executor plan; all 6 skills remain portable via `~/.agents/skills/` once the owner chooses to run `home-manager switch`.
- **Provenance:** Explicit Phase 1 approval and user refinements on `2026-11-28`.

---

### D-008 — Align Active Harness Native Entry Points, Add Antigravity `skills.json` Adapter, and Retire Pi

- **Date:** 2026-11-28
- **Status:** ACCEPTED
- **Context:** Live host inspection and vendor doc verification revealed: (1) Antigravity had no `~/.gemini/AGENTS.md` symlink and does not globally scan `~/.agents/skills/` outside `~`, requiring `~/.gemini/config/skills/` or `~/.gemini/config/skills.json`; (2) GitHub Copilot CLI (`1.0.117`) natively scans `~/.agents/skills/` but requires `~/.copilot/copilot-instructions.md` for global personal instructions; (3) Pi is no longer active; (4) Gemini CLI is uninstalled; (5) Claude Code configuration must remain preserved.
- **Decision:**
  1. Manage `~/.gemini/AGENTS.md` and `~/.copilot/copilot-instructions.md` in `home.nix` pointing to `./home/AGENTS.md`, alongside existing `.codex/AGENTS.md`, `.config/opencode/AGENTS.md`, and preserved `.claude/CLAUDE.md`.
  2. Add a single native Antigravity adapter at `~/.gemini/config/skills.json` in `home.nix` referencing `"${homeDirectory}/.agents/skills"` rather than duplicating skill directories (refines D-004's global discovery assumption for Antigravity).
  3. Remove `.pi/agent/AGENTS.md` from `home.nix` so Home Manager drops the managed symlink cleanly while preserving all unmanaged personal data under `~/.pi/`.
- **Alternatives Considered:** Duplicating 6 skill symlinks into `~/.gemini/config/skills/` (rejected: unnecessary duplication when `skills.json` bridges `~/.agents/skills` cleanly—runtime-verified on `agy` CLI `1.5.19` and documented for Antigravity App, while Antigravity IDE was not separately probed at runtime); deleting `~/.pi/` (rejected: violates preservation of personal user data).
- **Consequences:** All four active CLI harnesses (Antigravity CLI `agy`, Codex CLI, OpenCode, GitHub Copilot CLI) share one canonical `home/AGENTS.md` and one shared `~/.agents/skills/` directory via minimal native adapters (GUI Antigravity App/IDE rely on documented `~/.gemini/` support without separate runtime probes); Claude and personal Pi/Antigravity state remain intact.
- **Provenance:** Live host inventory, official docs (`antigravity.google/docs/`, `opencode.ai/docs/`, `developers.openai.com/codex/`, `copilot help`), and owner integration mandate (`2026-11-28`).
