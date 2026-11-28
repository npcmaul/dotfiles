# Contemporary Agent Workflow Research & Provenance Ledger

- **Purpose:** Evidence-grounded research registry establishing primary sources, dates, trade-offs, and epistemic classifications behind this workflow system.
- **Scope:** Phase 1 Contemporary Research + Phase 0 reference extraction from `~/Projects/agent-workspace`.
- **Status:** Validated (URLs and content retrieved and verified on `2026-11-28`)
- **Version:** `1.0.0`
- **Source / Provenance:** Direct retrieval from official specification pages, Anthropic engineering articles, OpenAI/ChatGPT docs, Google Gemini CLI & Antigravity docs, OpenCode docs, and GitHub Docs.
- **Related Documents:** [`01-FOUNDATIONS.md`](../workflow/01-FOUNDATIONS.md), [`HARNESS_COMPATIBILITY_MATRIX.md`](../compatibility/HARNESS_COMPATIBILITY_MATRIX.md), [`DECISION_LOG.md`](../decisions/DECISION_LOG.md).
- **Maintenance:** Re-verify URLs and specification updates whenever upgrading harnesses or changing core conventions.

---

## 1. Verified Primary Source Registry

Every architectural claim below was verified directly on **2026-11-28**.

| ID | Claim / Finding | Primary Source | Verified URL | Pub / Mod Date | Access Date | Evidence Location / Verified Detail | Epistemic Class | Confidence |
|---|---|---|---|---|---|---|---|---|
| **R-01** | Start with the simplest composable patterns (single LLM + tools / deterministic workflows) before adding heavy frameworks or autonomous loops | Anthropic — *Building effective agents* | https://www.anthropic.com/research/building-effective-agents | Pub: `2024-12-19` / Mod: `2026-10-09` | `2026-11-28` | Article JSON-LD & overview distinguishing rigid workflows vs autonomous agents and cautioning against framework bloat | **Established Fact** (vendor engineering standard) | High |
| **R-02** | Context windows suffer diminishing accuracy ("context rot") as noise grows; curate minimal high-signal tokens, prune tool results, and isolate noisy work in subagents | Anthropic — *Effective context engineering for AI agents* | https://www.anthropic.com/research/effective-context-engineering-for-ai-agents | Pub: `2025-09-29` / Mod: `2026-10-18` | `2026-11-28` | Context curation, compaction, memory management, subagent context isolation | **Established Fact** | High |
| **R-03** | Agent Skills package procedural knowledge into directory bundles (`SKILL.md` + scripts + references) loaded via 3-stage progressive disclosure | Anthropic — *Equipping agents for the real world with Agent Skills* | https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills | Pub: `2025-10-16` / Mod: `2026-10-18` | `2026-11-28` | Progressive disclosure design rationale & multi-tier file loading | **Established Fact** | High |
| **R-04** | Open Agent Skills format mandates `name` ($\le 64$ chars `[a-z0-9-]`), `description` ($\le 1024$ chars), optional `license`, `compatibility`, `metadata`, experimental `allowed-tools`, and `< 500` line `SKILL.md` target | Agent Skills Open Standard Specification | https://agentskills.io/specification & https://agentskills.io/skill-creation/best-practices | Updated `2026-08-04` (in spec metadata) | `2026-11-28` | "Frontmatter" table & "Progressive disclosure" sections | **Established Fact** (open standard) | High |
| **R-05** | `AGENTS.md` is an open vendor-neutral Markdown format providing persistent project context across coding harnesses without proprietary YAML schemas | AGENTS.md Open Standard | https://agents.md/ | Verified `2026-11-28` | `2026-11-28` | Specification overview (HTTP 200) | **Established Fact** | High |
| **R-06** | "Don't Build Agents, Build Skills Instead" frames Models = CPUs, Agent Runtimes/Harnesses = OS, Skills = Applications | Barry Zhang & Mahesh Murag (Anthropic, AI Engineer talk); Philipp Schmid — *The importance of Agent Harness in 2026* | https://www.philschmid.de/agent-harness-2026 | `2026-01-05` (Schmid) | `2026-11-28` | Schmid blog: harness wraps AI model to govern durability, tool handling, context, steering; Zhang/Murag talk via AI Engineer summaries | **Interpretation / Architectural Model** | High (with documented security caveats) |
| **R-07** | Codex CLI discovers `AGENTS.md` (`AGENTS.override.md`) and progressively loads skills (name, description, path) capped at 2% context window or ~8,000 chars | OpenAI / ChatGPT Learn Docs | https://learn.chatgpt.com/docs/build-skills.md & https://learn.chatgpt.com/docs/agent-configuration/agents-md | Verified `2026-11-28` | `2026-11-28` | `build-skills.md` progressive disclosure budget paragraph | **Established Fact** | High |
| **R-08** | Gemini CLI discovers user skills in `~/.gemini/skills/` or `~/.agents/skills/` (`.agents/skills/` takes precedence) and prompts user consent via `activate_skill` before injecting `SKILL.md` and granting directory read permission; unpaid/Google One tiers transitioned to Antigravity CLI on June 18, 2026 | Google Gemini CLI Docs | https://geminicli.com/docs/cli/skills/ & https://geminicli.com/docs/cli/gemini-md/ | Notice dated `2026-06-18` | `2026-11-28` | "How it works", "Discovery tiers", "Precedence and aliases", and top banner | **Established Fact** | High |
| **R-09** | Antigravity defaults to `.agents/skills` (`.agent/skills` compat) & `~/.gemini/config/`, uses `AGENTS.md` / `GEMINI.md` rules, and distinguishes `always_on` vs `model_decision` rules | Google Antigravity Docs | https://antigravity.google/docs/skills.md & https://antigravity.google/docs/rules.md | Verified `2026-11-28` | `2026-11-28` | `skills.md` ("Antigravity defaults to `.agents/skills`") and `rules.md` ("Rule vs. Skill") | **Established Fact** | High |
| **R-10** | OpenCode loads global `~/.config/opencode/AGENTS.md` + workspace `AGENTS.md`, and discovers skills in `~/.agents/skills`, `~/.config/opencode/skills`, `~/.claude/skills`, `.opencode/skills`, `.agents/skills` | OpenCode Docs | https://opencode.ai/docs/instructions/ & https://opencode.ai/docs/skills/ | Verified `2026-11-28` | `2026-11-28` | "Scope" (`~/.config/opencode/AGENTS.md`) & "Discovery" table | **Established Fact** | High |
| **R-11** | GitHub Copilot supports `AGENTS.md`, `.github/copilot-instructions.md`, `COPILOT_CUSTOM_INSTRUCTIONS_DIRS`, and Agent Skills (with surface-dependent discovery paths) | GitHub Docs | https://docs.github.com/en/copilot/concepts/agents/about-agent-skills | Verified `2026-11-28` | `2026-11-28` | Copilot custom instructions & agent skills docs | **Established Fact** | High |
| **R-12** | Simply deleting sensitive files in a new commit leaves credentials exposed in Git history; public repos enable secret scanning & push protection; remediation requires revoking/rotating first, then `git-filter-repo` + force push if approved | GitHub Security Docs | https://docs.github.com/en/code-security/concepts/secret-security/secret-scanning & https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository | Verified `2026-11-28` | `2026-11-28` | GitHub secret scanning & sensitive-data removal guides | **Established Fact** | High |

