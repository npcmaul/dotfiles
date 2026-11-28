# 03 — Execution Contracts, Checkpoints, and Collaboration

- **Purpose:** Define bounded execution (`scout` vs `ship`), executor-owned planning, Option B checkpoints (`C1–C5`), handoffs, and precision-conscious sequential independent review.
- **Scope:** Knowledge Domains C (Execution) and D (Agent Collaboration), plus Architecture Layers 4, 5, and 7.
- **Status:** Accepted
- **Version:** `1.2.0`
- **Source / Provenance:** Extracted governance patterns from `agent-workspace` (D-003), Option B Checkpoint protocol (`2026-11-28`), precision-first review principles, and Phase 1/2 multi-harness Graphify integration (D-009).
- **Related Documents:** [`02-INTENT-AND-PLANNING.md`](02-INTENT-AND-PLANNING.md), [`04-AUTHORITY-AND-SECURITY.md`](04-AUTHORITY-AND-SECURITY.md), [`06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md`](06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md), [`docs/templates/EXECUTOR_PLAN.md`](../templates/EXECUTOR_PLAN.md), [`docs/templates/CHECKPOINT.md`](../templates/CHECKPOINT.md), [`docs/templates/HANDOFF.md`](../templates/HANDOFF.md).
- **Maintenance:** Update if concurrency caps, checkpoint rules, or review standards change.

---

## 1. Execution Contracts & Executor-Owned Implementation Plan

Before editing files on `YELLOW`/`RED` or multi-file `ship` tasks:
1. Confirm the **Execution Contract** ([`EXECUTION_CONTRACT.md`](../templates/EXECUTION_CONTRACT.md)) bounds: `scout` (read-only, empty `write_paths`) vs. `ship` (explicit `write_paths`, forbidden paths, `GREEN`/`YELLOW`/`RED` risk, stop conditions).
2. **Inspect the real repository first** (`git status`, targeted searches, slice reads). Never invent file paths from memory.
3. Produce the **Executor Execution Plan** ([`EXECUTOR_PLAN.md`](../templates/EXECUTOR_PLAN.md)) detailing discovered files, minimal architecture changes, test strategy, dependencies, and rollback risks.

**Invariant:** A `scout` task must never silently convert itself into a `ship` task.

---

## 2. Lightweight Task Lifecycle (File-Based, No Daemon Required)

Track state proportionally in target project ledgers (when maintained by a project, e.g., `docs/TASK_LEDGER.md`) or directly via Checkpoints and Session Handoffs:

```text
PLANNED ──► READY ──► IN_PROGRESS ──► COMPLETED ──► VALIDATED ──► ACCEPTED ──► INTEGRATED
                          │               │
                          ▼               └──► (Reviewer: CHANGES_REQUESTED / REJECTED)
                       BLOCKED
```

- **`COMPLETED` != `VALIDATED` != `ACCEPTED`:** Worker completion claims never bypass verification or human acceptance.

---

## 3. Option B Post-Step Checkpoint (`C1–C5`) & Context Handoff

At the end of a bounded task slice or before consequential transitions, run a lightweight checkpoint ([`CHECKPOINT.md`](../templates/CHECKPOINT.md)):

- **C1 (Completion Test Result):** Did the output meet `G3` (`YES`, `NO`, or `PARTLY`), naming any check that failed?
- **C2 (Remaining Gaps):** What is still missing in one sentence (or `"nothing missing"`)?
- **C3 (Next Smallest Slice):** What is the next smallest task (split if broad)?
- **C4 (User Understanding & Autonomy):** Did the user understand how the output was produced and why main decisions were made? (A `"no"` is recorded without penalty and requires a smaller, clearer next slice.)
- **C5 (Proceed Decision):** Stop or continue? (If continuing on a new task, run `G1–G5`; if stopping, write [`HANDOFF.md`](../templates/HANDOFF.md).)

### Non-Negotiable Checkpoint Safeguards (`K4-01`)
1. **Approval != Verification:** A human `"yes"` at a checkpoint authorizes continuing or accepting a next step—it is **never** proof of technical correctness, scientific validity, source provenance, or safety.
2. **Mandatory Non-Waiver:** A checkpoint **must never waive a failed mandatory verification**. If `C1` is `NO` or `PARTLY`, progression is **blocked** until the failure is fixed or the task is explicitly re-scoped in writing. Re-scoping must never silently strip mandatory safety or evidence requirements.

