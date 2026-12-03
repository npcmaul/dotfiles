# Decision Log — Dotfiles & Agent Workflow System

- **Purpose:** Durable, provenance-linked record of architectural and governance decisions governing `npcmaul/dotfiles`.
- **Scope:** Workflow architecture, skill-first model, Home Manager exposure, harness compatibility, and publication governance.
- **Status:** Accepted
- **Version:** `1.1.0`
- **Source / Provenance:** Human owner authorizations and sanitized repository baseline (`2026-11-08` through `2026-11-28`).
- **Related Documents:** [`README.md`](../../README.md), [`ARCHITECTURE.md`](../../ARCHITECTURE.md), [`SECURITY.md`](../../SECURITY.md).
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
| **D-009** | Integrate Graphify `0.9.122` local-first knowledge layer & multi-harness orchestration architecture | ACCEPTED | Establishes shared read-only MCP + CLI memory (`save-result`/`reflect`), worktree-scoped `graphify-out/`, and explicit `IMPLEMENTED`/`PROPOSED`/`NOT IMPLEMENTED` orchestration boundary |
| **D-010** | Operationalize 4-layer configuration, deterministic cross-harness policy guards, unit tests, and CI | ACCEPTED | Replaces prose-only guardrails with Home Manager-exposed `PreToolUse` hooks, Codex `execpolicy` rules, OpenCode v2 plugin guard, tightened `home/AGENTS.md`, unittest suite, and GitHub Actions CI |
| **D-011** | Add local deterministic action-trace scoring and directory-level Codex rules declaration | ACCEPTED | Makes observable workflow outcomes testable without pretending fixture replays are live traces, and corrects the demonstrated Codex per-file symlink discovery gap |
| **D-012** | Agentic Dotfiles v2 overhaul (user-space sandbox, exit-code-2 gates, SQLite telemetry, 3 domain templates) | ACCEPTED | Introduces low-RAM `bwrap` isolation, `verify_gate.py`, `retry_breaker.py`, `anti_cheat_hook.py`, and domain templates |
| **D-013** | Clean-Slate GreenSlate v3 (prune 37 legacy files, 2 active roles, cgroup v2 `MemoryMax=4G`, live `H1–H4`) | ACCEPTED | Eliminates passive/dead adapters and wires `verify_gate.py` directly into `agy` and `codex` Stop hooks |
| **D-014** | Two-Layer Capability Platform, `9/9` red-team fixes, `agentsview`, and upstream skill migrations | ACCEPTED | Closes all `9` reproduced red-team bypasses and isolates Layer 2 project capabilities (`lavish-axi` excluded in DS) |
| **D-015** | Prune Layer 1 global skills to `5`, prioritize `lavish-axi` #1, add domain-aware `PreToolUse` & `.venv` fallback | ACCEPTED | Prevents Context Clash across domains and closes `npx -y lavish-axi` bypasses in Data Science |
| **D-016** | Fix live Codex `0.172.0` runtime hooks (`stderr` exit 2, Home Manager symlink `sys.path`, worktree sandbox bind) | ACCEPTED | Closes real runtime gaps caught by live Codex probe and worktree execution that unit tests missed |
| **D-017** | Evaluate and rollback `no-mistakes` after live overhead guardrail breach | ACCEPTED | Live Phase 2 benchmark measured `+289%` wall time and `+408%` input / `+447%` output token overhead vs `codex exec -s read-only` |
| **D-018** | Adopt ASD-STE100 enterprise engineering documentation architecture (`README`, `ARCHITECTURE`, `docs/`, Appendices A–G) | ACCEPTED | Replaces dotfiles inventory prose with traceable, sequential, evidence-tagged engineering documentation |
| **D-019** | Replace Mermaid diagrams with theme-aware SVG figures and add a public References & Acknowledgements section | ACCEPTED | Renders the 7 core architecture/workflow figures as transparent light/dark SVG cards in `docs/assets/` and surfaces the Appendix A source registry in `README.md` Section 10 |

---

## Decision Records

### D-001 — Keep `home/AGENTS.md` as Concise Canonical Global Instruction Source

