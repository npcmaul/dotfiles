# Agent Workflow System — Master Index

- **Purpose:** Navigational hub, reading sequence, and governance rules for the personal agent workflow knowledge base.
- **Scope:** All workflow architecture documents, research records, harness compatibility guides, templates, and validation reports in `npcmaul/dotfiles`.
- **Status:** Accepted
- **Version:** `1.0.0`
- **Source / Provenance:** Synthesized for `npcmaul/dotfiles` under Phase 2–4 workflow mandate.
- **Related Documents:** [`README.md`](../../README.md), [`home/AGENTS.md`](../../home/AGENTS.md), [`docs/decisions/DECISION_LOG.md`](../decisions/DECISION_LOG.md).
- **Maintenance:** Update whenever documents are added, merged, deprecated, or superseded.

---

## 1. Progressive Disclosure Reading Path

Agents should **not** read every document eagerly. Load only what the current task requires:

1. **Always Active (Startup):** [`home/AGENTS.md`](../../home/AGENTS.md) (global safety, Omarchy, Git, risk routing, and verification guardrails) + Project-local `AGENTS.md`.
2. **Task-Triggered (On Demand via Skill Discovery):** `~/.agents/skills/<skill>/SKILL.md` (procedural steps across the 6 canonical workflow skills: `intent-and-contract`, `repo-plan-and-execute`, `checkpoint-and-handoff`, `evidence-verification`, `independent-review`, `publication-gate`).
3. **Reference Retrieval (When Needed):** Specific sections of `docs/workflow/` or `docs/compatibility/`.

---

## 2. Knowledge Domain Map (Domains A–J)

| Domain | Required Coverage | Authoritative Document |
|---|---|---|
| **A. Foundations** | Philosophy, terminology, epistemic classes, Model/Harness/Skills analogy, context engineering, progressive disclosure | [`01-FOUNDATIONS.md`](01-FOUNDATIONS.md) |
| **B. Intent & Planning** | Intent elicitation, Intent Brief, facts vs assumptions, contradiction detection, goal decomposition, risk classification | [`02-INTENT-AND-PLANNING.md`](02-INTENT-AND-PLANNING.md) |
| **C. Execution** | Execution Contract, `scout`/`ship` lifecycle, tool/skill selection, handoffs, checkpoints, failure recovery, resource limits | [`03-EXECUTION-AND-COLLABORATION.md`](03-EXECUTION-AND-COLLABORATION.md) |
| **D. Agent Collaboration** | Single-builder default, optional specialists, sequential review, delegation criteria, resolving contradictory reviews | [`03-EXECUTION-AND-COLLABORATION.md`](03-EXECUTION-AND-COLLABORATION.md) |
| **E. Authority & Governance** | Human authority, autonomy limits, action approval matrix, filesystem/network/credential/Omarchy/Git/publication gates | [`04-AUTHORITY-AND-SECURITY.md`](04-AUTHORITY-AND-SECURITY.md) |
| **F. Engineering Quality** | TDD, debugging, verification-before-completion, independent review, regression prevention, reproducibility | [`05-ENGINEERING-AND-SKILLS.md`](05-ENGINEERING-AND-SKILLS.md) |
| **G. Skill System** | `SKILL.md` spec, progressive disclosure, discovery, authoring, testing, provenance/pinning, licensing, security audit | [`05-ENGINEERING-AND-SKILLS.md`](05-ENGINEERING-AND-SKILLS.md) |
| **H. Knowledge & Memory** | Durable context, ADRs, provenance, session handoff, stale-doc prevention, refinement & migration | [`06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md`](06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md) |
| **I. Git & Project Isolation** | Repo boundaries, worktrees (vs OS sandboxes), branching, baseline checks, commit/push gates, preserving work | [`06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md`](06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md) & [`WORKTREE.md`](../WORKTREE.md) |
| **J. Continuous Improvement** | Workflow evaluation, skill effectiveness, post-mortems, versioning, avoiding speculative complexity | [`06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md`](06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md) |

---

## 3. Supporting Operational Artifacts

- **Contemporary Research & Source Ledger:** [`docs/research/CONTEMPORARY_WORKFLOW_RESEARCH.md`](../research/CONTEMPORARY_WORKFLOW_RESEARCH.md)
- **Harness Compatibility Matrix:** [`docs/compatibility/HARNESS_COMPATIBILITY_MATRIX.md`](../compatibility/HARNESS_COMPATIBILITY_MATRIX.md)
- **Workflow Decision Log (ADRs):** [`docs/decisions/DECISION_LOG.md`](../decisions/DECISION_LOG.md)
- **Traceability Matrix & Adversarial Audit:** [`docs/validation/TRACEABILITY_AND_AUDIT.md`](../validation/TRACEABILITY_AND_AUDIT.md)
- **Agent Workflow Evaluation:** [`docs/validation/AGENT_WORKFLOW_EVALUATION.md`](../validation/AGENT_WORKFLOW_EVALUATION.md) (deterministic replay scoring; live traces explicitly scoped)
- **Deterministic Structural Validator:** [`scripts/validate_workflow.py`](../../scripts/validate_workflow.py)
- **Reusable Artifact Templates:** [`docs/templates/`](../templates/) (`INTENT_BRIEF`, `EXECUTION_CONTRACT`, `EXECUTOR_PLAN`, `CHECKPOINT`, `HANDOFF`, `INDEPENDENT_REVIEW`, `DECISION_RECORD`)
- **Domain Project & Effort-Sweep Templates:** [`templates/agentic-swe/PLAN_CONTRACT.md`](../../templates/agentic-swe/PLAN_CONTRACT.md), [`templates/ai-agent-arch/README.md`](../../templates/ai-agent-arch/README.md), [`templates/crisp-dm-ds/README.md`](../../templates/crisp-dm-ds/README.md), [`templates/effort-sweep/20_TASK_EFFORT_SWEEP.md`](../../templates/effort-sweep/20_TASK_EFFORT_SWEEP.md)
- **Local Sandbox, Verification Gates & Telemetry:** [`home/sandbox/run-bwrap.sh`](../../home/sandbox/run-bwrap.sh), [`home/sandbox/run-container.sh`](../../home/sandbox/run-container.sh), [`home/guards/verify_gate.py`](../../home/guards/verify_gate.py), [`home/guards/retry_breaker.py`](../../home/guards/retry_breaker.py), [`home/guards/anti_cheat_hook.py`](../../home/guards/anti_cheat_hook.py), [`home/ops/agent_ops_db.py`](../../home/ops/agent_ops_db.py)
- **Historical Environment Log:** [`docs/PROGRESS.md`](../PROGRESS.md)
- **Worktree Primer:** [`docs/WORKTREE.md`](../WORKTREE.md)

---

## 4. Document Lifecycle Statuses

Every document must carry one unambiguous status:

| Status | Meaning | Binding Authority? |
|---|---|---|
| `Proposed` | Draft architecture, recommendation, or future design not yet approved by the owner | **No** — must never be treated as active authorization or policy |
| `Accepted` | Approved by the human owner as active operating policy or design | **Yes** |
| `Validated` | Verified by tests, automated checks, or independent audit against real execution | **Yes** (with cited evidence) |
| `Deprecated` | Retained for historical provenance; superseded by a newer accepted document | **No** — must link to replacement |
| `Historical` | Snapshot of past milestones or reference material preserved for auditability | **No** |