### Handoff & Context Hygiene
When context grows noisy or work moves between sessions/harnesses, do not assume shared memory exists. Write [`HANDOFF.md`](../templates/HANDOFF.md) including:
- Exact baseline (`path`, `branch`, `HEAD`), modified files, post-edit command results (`PASS`/`FAIL`/`INCONCLUSIVE`).
- **Verified vs. Unverified Claim Lineage:** Claims previously verified against a specific file/source/hash (unchanged) vs. unverified/stale claims that must be re-checked before reuse.

---

## 4. Tool Selection, Resource Discipline, and Failure Recovery

- **Sandboxed First & Minimal Reads:** Use targeted `rg` and line-ranged reads; avoid broad `/` scans and unnecessary installations.
- **Resource Discipline:** Default to **1 active builder**. Use at most **2 concurrent workers** only for strictly disjoint write paths when parallel work is genuinely justified.
- **Fail-Closed Stop Rules:** Stop and escalate when verification is blocked (`INCONCLUSIVE`, never fake `PASS`), owned files contain unexpected dirty changes, secrets/authority conflicts appear, or retry budget (default: 1 initial + 2 retries = 3 max) is exhausted.
- **Recovery:** Never run `git reset --hard`, `git clean`, or overwrite unrelated work. Preserve evidence and isolate root cause first.

---

## 5. Multi-Harness Operating Model, Capability Routing & Independent Review

```text
HUMAN
  │
  ▼
AGY — PRIMARY LEAD ORCHESTRATOR (Decomposition, Delegation, Integration)
  ├──► AGY Workers           (Bounded implementation; isolated worktrees when parallel)
  ├──► OpenCode              (Alternative / specialist execution)
  ├──► GitHub Copilot CLI    (Alternative / specialist execution)
  └──► Codex CLI             (Sequential independent read-only validation)
  │
  ▼
INTEGRATION & HUMAN ACCEPTANCE
```

### Role Ownership & Delegation Discipline
- **AGY (`agy`, Primary Lead):** Owns task decomposition, delegation selection, integration across diffs/worktrees, and final delivery verification.
- **Firstmate (Operational Crew Runtime, where adopted):** Owns worker dispatch, Treehouse sibling-worktree provisioning, `tmux` supervision, wake draining, recovery, and fail-closed teardown for supported harnesses (`agy`, `codex`, `opencode`); `dotfiles` itself adds no competing orchestrator daemon.
- **Codex CLI (Editable Worker & Independent Validator):** Executes bounded tasks in assigned isolated worktrees and runs sequentially in read-only mode (`codex exec -s read-only`) as the default independent validator, citing exact `file:line` evidence.
- **OpenCode & GitHub Copilot CLI:** Alternative/specialist executors scoped to verified runtime compatibility (`opencode` after live provider verification; `copilot` via CLI flags/hooks, unsupported by Firstmate).
- **Capability Routing (Evolving Assessment, Never Rigid Rankings):** Select harnesses using evidence-based suitability across context/repository comprehension, planning quality, tool/MCP/hook compatibility, verification fidelity, and cost. Check host lane capacity and free memory before scaling beyond **1 active writer** (never exceed 2 without verified headroom).

### Independent Review Discipline
- **Evidence-Backed Precision:** Every finding requires concrete `file:line`, specification citation, and triggering input/condition. Drop candidate findings only with recorded counter-evidence.
- **Security-Conservative Safeguard:** Do **not** let precision-first filtering suppress security or policy-critical false negatives. If material security, privacy, or boundary risk lacks sufficient evidence to disprove, retain it explicitly as **`UNRESOLVED`**—never treat absence of proof as proof of safety.
- **Contradiction Resolution:** Never erase dissenting reviewer findings. Reconcile against authoritative precedence (Safety > Active Human Decision > Repo Rules > Global Rules) or escalate to the human owner.

---

## 6. Autonomous Orchestration Responsibilities & Current Status

