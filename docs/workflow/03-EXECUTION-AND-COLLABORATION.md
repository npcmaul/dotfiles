# 03 — Execution Contracts and Agent Collaboration

- **Purpose:** Define bounded task execution (`scout` vs `ship`), task lifecycle, handoff, recovery, and single-builder / sequential-review collaboration rules.
- **Scope:** Knowledge Domains C (Execution) and D (Agent Collaboration), plus Architecture Layers 4, 5, and 7.
- **Status:** Accepted
- **Version:** `1.0.0`
- **Source / Provenance:** Extracted and simplified from `agent-workspace` governance contracts (Decision D-003) and Anthropic multi-agent patterns (*Building effective agents*).
- **Related Documents:** [`02-INTENT-AND-PLANNING.md`](02-INTENT-AND-PLANNING.md), [`04-AUTHORITY-AND-SECURITY.md`](04-AUTHORITY-AND-SECURITY.md), [`docs/templates/EXECUTION_CONTRACT.md`](../templates/EXECUTION_CONTRACT.md), [`docs/templates/HANDOFF.md`](../templates/HANDOFF.md).
- **Maintenance:** Update if workstation concurrency caps or handoff schemas change.

---

## 1. Execution Contracts & Task Classes

For any non-trivial task, formalize bounds using an **Execution Contract** (template: [`docs/templates/EXECUTION_CONTRACT.md`](../templates/EXECUTION_CONTRACT.md)) rather than open-ended instructions:

| Field | Requirement |
|---|---|
| **Task Class** | `scout` (strictly read-only; empty `write_paths`) or `ship` (explicit `write_paths` + write approval) |
| **Owned / Write Paths** | Exact directories/files permitted for modification; everything else is read-only or forbidden |
| **Forbidden Paths** | Sibling repos, `/usr/share/omarchy`, `/etc/mise`, credentials, unrelated dirty worktrees |
| **Inputs & Dependencies** | Authoritative specs, prior task completion, verified Git baseline |
| **Acceptance Criteria** | Observable pass/fail definitions |
| **Verification Commands** | Exact commands to run after final edits |
| **Retry & Time Budget** | Max retries (default: 1 initial + 2 retries = 3 attempts max) and stop conditions |
| **Risk Tier** | `LOW`, `MEDIUM`, `HIGH`, or `CRITICAL` |

**Invariant:** A `scout` task must never silently escalate into a `ship` task. Scope or permission expansion requires explicit human re-authorization.

---

## 2. Lightweight Task Lifecycle (File-Based, No Daemon Required)

Unlike heavy orchestration runtimes, a general-purpose workflow tracks task state cleanly in target project ledgers (when maintained by a project repository, e.g., `docs/TASK_LEDGER.md`) or via structured session handoffs ([`HANDOFF.md`](../templates/HANDOFF.md)):

```text
PLANNED ──► READY ──► IN_PROGRESS ──► COMPLETED ──► VALIDATED ──► ACCEPTED ──► INTEGRATED
                          │               │
                          ▼               └──► (Reviewer: CHANGES_REQUESTED / REJECTED)
                       BLOCKED
```

- **`COMPLETED` != `ACCEPTED`:** A worker agent may mark a task `COMPLETED` (claiming work finished). Only passing verification marks it `VALIDATED`; only independent review + human owner approval marks it `ACCEPTED`; only explicitly authorized commit/merge marks it `INTEGRATED`.

---

## 3. Tool Selection, Skill Invocation, and Resource Discipline

### Tool Selection Priority
1. **Targeted read-only searches & slice reads** (`rg`, line-ranged file reads) over reading whole large files or scanning `/home`.
2. **Project/standard CLI tools** (`pytest`, `git`, `gitleaks`, `osv-scanner`, `nix`) over writing ad-hoc replacement scripts.
3. **Sandboxed execution first:** Run commands in standard sandbox mode before requesting elevated/networked execution when genuinely blocked.

### Resource-Conscious Execution Rules
Due to workstation thermal and RAM constraints:
- **Default to 1 active builder.**
- **Cap parallel subagents at 2**, and *only* when paths/files are strictly disjoint and parallel exploration saves significant sequential time.
- Avoid background watchers, redundant test re-runs without edits, and broad directory crawls.

---

## 4. Checkpoints, Stop Conditions, and Failure Recovery

### Mandatory Stop Conditions (Fail-Closed)
Halt immediately and escalate to the user when:
- Required verification is blocked and cannot be safely worked around (report `INCONCLUSIVE` / `BLOCKED`, never fabricate a `PASS`).
- Working tree reveals unexpected dirty changes in files owned by the task.
- An authorization boundary, license constraint, or historical secret exposure is discovered.
- Retry budget (max 3 attempts on the same root failure) is exhausted without progress.

### Recovery Protocol
1. Preserve all existing changes and error logs—**never** `git reset --hard`, `git clean`, or discard user work to "make tests green."
2. Reproduce the failure deterministically before editing code.
3. Document root cause, what changed, and remaining risk in the handoff/report.

---

## 5. Agent Collaboration & Sequential Independent Review

### Collaboration Topology
```text
Human (Intent & Approvals)
   │
   ▼
Primary Lead / Builder (AGY or designated harness)
   │  Implements within contract; runs verification; writes Handoff
   ▼
Sequential Independent Reviewer (e.g., Codex CLI in --sandbox read-only)
   │  Evaluates diff, specs, & evidence; cannot edit files; recommends verdict
   ▼
Reconciliation & Re-verification (if CHANGES_REQUESTED)
   │
   ▼
Human Decision (ACCEPT / REJECT / COMMIT / PUBLISH)
```

### When to Delegate vs. Keep Single-Agent
- **Keep Single-Agent:** Cohesive multi-file implementation where shared reasoning prevents interface mismatches; simple docs/config updates.
- **Delegate Read-Only (`scout`):** Independent adversarial code review (using a separate model/harness to avoid self-confirmation bias), or sweeping read-only codebase indexing.
- **Avoid:** Concurrent multi-writer swarms editing the same repository directory without isolated Git worktrees.

### Handling Contradictory Agent Conclusions
When Lead and Reviewer disagree (e.g., Codex flags a contract gap that Lead considers deferred):
1. **Never silence or erase the dissenting finding.**
2. Evaluate against the precedence hierarchy: **Verified technical facts & authoritative contracts override opinion.**
3. Reconcile explicitly in the final report: either fix the valid issue and re-verify, or document the agreed qualification/deferral with exact contract citations so the human owner decides.

---

## 6. Context Handoff Format
When handing off between sessions or agents (Lead $\rightarrow$ Reviewer, or Session 1 $\rightarrow$ Session 2), use [`docs/templates/HANDOFF.md`](../templates/HANDOFF.md) capturing: exact repo path, branch, HEAD, files modified/created, exact commands & exit outputs run *after* the last edit, unresolved blockers, and explicit next safe action.
