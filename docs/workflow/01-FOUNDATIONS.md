# 01 — Foundations: Operating Model, Harness Stack, and Context Engineering

- **Purpose:** Define the foundational philosophy, epistemic vocabulary, computer-architecture analogy, and progressive-disclosure model of this workflow system.
- **Scope:** Knowledge Domain A (Foundations) and Architecture Layer 2 (General-Purpose Agent Operating Model).
- **Status:** Accepted
- **Version:** `1.0.0`
- **Source / Provenance:** Anthropic (*Building effective agents*, *Effective context engineering*, *Agent Skills*); Barry Zhang & Mahesh Murag (*Don't Build Agents, Build Skills Instead*); Philipp Schmid (*The importance of Agent Harness in 2026*); `agentskills.io` specification.
- **Related Documents:** [`00-INDEX.md`](00-INDEX.md), [`CONTEMPORARY_WORKFLOW_RESEARCH.md`](../research/CONTEMPORARY_WORKFLOW_RESEARCH.md), [`05-ENGINEERING-AND-SKILLS.md`](05-ENGINEERING-AND-SKILLS.md).
- **Maintenance:** Revise only when core industry specifications (`agentskills.io`, `agents.md`) or host operational constraints change materially.

---

## 1. Core Philosophy: Skill-First, General-Purpose-Agent-First

### Why It Exists
Early agent architectures frequently built bespoke, single-purpose Python orchestration graphs or fragile multi-agent swarms for every task. As foundation models improved, custom control-flow code aged rapidly into maintenance debt, obscured prompt state, and failed unexpectedly on edge cases.

### Operating Principles
1. **Start with one capable general-purpose agent** rather than building a custom agent runtime or swarm.
2. **Encode repeatable procedures as Skills (`SKILL.md`)**, not hardcoded orchestration scripts or bloated global prompts.
3. **Treat context as a scarce, decaying resource:** Load only what the active step needs (progressive disclosure) and avoid noisy emphatic `IMPORTANT`/`NEVER!` repetition that fights model training.
4. **Enforce constraints via the 5-Layer Trust Stack:** Push invariants as high up the stack as feasible rather than relying solely on prose rules.
5. **Define outcomes and tests first (`SIT`):** Specify Situation, Intent (observable end state), and Test (checkable predicate) rather than micromanaging implementation steps unless safety-critical.
6. **Keep authority explicit and fail closed:** Ambiguity pauses execution for human confirmation rather than guessing.

---

## 1.5 The 5-Layer Trust Stack & "Correction Up The Stack"

When an agent makes a recurring mistake, adding another sentence to `AGENTS.md` is the weakest possible fix. Enforce reliability as high up the Trust Stack as proportionate:

```text
Layer 1 (Strongest): Architecture, Types & Code-Enforced Boundaries
Layer 2:             Deterministic Checks & Automated Validators (tests, lint, gitleaks, scripts)
Layer 3:             Structured Contracts & Templates (Execution Contract, Checkpoints, Handoffs)
Layer 4:             Portable Skills & Written Rules (SKILL.md, home/AGENTS.md)
Layer 5 (Last):      Human Review, Judgment & Explicit Approval Gates
```

- **Upward Correction Rule:** After fixing an error or post-mortem defect, ask whether it belongs in code/architecture (Layer 1) or a deterministic test/validator (Layer 2) before resorting to prose (Layer 4).
- **Prose Honesty:** Never claim a mechanism runs deterministically in an external harness when it only exists as prose guidance in a skill or document.

---

## 2. Epistemic Classification Vocabulary

Agents degrade when they conflate guesses with verified tool outputs, or treat architectural proposals as approved permissions. Every claim in research, planning, execution, or reporting must map cleanly to one class:

| Class | Definition | Required Provenance | Can Authorize Action? |
|---|---|---|---|
| **Verified Fact** | Directly observed in a file read, command output, test run, or verified primary source during the current session | File path + line range, command + output, or verified URL + access date | Informative only |
| **User Decision** | Explicit authorization or choice stated by the human owner for the target task/scope | Conversation record or signed/recorded ADR (`DECISION_LOG.md`) | **Yes** (within stated scope) |
| **Accepted Policy** | Approved operating standard documented in `home/AGENTS.md`, project `AGENTS.md`, or `Accepted` docs | Document title + `Status: Accepted` | **Yes** (within policy bounds) |
| **Historical Decision** | Past decision preserved for auditability, possibly superseded | Dated ADR / commit SHA; marked `Historical` or `Superseded` | **No** (unless reaffirmed) |
| **Proposal** | Unapproved design, recommendation, or future architecture draft | Clearly labeled `Status: Proposed` | **No** — never treat as permission |
| **Assumption** | Unverified premise adopted temporarily to proceed or frame a question | Explicitly flagged in Intent Brief / Report | **No** — must be tested or confirmed |
| **Unknown** | Missing evidence, blocked check, or uninspected state | Exact blocker reason (e.g., network-gated scanner) | **No** — report honestly |
| **Deprecated Practice** | Workflow or pattern intentionally retired due to documented failure or replacement | Linked replacement policy | **No** |

---

## 3. Agent Harness Architecture: The Computer Stack Analogy

Contemporary agent engineering (Zhang & Murag, Anthropic 2025; Schmid, 2026) maps the agent ecosystem onto traditional computing layers:

```text
+---------------------------------------------------------------+
|  SKILLS  ("Applications / Subroutines")                       |
|  Portable SKILL.md workflows, scripts, references, templates  |
+---------------------------------------------------------------+
|  AGENT HARNESS  ("Operating System")                          |
|  AGY, Codex CLI, OpenCode, Gemini CLI, Copilot CLI            |
|  Manages context paging, tool I/O, permissions, sandboxing    |
+---------------------------------------------------------------+
|  CONTEXT WINDOW  ("RAM / Working Memory")                     |
|  Finite attention budget; degrades under noise ("context rot")|
+---------------------------------------------------------------+
|  FOUNDATION MODEL  ("Processor / CPU")                        |
|  Stateless probabilistic reasoning & token generation         |
+---------------------------------------------------------------+
```

### Practical Meaning
- **Model = Processor:** The model provides reasoning, synthesis, and code generation, but has no persistent state, filesystem access, or security boundary of its own.
- **Agent Harness = Operating System:** The harness wraps the model in a Reason–Act–Observe loop, manages working memory (compaction, tool-result pruning, skill loading), exposes tool drivers (shell, editor, MCP), enforces approvals/sandboxes, and persists transcripts.
- **Skills = Applications:** Portable, Git-versioned directory bundles (`SKILL.md` + optional `scripts/`, `references/`, `assets/`) that teach any standards-compliant harness a domain workflow on demand.

### Advantages of This Separation
1. **Model & Harness Portability:** The same `SKILL.md` runs on Antigravity, Codex CLI, OpenCode, Gemini CLI, Claude Code, or Copilot CLI without rewriting Python glue code.
2. **Upgrade Leverage:** Stronger models ("faster CPUs") and improved harnesses ("better OS memory managers") lift every skill automatically.
3. **Thin Scaffolding:** Eliminates custom schedulers, daemons, and framework abstractions that trap prompts behind opaque libraries.

### Critical Limitations (Where the Analogy Breaks Down)
> [!WARNING]
> Do **not** confuse a metaphor with a security boundary. Skills are **not** OS processes.

| OS Concept | Reality in Agent Harnesses | Engineering Mitigation |
|---|---|---|
| **Process Isolation (MMU)** | Loaded `SKILL.md` instructions share the **same context window** as the base prompt and untrusted repo files. | Separate trusted policies from untrusted data; keep approvals outside model prompts. |
| **Ring / Syscall ACLs** | `allowed-tools` in `SKILL.md` is marked **experimental** in `agentskills.io` and is not uniformly enforced across harnesses. | Enforce real security via OS sandboxes (`bwrap`), harness consent prompts, and user approval gates. |
| **Deterministic Bytecode** | `SKILL.md` instructions are natural language interpreted probabilistically—steps can be skipped under context pressure. | Put deterministic invariants (secret scans, schema checks, diff checks) into executable scripts/tests, not prose alone. |

---

## 4. General-Purpose Agent vs. Specialized Subagents

| Dimension | General-Purpose Agent (Default) | Specialized / Subagent Delegation |
|---|---|---|
| **When to use** | Single-repo edits, research + code changes, debugging, sequential workflows | Broad parallel read-only exploration, noisy test log triage, isolated adversarial review |
| **When NOT to use** | Simple 1–3 file tasks (overhead exceeds gain) | Concurrent writes to overlapping files; tasks needing tight shared reasoning |
| **Context impact** | Shared coherent mental model across steps | Keeps parent context clean by isolating noisy exploration in child windows |
| **Failure mode** | Context bloat on long multi-module runs | Handoff loss, conflicting edits, unverified assumptions across agent boundaries |
| **Default rule** | **1 active primary builder by default** | Sequential independent reviewer; max 2 parallel workers only for disjoint paths |

---

## 5. Context Engineering and Progressive Disclosure

**Context Engineering** treats the context window as a finite working memory with diminishing marginal accuracy ("context rot" — Anthropic, Sep 2025). Every redundant rule injected into startup context displaces task-specific evidence and degrades instruction adherence.

### Three-Tier Progressive Disclosure (`agentskills.io`)

```text
Tier 1: DISCOVERY (Always loaded at startup)
  - Global AGENTS.md (~100 lines max)
  - Skill metadata only: `name` + `description` (~100 tokens per skill)
        │
        ▼ (Triggered only when task matches skill description)
Tier 2: ACTIVATION (Loaded on demand)
  - Full `SKILL.md` procedural body (< 500 lines target)
        │
        ▼ (Accessed only when explicitly instructed by workflow)
Tier 3: EXECUTION (Targeted file/script reads)
  - `references/*.md`, `docs/workflow/*.md`, `scripts/*`, `assets/*`
```

### Verification & Trade-Offs
- **How to verify:** Inspect `home/AGENTS.md` line count (< 120 lines), check every `SKILL.md` body (< 500 lines), and verify `description` fields specify explicit trigger conditions ("Use when...").
- **Trade-off:** Progressive disclosure relies on high-signal skill `description` triggers. Poorly worded descriptions cause **under-triggering** (agent misses a rule) or **over-triggering** (noise in context). Test trigger behavior explicitly when creating or revising skills.