> [!IMPORTANT]
> Neither **Graphify** (a derived local knowledge/memory layer), **`tmux`** (a terminal multiplexer), nor **MCP connectivity** is an autonomous orchestration runtime. Do not treat MCP tool availability as proof of automated worker lifecycle management.

| Responsibility | Implemented (`2026-11-28`) | Proposed Target Model | Not Implemented (Future Runtime) |
|---|---|---|---|
| **Task decomposition** | **IMPLEMENTED (Manual/Lead):** AGY decomposes tasks via `Intent Brief` + `Execution Contract` + `Executor Plan` | **PROPOSED:** Structured DAG/task slices with explicit dependencies | **NOT IMPLEMENTED:** Automated dependency graph planner/dispatcher |
| **Worker selection & launch** | **IMPLEMENTED (Manual CLI/Session):** Explicit CLI invocations (`codex exec`, `opencode run`, `copilot -p`) via shell and AGY `invoke_subagent` tool | **PROPOSED:** Evidence-based capability routing across harnesses | **NOT IMPLEMENTED:** Automated harness router & reliable headless `agy -p` MCP execution (timed out at 60s) |
| **Execution lifecycle** | **IMPLEMENTED (Conventions):** Markdown lifecycle (`PLANNED` -> `INTEGRATED`) & `C1–C5` checkpoints | **PROPOSED:** Supervised multi-step state transitions without continuous prompting | **NOT IMPLEMENTED:** Persistent scheduler / event-driven state machine daemon |
| **Durable task state** | **IMPLEMENTED (Files):** Repo `TASK_LEDGER.md`, `HANDOFF.md`, `DECISION_LOG.md`, and Graphify `memory/` + `LESSONS.md` | **PROPOSED:** Unified queryable task + artifact checkpoint records | **NOT IMPLEMENTED:** Central durable execution-state engine across restarts |
| **Ownership & worktree isolation** | **IMPLEMENTED (Git/Contracts):** Explicit `write_paths`, sibling Git worktrees, per-worktree `graphify-out/` | **PROPOSED:** Automated pre-flight worktree + graph provisioning per parallel writer | **NOT IMPLEMENTED:** OS-enforced cross-worktree lock manager |
| **Delegation handoff** | **IMPLEMENTED (Templates):** `HANDOFF.md` with claim lineage, branch/`HEAD`, and verification results | **PROPOSED:** Machine-validated handoff envelopes between harnesses | **NOT IMPLEMENTED:** Automated cross-harness handoff ingestion |
| **Dependency management** | **IMPLEMENTED (Docs/Graph):** Graphify `affected` / `query_graph` code dependencies + manual ordering | **PROPOSED:** Explicit task dependency blocking before worker dispatch | **NOT IMPLEMENTED:** Runtime dependency blocker/unblocker |
| **Monitoring & timeout handling** | **IMPLEMENTED (Basic):** Harness command timeouts (`NotificationTimeoutSeconds`, `--print-timeout`) | **PROPOSED:** Heartbeat, stall detection, and bounded idle escalation | **NOT IMPLEMENTED:** Automated worker supervisor/watchdog |
| **Retry & recovery** | **IMPLEMENTED (Policy):** Max-3-attempt stop rule (`03` §4), non-destructive Git recovery | **PROPOSED:** Deterministic retry budgets and worktree checkpoint resume | **NOT IMPLEMENTED:** Automated crash-recovery restart loop |
| **Integration** | **IMPLEMENTED (Lead-Owned):** AGY inspects diffs/worktrees and integrates with explicit Git approval | **PROPOSED:** Staged worktree merge gate after review pass | **NOT IMPLEMENTED:** Automated merge queue |
| **Independent validation** | **IMPLEMENTED:** Sequential read-only `codex exec -s read-only` + deterministic validators | **PROPOSED:** Mandatory post-build review gate before integration | **NOT IMPLEMENTED:** Automated review-loop orchestrator |
| **Human approval boundaries** | **IMPLEMENTED:** `GREEN`/`YELLOW`/`RED` tiers, `K4-01` non-waiver, action-specific Git/system gates | **PROPOSED:** Preserved human sign-off for `RED` and policy transitions | **NOT IMPLEMENTED:** Policy-engine enforcement outside harness prompts/approvals |