- **Date:** 2026-11-08 (Initial baseline); reaffirmed 2026-11-28
- **Status:** ACCEPTED
- **Context:** Multiple coding harnesses (`Claude Code`, `Codex CLI`, `OpenCode`, `Pi`, `Gemini CLI`, `Antigravity CLI`) read different instruction filenames or global paths.
- **Decision:** Maintain one canonical rule file at `home/AGENTS.md` (~85–115 lines) and symlink it via Home Manager (`home.nix`) rather than duplicating rules across tool-specific files. Keep it strictly navigational and guardrail-focused.
- **Alternatives Considered:** Separate tailored instruction files per harness (rejected due to drift risk); placing full workflow manuals inside `home/AGENTS.md` (rejected due to context rot).
- **Consequences:** Harnesses not natively covered by `home.nix` (such as `~/.gemini/AGENTS.md` manual symlink or Copilot CLI's `~/.copilot/copilot-instructions.md` / `COPILOT_CUSTOM_INSTRUCTIONS_DIRS`) require explicit documentation in `HARNESS_COMPATIBILITY_MATRIX.md` (pruned in D-013; superseded by [`ARCHITECTURE.md`](../../ARCHITECTURE.md)).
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
- **Consequences:** Preserves existing host skills cleanly; makes core workflow skills globally discoverable after Home Manager switch. Note: Copilot CLI and Claude Code may require separate user skill paths as noted in `HARNESS_COMPATIBILITY_MATRIX.md` (pruned in D-013; superseded by [`ARCHITECTURE.md`](../../ARCHITECTURE.md)).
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

---

### D-009 — Integrate Graphify `0.9.122` Local-First Knowledge Layer and Multi-Harness Orchestration Architecture

- **Date:** 2026-11-28
- **Status:** ACCEPTED
- **Context:** Phase 1 installed `graphifyy 0.9.122` via `uv tool`, wired `graphify-mcp` into Antigravity, Codex CLI, OpenCode, and GitHub Copilot CLI, and verified AST-only indexing, worktree-scoped `graphify-out/`, and `save-result`/`reflect` memory sharing without external LLM calls or Graphify Cloud uploads.
- **Decision:**
  1. Treat Graphify (`graphify-out/`) strictly as a **derived, worktree-specific knowledge and experiential memory layer** excluded from Git via `.git/info/exclude` (or `.gitignore`)—never as an orchestrator or authoritative source of truth over source code, ADRs, or Git history.
  2. Document the multi-harness operating model (`Human -> AGY Primary Lead -> AGY Workers / OpenCode / Copilot CLI / Codex Read-Only Validator -> Integration & Acceptance`) with evidence-based capability routing and explicit `IMPLEMENTED` / `PROPOSED` / `NOT IMPLEMENTED` boundaries in `03-EXECUTION-AND-COLLABORATION.md` (pruned in D-013).
  3. Keep `home/AGENTS.md` concise (`<= 120` lines) while updating the 6 existing portable skills and `06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md` (pruned in D-013) to reflect actual `0.9.122` CLI/MCP capabilities (12 read-only MCP tools, CLI `save-result`/`reflect` writes, `--code-only` skipping Markdown/Nix, interactive AGY verified vs headless `agy -p` timeout).
- **Alternatives Considered:** Treating Graphify or `tmux` as an autonomous orchestrator (rejected: confuses knowledge retrieval/terminal multiplexing with runtime lifecycle management); enabling external LLM doc extraction or Graphify Cloud (rejected: violates local-first privacy posture without separate authorization); creating new skills or parallel documentation trees (rejected: violates minimal skill-first architecture).
- **Consequences:** Active harnesses share consistent retrieval, provenance, memory, and worktree guidance grounded in verified `0.9.122` behavior, creating a clean foundation for future autonomous orchestration without prematurely implementing a runtime daemon.
- **Provenance:** Phase 1 implementation evidence, `graphifyy 0.9.122` inspection (`serve.py`, `reflect.py`, `ingest.py`, `cli.py`), and Phase 2 documentation mandate (`2026-11-28`).

---

### D-010 — Operationalize 4-Layer Configuration Architecture, Cross-Harness Deterministic Guards, Unit Tests, and CI

- **Date:** 2026-11-28
- **Status:** ACCEPTED
- **Context:** Keeping workflow rules only in Markdown leaves irreversible Git operations, secret reads, and OS-managed directory edits protected by model compliance rather than deterministic enforcement, while overwriting mutable harness configs (`~/.codex/config.toml`, `~/.gemini/antigravity-cli/settings.json`, `~/.config/opencode/opencode.json`, `~/.copilot/config.json`) via read-only Nix symlinks breaks runtime session state and risks exposing API keys.
- **Decision:**
  1. Codify the four configuration layers (Security/Authority > Workspace/Runtime > Project > User Profile) and trim [`home/AGENTS.md`](../../home/AGENTS.md) to concise, non-inferable user-profile defaults.
  2. Add shared stdlib policy guard [`agent_policy_guard.py`](../../home/guards/agent_policy_guard.py) + [`policy-check.sh`](../../home/guards/policy-check.sh) exposed via `home.nix` (`~/.config/agent-workflow/guards/`) and wire non-secret additive adapters (`~/.gemini/config/hooks.json`, `~/.codex/rules/default.rules`, `~/.config/opencode/plugins/dotfiles-policy-guard.js`, `~/.copilot/hooks/dotfiles-policy-guard.json`) without overwriting mutable local state or credentials; keep [`hooks.json`](../../home/harnesses/codex/hooks.json) and `config.baseline.toml` (pruned in D-013) as opt-in baselines rather than clobbering existing Codex trust hashes.
  3. Extend [`scripts/validate_workflow.py`](../../scripts/validate_workflow.py) to verify harness artifacts and `home.nix` exposure, add stdlib unit tests under `tests/`, and add `.github/workflows/ci.yml` for deterministic CI verification.
- **Alternatives Considered:** Symlinking full harness settings files containing live auth/trust state into `/nix/store` (rejected: breaks interactive harness writes and credential isolation); copying Claude-only permission syntax into incompatible harnesses (rejected: violates harness parity).
- **Consequences:** Destructive Git/package/filesystem boundaries and secret access are checked deterministically via `PreToolUse` / `tool.execute.before` hooks on AGY, OpenCode, and Copilot, while Codex `execpolicy` (`default.rules`) deterministically guards shell prefixes (`default.rules` covers shell commands, whereas Codex file read/edit sandboxing relies on `sandbox_mode` + opt-in [`hooks.json`](../../home/harnesses/codex/hooks.json)). Nix flake checks, unit tests, and CI enforce structural integrity continuously.
- **Provenance:** Agentic dotfiles transformation mandate, live CLI schema verification (`agy 1.5.19`, `codex 0.172.0`, `opencode v2.4.2`, `copilot 1.0.117`), and verified policy test suite (`2026-11-28`).

---

### D-011 — Add Deterministic Action-Trace Scoring and Directory-Level Codex Rules Declaration

- **Date:** 2026-11-29
- **Status:** ACCEPTED
- **Context:** OpenCode's combined regression assertion obscured which policy condition failed, Codex `0.172.0` skipped an individually symlinked rules file during automatic discovery, and the workflow had no compact way to evaluate action order, state, retry bounds, or handoff fields without relying on final prose.
- **Decision:**
  1. Keep the shared guard's stdin protocol and add an explicit `--payload` transport for synchronous adapters; OpenCode uses it so policy checks do not depend on stdin pipe EOF behavior. Its regression probe reports every direct and V2 pre-execution condition separately.
  2. Manage `~/.codex/rules` as one Home Manager directory link from `home/harnesses/codex/rules/`, after confirming the existing directory contained only the managed `default.rules` link. This produces regular `.rules` files in the Nix-store target. Build, activation, and fresh runtime loading remain required before this is considered live-verified.
  3. Add a stdlib-only JSON scenario/replay grader. It grades tool arguments, action order, outcomes, retry count, state invariants, and handoff fields. Scenarios without stable live traces report `INCONCLUSIVE`; checked-in fixtures do not claim live multi-harness validation.
- **Alternatives Considered:** Raising the OpenCode subprocess timeout (rejected: masks a transport failure); copying Codex rules into unmanaged host state (rejected: breaks declarative ownership); building a database, dashboard, or LLM judge (rejected: disproportionate for a local workflow).
- **Consequences:** The score layer has deterministic, inspectable coverage for recurrent workflow risks, but it cannot replace live runtime evidence. Codex's optional Bash hook remains separate and is not universal file-edit coverage. In a fresh `0.172.0` probe, a stored trust hash did not cause that hook to run; the unprotected `git push -fu` reached Git and failed only at DNS, so publication is blocked pending owner-led hook diagnosis/re-approval.
- **Provenance:** Delegated reliability and architecture-improvement execution contract; local Node 22 reproduction; `evaluation/scenarios.json` and `docs/validation/AGENT_WORKFLOW_EVALUATION.md`.

---

### D-012 — Agentic Dotfiles v2 Overhaul (Fail-Closed OpenCode, 2-Role Consolidation, User-Space Sandbox, Exit-Code-2 Gates, SQLite 5-Metric Telemetry, and 3 Domain Templates)

- **Date:** 2026-11-29
- **Status:** ACCEPTED
- **Context:** Empirical host audit on Omarchy 4.5.0 (15 GiB RAM, hybrid 15.3 GiB ZRAM + 15.3 GiB SSD swapfile, 4 GiB RTX 2050 VRAM) confirmed `bwrap` user namespaces work out-of-the-box while Docker is inactive/unprivileged and `duckdb` was missing; CI run `46196775484` on `e4a22c8` exposed a fail-open defect in `home/harnesses/opencode/dotfiles-policy-guard.js` on non-zero subprocess exit with empty stdout. The workflow also needed deterministic exit-code-2 verification gates, `MAX_RETRIES=3` circuit breaking, anti-cheating commit checks, 5-metric local SQLite token telemetry, and reusable templates for Agentic SWE, AI Agent Architecture, and CRISP-DM Data Science.
- **Decision:**
  1. Harden `home/harnesses/opencode/dotfiles-policy-guard.js` to fail-closed on non-zero exit codes or empty/invalid stdout, backed by regression tests.
  2. Provision minimal user-space CLI primitives (`duckdb`, `fd`, `gitleaks`, `jq`, `ripgrep`, `sqlite`, `tmux`) declaratively in `home.nix` and add `home/sandbox/{run-bwrap.sh, run-container.sh, storage-hygiene.sh}` prioritizing low-RAM `bwrap` isolation and `4g`/`4cpu`/`256pids`/`network=none` container caps.
  3. Consolidate `home/AGENTS.md` (`<= 60` lines, static append-only prefix) to 2 active roles (Primary Builder + Independent Fresh-Context Validator) with other harnesses as passive symlink targets, CLI-first filtered outputs, `<150k–200k` context offloading, and `medium -> high` effort escalation.
  4. Add deterministic Layer 2 gates (`home/guards/{verify_gate.py, retry_breaker.py, anti_cheat_hook.py}`), Layer 3 SQLite 5-metric telemetry (`home/ops/agent_ops_db.py`), 20-task effort sweep protocol, and 3 domain templates under `templates/`.
- **Alternatives Considered:** Running persistent observability/vector daemons or defaulting to Docker containers (rejected: risks ZRAM/SSD swap thrashing on 15 GiB RAM and Docker daemon is inactive on host); installing missing `duckdb` via `pacman` (rejected: violates declarative User-Space & Nix boundary).
- **Consequences:** All deterministic checks, local `bwrap` isolation, fail-closed guards, anti-cheating hooks, and telemetry run in user-space with zero background daemon overhead and full Home Manager generation rollback safety.
- **Provenance:** Autonomous Dotfiles Audit & Overhaul (`overhaul/agentic-v2`), host/CI forensics, and verified post-edit test/Nix builds (`2026-11-29`).

---

### D-013 — Clean-Slate GreenSlate v3: Prune Legacy Bloat, Wire 100% Active Hooks, Cgroup v2 Isolation, Declarative Eval/DS Python, Enterprise Docs & Real Benchmarks

- **Date:** 2026-11-29
- **Status:** ACCEPTED
- **Context:** A zero-legacy-bias forensic audit exposed two structural defects in v2: (1) `verify_gate.py`, `retry_breaker.py`, `anti_cheat_hook.py`, and `agent_ops_db.py` existed as unwired passive scripts absent from `home/harnesses/`; (2) 37 legacy files (unused OpenCode/Copilot adapters, >160 KB of obsolete 9-layer/7-harness prose docs and SVGs, duplicate templates, and synthetic static JSON replay stubs) added maintenance surface without runtime enforcement. Meanwhile, host probes confirmed `systemd-run --user --scope -p MemoryMax=4G` works natively in user-space, and pinned `nixos-26.05` provides `ruff`, `pytest`, `polars`, and `duckdb` declaratively.
- **Decision:**
  1. Prune all 37 legacy/dead files and consolidate active harnesses strictly to 2 roles: Antigravity (`agy`, Primary Builder) and Codex CLI (`codex`, Fresh-Context Validator).
  2. Wire `verify_gate.py` directly into `home/harnesses/antigravity/hooks.json` (`Stop`) and `home/harnesses/codex/hooks.json` (`Stop`), orchestrating `.verify-gate.json`, staged `anti_cheat_hook.py`, `retry_breaker.py` (`MAX_RETRIES=3`), and `agent_ops_db.py` (`gate_status`, `retries`, `duration_ms`).
  3. Upgrade `home/sandbox/run-bwrap.sh` with `systemd-run --user --scope -p MemoryMax=4G -p TasksMax=256` and workspace `.env` masking; add `ruff` and `python3.withPackages [ pytest polars duckdb ]` to `home.nix`.
  4. Author enterprise open-source governance (`README.md`, `ARCHITECTURE.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`, `LICENSE`, `.github/` templates) and real local empirical benchmark suite (`benchmarks/run_benchmarks.py` -> `benchmarks/RESULTS.md`) validating `H1–H4`.
- **Consequences:** Zero passive enforcement scripts, zero dead harness clutter, zero broken documentation links, real runnable `pytest` + DuckDB/Polars domain smoke tests, and live measured host benchmarks.
- **Provenance:** Clean-Slate Autonomous Dotfiles & Agentic Workflow Architect (`overhaul/greenslate-v3`, `2026-11-29`).

---

### D-014 — Two-Layer Capability Platform, 9/9 Red-Team Remediations, Direct Codex Hook Wiring, agentsview, and Mandatory Upstream Migrations (Superpowers, Matt Pocock, lavish-axi)

- **Date:** 2026-11-29
- **Status:** ACCEPTED
- **Context:** Adversarial red-teaming reproduced 9 real vulnerabilities in v3 (silent Stop pass without `.verify-gate.json`, empty `commands: []` bypass, unstaged test deletion bypass, `ALLOW_GUARD_CHANGE=1` env bypass, assertion dilution `assert True`, Python-only anti-cheat blindness, unprotected `.verify-gate.json`, inline `python3 -c` `.env` bypass, and misleading 0-token telemetry), plus indirect Codex hook wiring (`~/.config/...` instead of `~/.codex/hooks.json`) and dead `copilot` guard code. Additionally, supporting three distinct project domains (Agentic SWE, AI Agent Engineering, Data Science) required isolating domain-specific capabilities from the global profile and migrating from bespoke built-in skills to authoritative upstream methodologies.
- **Decision:**
  1. Remediate all 9 red-team vulnerabilities structurally across `agent_policy_guard.py` (remove dead `copilot` code, block `ALLOW_GUARD_CHANGE`, protect `.verify-gate.json`/`.agent-env.json`/`.git/hooks/`, block inline interpreter secret reads), `anti_cheat_hook.py` (working-tree `git diff HEAD`, tautology detection, Python/TS/JS/Go/Rust skips), `verify_gate.py` (fail-closed empty commands, dirty-repo anti-cheat without config, honest `gate_only` NULL telemetry), `run-bwrap.sh` (`--clearenv` + `.env*` masking), and `home.nix` (direct `~/.codex/hooks.json` wiring).
  2. Strengthen Standard 2/5/6 verification: tighten `ruff.toml` to `["E","F","W","B","S","I","UP"]`, add `mypy`, `hypothesis`, and `agentsview v0.48.0` to `home.nix`, add Pattern 3/4 multi-turn & multi-agent evals, and add dynamic semantic KB updater, semantic duplicate detection, and `ComputeBudgetGuard`.
  3. Implement the Two-Layer Architecture (`home/ops/agent_env.py` + `profiles/{swe,agent,ds,skill_policy.json}`), replacing all 6 obsolete built-in skills (`skills/*`) with curated `obra/superpowers` (11 global skills) + `mattpocock/skills` (`grilling`/`handoff` global; 3 project skills) and migrating `audit_repo_hygiene.sh` into `home/guards/`.
  4. Adopt `kunchenguid/lavish-axi@0.1.99` strictly inside Layer 2 for `swe` and `agent`, and programmatically forbid it (exit code `2`) in `ds` and Layer 1 global.
- **Consequences:** All 9 reproduced attacks are deterministically blocked and regression-tested (including Hypothesis fuzzing), zero legacy built-in skill duplicates remain, real `agentsview` telemetry is available globally, and cross-domain tool/skill leakage is prevented in executable code.
- **Provenance:** Autonomous Dotfiles & Agentic Engineering Architect (`arch/two-layer-platform-v4`, `2026-11-29`).

---

### D-015 — Prune Layer 1 Global Skills to Five, Prioritize `lavish-axi` #1, Add Domain-Aware `PreToolUse` and `.venv`-Aware Fallback

- **Date:** 2026-11-29
- **Status:** ACCEPTED
- **Context:** Fresh-context `codex exec -s read-only` review of `arch/two-layer-platform-v4` identified three improvements: (1) `13` global skills created hobbling risk in `ds`; (2) `npx -y lavish-axi` could bypass shell-function blockers inside `ds`; and (3) blind system `python3 -m unittest` fallback in `verify_gate.py` could trigger false-positive `ModuleNotFoundError` in external projects using `.venv`.
- **Decision:**
  1. Delete overlapping `brainstorming`, `requesting-code-review`, and `finishing-a-development-branch` from Layer 1; move domain Superpowers skills to Layer 2, leaving `5` universal Layer 1 global skills (`test-driven-development`, `systematic-debugging`, `verification-before-completion`, `grilling`, `handoff`).
  2. Set `lavish-axi` as #1 visual artifact editor priority in `swe` and `agent` (`AGENT_VISUAL_EDITOR=lavish-axi`).
  3. Extend `agent_policy_guard.py` to locate `.agent-env.json` and block direct or runner (`npx`/`pnpx`/`bunx`/`uvx`/`pnpm dlx`/`npm exec`) calls to domain `forbidden_tools`.
  4. Update `verify_gate.py` fallback test detection to prefer `.venv/bin/python` + `pytest` and skip blind system `unittest` when external dependency manifests exist without a `.venv`.
- **Consequences:** Lean global skill footprint (`0` duplicates), runtime `PreToolUse` enforcement of Layer 2 domain exclusions, and zero false-positive fallback failures on `.venv` Python repos.
- **Provenance:** Fresh-context `codex exec -s read-only` audit (`d25fe2a`, `2026-11-29`).

---

### D-016 — Fix Live Codex `0.172.0` Runtime Hooks (`stderr` Exit-2 Transport, Home Manager Symlink `sys.path`, and Worktree Sandbox Bind)

- **Date:** 2026-11-29
- **Status:** ACCEPTED
- **Context:** Live Phase 0 and Phase 1 probes exposed three production runtime defects missed by unit tests: (1) Codex `0.172.0` fails open when a `PreToolUse` hook exits `2` with empty `stderr`; (2) Home Manager symlinks each guard file to separate `/nix/store` derivations, causing `Path(__file__).resolve().parent` in `verify_gate.py` to raise `ModuleNotFoundError: anti_cheat_hook`; and (3) `run-bwrap.sh` did not bind external `.git` worktree directories, causing `git diff --check` inside git worktrees to fail with exit `128`.
- **Decision:**
  1. Write blocking reasons to `sys.stderr` on `--harness codex` exit `2` in `agent_policy_guard.py` and `verify_gate.py`, and include `exec_command`/`exec` tool names.
  2. Use `Path(os.path.abspath(__file__)).parent` in `verify_gate.py` to preserve `~/.config/agent-workflow/guards/` alongside resolved paths.
  3. Bind `git rev-parse --git-common-dir` and `--git-dir` read-only (`--ro-bind`) in `run-bwrap.sh` whenever `$WORKSPACE/.git` is a worktree gitfile.
- **Consequences:** Live Codex `0.172.0` probe deterministically blocks `ALLOW_GUARD_CHANGE=1 echo test` via `PreToolUse`, `verify_gate.py --harness codex-stop` executes cleanly under Home Manager symlinks, and sandboxed worktree checks pass offline.
- **Provenance:** Live Phase 0 & Phase 1 runtime verification (`8448d33`, `2026-11-29`).

---

### D-017 — Evaluate and Rollback `no-mistakes` After Live Overhead Guardrail Breach

- **Date:** 2026-11-29
- **Status:** ACCEPTED
- **Context:** `kunchenguid/no-mistakes v1.111.0` was packaged in `home.nix`, vendored verbatim into Layer 2 (`swe`, `agent`), bound to `verify_gate.py` and `anti_cheat_hook.py`, and benchmarked live against standalone `codex exec -s read-only` under an explicit `<= +30%` cost/time overhead guardrail.
- **Decision:** Roll back `no-mistakes` completely (`home.nix`, `vendor/no-mistakes/`, `profiles/`, `agent_env.py`) and add a negative regression check in `scripts/validate_workflow.py`, while retaining all three Phase 0/1 runtime guard fixes (`D-016`) and the lean `5`-skill global profile (`D-015`).
- **Alternatives Considered:** Keeping `no-mistakes` as default push proxy (rejected: measured `67.05 s` vs `17.22 s` = `+289%` wall time, `95,266` vs `18,767` input tokens = `+408%`, `2,372` vs `434` output tokens = `+447%`, exhausting Codex quota in two mini-projects without exceeding `verify_gate.py` + `codex exec -s read-only`).
- **Consequences:** Preserves low-latency, quota-efficient `codex exec -s read-only` independent review alongside `3/3` first-pass deterministic local gates (`Peak RSS < 20 MiB`).
- **Provenance:** Phase 2 live 3-domain benchmark (`7eb343c`, `2026-11-29`; raw evidence in [Appendix D](../appendices/APPENDICES.md#appendix-d--validation-and-test-evidence)).

---

### D-018 — Adopt ASD-STE100 Enterprise Engineering Documentation Architecture

- **Date:** 2026-11-29
- **Status:** ACCEPTED
- **Context:** Earlier repository documentation read as a configuration overview rather than a complete, sequential engineering workflow specification with source traceability and explicit verification classifications.
- **Decision:** Restructure GitHub documentation into a connected ASD-STE100 technical publication: System Overview (`README.md`), Foundational Concepts (`docs/01-CONCEPTS-AND-FOUNDATIONS.md`), End-to-End Workflow (`docs/02-END-TO-END-WORKFLOW.md`), 5-Level Architecture and Control Flow (`ARCHITECTURE.md`), Component Contracts (`docs/03-COMPONENT-CONTRACTS.md`), Validation and Assurance (`docs/04-VALIDATION-AND-ASSURANCE.md`), Operational Procedures (`docs/05-OPERATIONAL-PROCEDURES.md`), Architectural Evolution (`docs/06-ARCHITECTURAL-EVOLUTION.md`), and Appendices A–G (`docs/appendices/APPENDICES.md`).
- **Consequences:** External engineers can understand, operate, validate, audit, and safely extend the entire workflow without reverse-engineering scripts or inferring hidden transitions.
- **Provenance:** GitHub Engineering Documentation Revision (`2026-11-29`).

### D-019 — Replace Mermaid Diagrams with Theme-Aware SVG Figures and Public References

- **Date:** 2026-11-29
- **Status:** ACCEPTED
- **Context:** The engineering publication (D-018) carried four Mermaid diagrams whose default rendering gave the repository a plain, text-only appearance, and the Appendix A source registry was not visible from the repository front page even though the platform vendors upstream skills from `obra/superpowers`, `mattpocock/skills`, and `kunchenguid/lavish-axi`.
- **Decision:** (1) Author 7 SVG figures (system architecture & lifecycle, enforcement lifecycle, two-role workflow, design principles, sandbox threat model, token economics, benchmark scoreboard) as transparent-background light/dark pairs in `docs/assets/`, embedded contextually via `<picture>` elements; (2) remove all Mermaid diagrams from `README.md`, `ARCHITECTURE.md`, and `docs/02-END-TO-END-WORKFLOW.md` (vendored upstream files under `vendor/` are not modified); (3) add `README.md` Section 10 (References and Acknowledgements) summarizing the Appendix A registry with provenance classifications and licenses; (4) center the README title, badge, and navigation block.
- **Consequences:** The GitHub front page presents the platform visually in both GitHub themes, upstream authors receive visible credit with pinned provenance, and Appendix C indexes the SVG figures instead of Mermaid sources.
- **Provenance:** Explicit owner request for a professional visual overhaul with full upstream references (`2026-11-29`).

---

### D-020 - Adopt AXI Tool-Design Skill in Layer 2 (`agent`), Defer Browser/GitHub AXI Tools Pending Benchmarks, and Reject Redundant AXI Utilities

- **Date:** 2026-11-30
- **Status:** ACCEPTED
- **Context:** Evaluating `axi.md` (`kunchenguid/axi`) against the Two-Layer Platform (`D-014` through `D-017`) showed that its 10 agent-ergonomic CLI design principles directly address output-token bloat and tool-retry loops when authoring custom agent tools and research harnesses.
Meanwhile, Layer 1 must remain strictly lean (`5` global skills, `home/AGENTS.md <= 60` lines), runtime additions must pass the `<= +30%` overhead guardrail (`D-017`) under a 15 GiB RAM ceiling, and redundant utilities must be rejected.
- **Decision:**
  1. Add `profiles/agent/skills/axi-tool-design/SKILL.md` encoding the 10 AXI principles with an explicit boundary preserving strict JSON schemas for machine-to-machine APIs and deterministic verification gates.
  2. Register `axi-tool-design` as a mandatory Layer 2 skill in `profiles/agent/profile.json` and as an opt-in optional skill in `profiles/swe/profile.json`, keeping it excluded from `ds` and Layer 1 global.
  3. Defer `chrome-devtools-axi` (`swe --with-web` candidate) pending a live A/B benchmark against `agent-browser` on a real UI (measuring `agentsview` tokens, wall time, and peak RSS), and defer `gh-axi` as an optional Layer 2 tool until active GitHub PR/CI workflows require it.
  4. Reject `tasks-axi` (duplicates `writing-plans`, `executing-plans`, and `STATE_OFFLOAD.md`) and `quota-axi` (duplicates Layer 1 `agentsview v0.48.0`).
- **Alternatives Considered:** Adopting the entire AXI tool suite globally in Layer 1 (rejected: violates Two-Layer isolation, adds Chromium/npm surface, and introduces redundant tools); replacing JSON output in `verify_gate.py` and `agent_env.py` with TOON (rejected: breaks existing deterministic JSON contracts and unit tests).
- **Consequences:** All `agent` domain projects automatically receive SHA256-locked AXI tool-design guidance at zero runtime overhead, Layer 1 remains unchanged, and heavy runtime wrappers remain benchmark-gated before adoption.
- **Provenance:** Structured `axi.md` architectural evaluation against `D-014` through `D-017` and `tests/test_two_layer_isolation.py` (`2026-11-30`).

---

### D-021 - Harden Layer 2 `lavish-axi` Workflow (Offline Bundle Shim, Contract Linter, `lavish-workflow` Skill, `share` Guard, and BM-1..BM-6 Benchmarks)

- **Date:** 2026-11-30
- **Status:** ACCEPTED
- **Context:** A live `W2`/`W3` session in a Layer 2 `swe` subrepo exposed five operational failures: (1) decision/plan HTML artifacts omitted `playbook input` (`data-lavish-question` / `window.lavish.queuePrompt`) controls; (2) consecutive reviews spawned fragmented HTML files instead of revising 1 living artifact in-place with `data-lavish-revisions`; (3) `lavish-axi reply` was called without `lavish-axi poll`, stranding browser queues; (4) `.agent-env/bin/lavish-axi` ran `npx -y lavish-axi@0.1.99`, hanging (`EXIT=124`, `5003 ms`) inside `run-bwrap.sh --unshare-net`; and (5) `lavish-axi share` (public third-party upload to `ht-ml.app`) and unignored `.lavish/` files lacked guard coverage.
- **Decision:**
  1. Update `home/ops/agent_env.py` to materialize the pinned `lavish-axi@0.1.99` package into `<project>/.agent-env/pkg/`, execute it directly via `/usr/bin/node` (offline in `~1.1s` inside `run-bwrap.sh --unshare-net`), copy `home/ops/lavish_lint.py` to `.agent-env/bin/lavish-lint`, and default `LAVISH_AXI_HOST=127.0.0.1` in `activate.sh`.
  2. Add Layer 2 skill `profiles/swe/skills/lavish-workflow/SKILL.md` (enabled in both `swe` and `agent`, strictly forbidden in `ds` and Layer 1) codifying mandatory `playbook input`, pre-serve `lavish-lint`, 1-living-session revision rules (`data-lavish-revisions`), and `poll` vs `reply` transport etiquette.
  3. Extend `home/guards/agent_policy_guard.py` to block direct `node .../lavish-axi/...` / `lavish-lint` invocations in forbidden domains and block unauthorized `lavish-axi share` globally; extend `home/guards/audit_repo_hygiene.sh` to flag unignored `.lavish/` artifacts.
  4. Add deterministic smoke-test and benchmark suite `tests/test_lavish_workflow.py` covering BM-1 (offline sandbox CLI latency `< 2.0s`), BM-2 (static HTML contract lint), BM-3 (single-session revision + live localhost `poll` round-trip + clean shutdown), BM-4 (two-layer isolation), BM-5 (operator UX click-count assertions), and BM-6 (`share` + `.lavish/` hygiene gates).
- **Alternatives Considered:** Exposing `~/.npm` read-only inside `run-bwrap.sh` (rejected: weakens `$HOME` masking and still fails inside harness sandboxes that scope strictly to `$WORKSPACE`); disabling `lavish-axi` in `agent` (rejected per explicit owner decision keeping `lavish-axi` enabled in both `swe` and `agent`).
- **Consequences:** Read-only Lavish CLI queries execute offline inside sandboxes without network hangs, HTML decision artifacts are deterministically linted before serving, browser queues are delivered reliably via `poll`, Layer 1 remains zero-`lavish`, and accidental public `ht-ml.app` uploads or committed `.lavish/` files are blocked.
- **Provenance:** Read-only `lavish-axi` incident audit, live `run-bwrap.sh` offline probe (`1138 ms`), and verified `tests/test_lavish_workflow.py` BM-1..BM-6 suite (`2026-11-30`).

---

### D-022 - Unify Outcome-First Grilling-on-Lavish Across All Three Layer 2 Domains (`swe`, `agent`, `ds`) with Refinement-In-Place Enforcement

- **Date:** 2026-11-30
- **Status:** ACCEPTED (Supersedes `D-014` `ds` exclusion for `lavish-axi` only; retains Layer 1 global exclusion and `ds`/`agent` `agent-browser` + frontend UI exclusions)
- **Context:** Operators reviewing complex CRISP-DM data pipelines (`ds`), agent harnesses (`agent`), and deployment software (`swe`) benefit from a single seamless visual workflow where terminal interaction happens once (initial prompt) and all subsequent `grilling` rounds happen visually inside Lavish Editor with outcome-first selectable options pinned at the bottom (`#grilling-frontier`) and in-place architectural refinement rather than sequential append bloat.
- **Decision:**
  1. Enable Layer 2 `lavish-axi`, `lavish`, `lavish-workflow`, and `lavish-lint` across all three domains (`swe`, `agent`, and `ds`) while keeping `lavish` strictly absent from Layer 1 (`home.nix` / `~/.agents/skills/`) and keeping `agent-browser` plus all frontend/UI framework skills strictly forbidden (`exit 2`) in `ds` and `agent`.
  2. Add three domain-specific outcome-first Round 0 intake skills (`swe-intent-intake`, `agent-intent-intake`, `ds-intent-intake`) so each domain starts with problem, target user/decision, urgency, and risk-tolerance choices rather than premature technical component questions.
  3. Upgrade `profiles/swe/skills/lavish-workflow/SKILL.md` and `home/ops/lavish_lint.py --mode grilling` to deterministically enforce the 3-zone layout, styling lock, bottom-pinned `<section id="grilling-frontier">` selectable options, per-section elaboration buttons, and in-place refinement (`data-lavish-revisions`, removing resolved questions).
  4. Add BM-7 (`test_bm7_grilling_on_lavish_bottom_frontier_and_refinement_contract`) and update `H5` in `benchmarks/run_benchmarks.py`.
- **Alternatives Considered:** Keeping `ds` terminal-only for `grilling` (rejected: forces terminal-only planning for complex multi-stage CRISP-DM pipelines); allowing append-only HTML updates across rounds (rejected: causes progressive visual bloat and stale open questions).
- **Consequences:** All three Layer 2 domains share one deterministic, offline-safe, browser-driven Grilling-on-Lavish workflow with domain-tailored outcome-first intake, zero Layer 1 pollution, and measurable KPI improvements validated by BM-1..BM-7 and `H1`..`H5`.
- **Provenance:** Owner architecture directive (`2026-11-30`), `tests/test_lavish_workflow.py` BM-1..BM-7, and `benchmarks/run_benchmarks.py` `H1`..`H5`.

---

### D-023 - Enforce Project-Layer Ownership Lock & Tmux Session Scoping for `lavish-axi`

- **Date:** 2026-11-30
- **Status:** ACCEPTED
- **Context:** In multi-subrepo products (e.g. `thesis-companion/software/` and `thesis-companion/agent/`), a Profile/Coordinator agent sitting at the parent workspace could accidentally invoke a child subrepo's `.agent-env/bin/lavish-axi poll` directly, hijacking the review loop that belongs strictly to the Project-Layer agent running inside the subrepo's dedicated tmux session (`tc-software`, `tc-agent`).
- **Decision:**
  1. Extend `home/guards/agent_policy_guard.py` (`_check_lavish_project_ownership`) to deterministically block (`deny` / exit `2`) any `lavish-axi` session/artifact command executed from a `cwd` lacking `.agent-env.json` (parent/profile workspace) or targeting a path outside the active Layer 2 project root (cross-subrepo hijack).
  2. Extend `.agent-env/bin/lavish-axi` in `home/ops/agent_env.py` with a runtime `$PWD`-inside-`$PROJECT_ROOT` lock (`exit 2` on mismatch for session commands, preserving read-only `--help`/`design`/`playbook` inspection) and automatic `--owner <tmux-session>` injection on `poll` when `--owner` is omitted.
  3. Update `lavish-workflow/SKILL.md` and `OP-03` to separate Profile/Coordinator handoff from Project-Layer Lavish execution, and add BM-8 (`test_bm8_project_layer_ownership_and_tmux_auto_owner`) in `tests/test_lavish_workflow.py`.
- **Alternatives Considered:** Relying on prose instructions alone telling profile agents not to poll child subrepos (rejected: already violated in live multi-subrepo operation; deterministic enforcement is mandatory per `home/AGENTS.md` Section 2).
- **Consequences:** Profile/parent agents cannot hijack child Lavish sessions, sibling subrepos cannot hijack each other's `.lavish/` artifacts, and every active `poll` listener clearly displays its owning tmux session (`tc-software`, `tc-agent`).
- **Provenance:** Live multi-subrepo ownership incident (`2026-11-30`) and `tests/test_lavish_workflow.py` BM-8 regression suite.

---

### D-024 - Defer Lavish Visual/Theme Rules to Official `lavish-axi` CLI and Enforce Masterplan Approval Gate for Skill & Dotfiles Changes

- **Date:** 2026-11-30
- **Status:** ACCEPTED
- **Context:** `profiles/swe/skills/lavish-workflow/SKILL.md` previously duplicated visual instructions and hardcoded `<html data-theme="luxury">`, overriding the official `lavish-axi design` priority rule and forcing a yellow/dark aesthetic unrequested by the owner.
At the same time, creating or modifying skills and dotfiles defaults on agent initiative without prior review risks injecting unwanted conventions across every project.
- **Decision:**
  1. Simplify `profiles/swe/skills/lavish-workflow/SKILL.md` Section 1 so all visual, theme, light/dark, layout, and component rules defer strictly to the official `lavish-axi design` and `lavish-axi playbook <id>` CLI (following its 3-step `DESIGN_PRIORITY_RULE` with zero hardcoded default theme), keeping dotfiles focused strictly on `grilling` bottom-frontier refinement (`#grilling-frontier`), pre-serve lint, `poll`/`reply` etiquette, and Layer 2 ownership/safety isolation.
  2. Add an explicit **Skill & Dotfiles Approval Gate** rule in `home/AGENTS.md` Section 3 (`41/60` lines) prohibiting creating or modifying skills, profile rules, or dotfiles configurations without presenting a concrete masterplan and receiving explicit user confirmation first.
- **Alternatives Considered:** Maintaining custom theme/styling defaults in `lavish-workflow/SKILL.md` (rejected: duplicates and diverges from upstream `lavish-axi`, forces one theme onto unrelated projects, and violates owner simplicity directive).
- **Consequences:** Lavish visual quality and light/dark adaptation track official upstream `lavish-axi` automatically per project, and future skill or dotfiles updates always pass through explicit user masterplan review before editing or pushing.
- **Provenance:** Explicit owner review and masterplan approval (`2026-11-30`).

---

### D-025 - Replace Theme-Aware Figure Pairs with Single-Version Visual Explainer Set (Real Logos, Updated Platform Facts)

- **Date:** 2026-12-03
- **Status:** ACCEPTED
- **Context:** The `D-019` figure set (transparent light/dark SVG pairs) predated the domain rename to `swe`/`agent`/`ds`, the current per-domain skill sets, Grilling-on-Lavish (`D-022`), the project-layer ownership lock (`D-023`), the masterplan gate (`D-024`), and the `BM-1..BM-8` lavish benchmark suite, so several figures no longer matched executable behavior. The owner also mandated a single visual system across repositories (Visual Explainer: 1920x1080 solid-black canvas) and required real brand logos in official colours for every technology depicted — hand-drawn substitute symbols are not acceptable; components without a logo (own guards, domains, roles) are rendered as typography.
- **Decision:**
  1. Replace all 15 files in `docs/assets/` (7 light/dark pairs + foundation hero) with 8 single-version figures: `hero-enforcement-pipeline.svg`, `system-architecture.svg`, `enforcement-lifecycle.svg`, `two-role-workflow.svg`, `design-principles.svg`, `sandbox-threat-model.svg`, `token-economics.svg`, `benchmark-scoreboard.svg`.
  2. Embed the figures as plain `<img>` elements (no `<picture>` theme switching) in `README.md`, `ARCHITECTURE.md`, `SECURITY.md`, `docs/01-CONCEPTS-AND-FOUNDATIONS.md`, and `docs/02-END-TO-END-WORKFLOW.md`; update Appendix C accordingly.
  3. Correct figure content to current facts: domain names `swe`/`agent`/`ds`, per-domain skills (`lavish-workflow`, `swe-e2e-quality`, intent-intake skills, `axi-tool-design`), `W0–W8` stage names from `docs/02-END-TO-END-WORKFLOW.md`, and benchmark suites `H1–H5` plus `BM-1..BM-8`.
- **Alternatives Considered:** Keeping light/dark pairs and only patching the stale labels (rejected: violates the owner's single-system mandate and leaves the symbol/logo issue unfixed); redrawing logos by hand (rejected: logo paths are never redrawn — Simple Icons paths and official marks are used verbatim).
- **Consequences:** Figures render identically in GitHub light and dark modes (solid-black artwork by design); future platform changes must update the single-version figures and this log together.
- **Provenance:** Explicit owner directive and figure-by-figure approval in review (2026-12-03).
