# 03 — Execution Contracts, Checkpoints, and Collaboration

- **Purpose:** Define bounded execution (`scout` vs `ship`), executor-owned planning, Option B checkpoints (`C1–C5`), handoffs, and precision-conscious sequential independent review.
- **Scope:** Knowledge Domains C (Execution) and D (Agent Collaboration), plus Architecture Layers 4, 5, and 7.
- **Status:** Accepted
- **Version:** `1.1.0`
- **Source / Provenance:** Extracted governance patterns from `agent-workspace` (D-003), Option B Checkpoint protocol (`2026-11-28`), and precision-first review principles.
- **Related Documents:** [`02-INTENT-AND-PLANNING.md`](02-INTENT-AND-PLANNING.md), [`04-AUTHORITY-AND-SECURITY.md`](04-AUTHORITY-AND-SECURITY.md), [`docs/templates/EXECUTOR_PLAN.md`](../templates/EXECUTOR_PLAN.md), [`docs/templates/CHECKPOINT.md`](../templates/CHECKPOINT.md), [`docs/templates/HANDOFF.md`](../templates/HANDOFF.md).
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

## 5. Flexible Collaboration & Precision-Conscious Independent Review

```text
Human (Intent & Decision Owner)
   │  Optionally uses planning/critique support (e.g., Muse, ChatGPT)
   ▼
Primary Executor (e.g., AGY / Codex / OpenCode)
   │  Inspects repo -> Executor Plan -> Implements -> Runs deterministic checks
   ▼
Sequential Independent Reviewer (e.g., Codex CLI in --sandbox read-only)
   │  Precision-conscious, evidence-backed audit; security-conservative
   ▼
Reconciliation & Re-verification (max 3 review loops; escalate if unresolved)
   │
   ▼
Human Checkpoint & Acceptance
```

### Independent Review Discipline
- **Evidence-Backed Precision:** Every finding requires concrete `file:line`, specification citation, and triggering input/condition. Drop candidate findings only with recorded counter-evidence.
- **Security-Conservative Safeguard:** Do **not** let precision-first filtering suppress security or policy-critical false negatives. If material security, privacy, or boundary risk lacks sufficient evidence to disprove, retain it explicitly as **`UNRESOLVED`**—never treat absence of proof as proof of safety.
- **Contradiction Resolution:** Never erase dissenting reviewer findings. Reconcile against authoritative precedence (Safety > Active Human Decision > Repo Rules > Global Rules) or escalate to the human owner.