---

## 2. Evaluation of the "Model = Processor, Harness = OS, Skills = Applications" Model

- **Practical Applicability to This Workstation:** High. On this Omarchy Linux workstation with multiple installed harnesses (`AGY`, `Codex CLI`, `OpenCode`, `Gemini CLI`, `Copilot CLI`) and constrained local RAM/GPU resources, keeping domain workflows inside portable `SKILL.md` files rather than bespoke Python agent runtimes enables switching models or harnesses effortlessly without losing institutional memory.
- **Trade-Offs & Limitations (Why It Is an Analogy, Not a Spec):**
  1. *No OS-grade privilege boundary:* Loaded `SKILL.md` instructions share context memory with untrusted repository text. Therefore, safety boundaries **cannot** live solely inside skills; they depend on harness sandboxes (`bwrap`, `--sandbox read-only`), explicit user approval gates, and deterministic scripts.
  2. *Probabilistic vs deterministic execution:* Skills are natural-language prompts that models can misinterpret under context pressure. Every hard gate (diff check, secret scan, tests) must use deterministic CLI checks (`evidence-verification`, `publication-gate`).

---

## 3. Reference Extraction from `~/Projects/agent-workspace`

During Phase 0, `~/Projects/agent-workspace` was inspected strictly read-only to evaluate which concepts merit adoption in `dotfiles` and which were unimplemented speculative designs:

| `agent-workspace` Concept | Nature in Source | Adopted into `dotfiles`? | Rationale |
|---|---|---|---|
| Human as final decision authority; action-specific approvals | Design Contract | **Yes** (`04-AUTHORITY-AND-SECURITY.md`) | Essential defense against silent privilege or Git escalation |
| `scout` (read-only) vs `ship` (write-scoped) task classification | Design Contract | **Yes** (`03-EXECUTION-AND-COLLABORATION.md`, `EXECUTION_CONTRACT.md`) | Prevents audits from accidentally mutating codebases |
| Single-builder default, max-2 worker cap, sequential independent review | Approved Decision | **Yes** (`03-EXECUTION-AND-COLLABORATION.md`, `independent-review`) | Protects workstation thermal/RAM budget and prevents self-confirmation bias |
| Epistemic separation (Facts vs Assumptions vs Proposals vs Decisions) | Policy Rule | **Yes** (`01-FOUNDATIONS.md`, `02-INTENT-AND-PLANNING.md`) | Prevents draft proposals from being treated as authorizations |
| Worktree != OS Security Sandbox; Private Repo != Secret Store | Security Invariant | **Yes** (`04-AUTHORITY-AND-SECURITY.md`, `WORKTREE.md`) | Critical operational safety clarification |
| Handoff, Checkpoint, Review, Synthesis templates | Markdown Templates | **Yes (Simplified)** (`docs/templates/`) | Reduced UUID/runtime ceremony while keeping crisp provenance fields |
| JSONL event-sourcing engine, `flock` lock protocol, 12-state finite state machines, integration state machine schemas | Unimplemented `Design Only` Proposal | **No (Intentionally Omitted)** | Violates Skill-First architecture; introduces high maintenance complexity without demonstrated runtime need (Decision D-003) |

---

## 4. Critical Evaluation of Prompt-Engineering & Intent-Lab Research (v1–v4 Findings)

Design research evaluating prompt-generation vs. execution workflows (`2026-11-28`) informed this system's v1.1 integration. **Status caveat:** the evaluated prompt-validation candidate (`v4`) received a **`REVISE`** verdict (not `PASS`), with 7 open P0 and 13 open P1 findings, while 8 prompt-text gates passed; live benchmark CUJ execution and human calibration remained blocked.

| Evaluated Pattern / Finding | Epistemic Status | Integration Decision in `dotfiles` | Rationale |
|---|---|---|---|
| Separate Intent Brief $\rightarrow$ Execution Contract $\rightarrow$ Executor-owned Execution Plan (post-inspection) | **Supported Principle** | **Adopted** (`02-INTENT-AND-PLANNING.md`, `EXECUTOR_PLAN.md`) | Prevents planners from inventing stale file paths before codebase inspection |
| Option B Grill-Light (`G1–G5`) + Checkpoint (`C1–C5`) | **User-Confirmed Decision** | **Adopted with Safeguards** (`K4-01`, `K4-02`, `K4-25`) | Keeps tasks focused; forbids waiving failed mandatory checks or skipping `G3`/`G4` |
| 5-Layer Trust Stack & "Correction Up The Stack" | **Supported Principle** | **Adopted** (`01-FOUNDATIONS.md`, `05-ENGINEERING-AND-SKILLS.md`) | Stronger than repeating emphatic prose in `AGENTS.md` |
| Verified vs. Unverified Claim Lineage on Handoffs | **Adapted Principle** | **Adopted (Simplified)** (`HANDOFF.md`) | Prevents re-consuming budget without importing custom JSON runtime schemas |
| Precision-first adversarial review with counter-evidence drops | **Supported Principle** | **Adopted with Security Conservatism** (`03-EXECUTION`, `independent-review`) | Cuts review noise while keeping uncertain security/policy risks `UNRESOLVED` |
| Breunig context failure modes & ~200k reset heuristic | **Principle Supported; Threshold Provisional** | **Adapted as Guidance Only** | Treated as calibration note (`PROPOSED-TO-CALIBRATE`), never a hard gate |
| Custom DSPy/GEPA compiler, EvalBench, Go/Goose reviewer binary, DataChain Studio, Generative UI boards | **Unvalidated / Out-of-Scope / Blocked** | **Excluded** (Decision D-007) | Violates zero-new-tool/skill-first constraints |
