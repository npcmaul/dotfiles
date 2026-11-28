# 06 — Knowledge, Git Isolation, and Continuous Improvement

- **Purpose:** Govern durable project memory, Git repository/worktree isolation, and disciplined workflow evolution without speculative complexity.
- **Scope:** Knowledge Domains H (Knowledge & Memory), I (Git & Project Isolation), and J (Continuous Improvement), plus Architecture Layers 6 and 9.
- **Status:** Accepted
- **Version:** `1.0.0`
- **Source / Provenance:** [`docs/WORKTREE.md`](../WORKTREE.md), [`home/AGENTS.md`](../../home/AGENTS.md), and `agent-workspace` artifact provenance principles.
- **Related Documents:** [`00-INDEX.md`](00-INDEX.md), [`04-AUTHORITY-AND-SECURITY.md`](04-AUTHORITY-AND-SECURITY.md), [`docs/decisions/DECISION_LOG.md`](../decisions/DECISION_LOG.md).
- **Maintenance:** Review after major workflow retrospectives or repository reorganizations.

---

## PART I — Knowledge and Memory (Domain H)

### 1. Durable Context vs. Ephemeral Chat
Chat transcripts are ephemeral and truncate over long tasks. Anything future sessions need to recover **must live in versioned Markdown files inside the repository**:
- **Architectural choices:** `docs/decisions/DECISION_LOG.md` (ADRs with context, alternatives, consequences, provenance).
- **Task progress & verification evidence:** Project `docs/TASK_LEDGER.md`.
- **Cross-session handoffs:** Structured handoffs using [`docs/templates/HANDOFF.md`](../templates/HANDOFF.md).

### 2. Retrieval & Avoiding Stale or Contradictory Docs
- **Single Source of Truth:** Never copy the same policy across three files; reference the canonical document with relative links.
- **Explicit Lifecycle Metadata:** Every durable doc must carry `Status` (`Proposed`, `Accepted`, `Validated`, `Deprecated`, `Historical`).
- **Superseding Decisions:** Never delete historical decisions silently. Keep the old record marked `SUPERSEDED by D-0XX` and align summary tables with detail sections.

---

## PART II — Git and Project Isolation (Domain I)

### 1. Repository Boundaries
| Repository | Role | Boundary Rule |
|---|---|---|
| `~/Projects/github/npcmaul/dotfiles` | Nix Home Manager config + personal agent workflow system | Never store product code, project databases, or secrets here |
| Product repositories (e.g., application projects) | Domain software implementation, tests, project docs | Do not edit unrelated sibling repos or `main` worktree during feature tasks |
| Reference archives (e.g., `agent-workspace`) | Read-only historical reference | Do not modify or publish when designated read-only |

### 2. Linked Git Worktree Isolation
(See [`docs/WORKTREE.md`](../WORKTREE.md) for commands).
- **Why:** Allows parallel or experimental feature work without touching `main` or polluting a dirty working tree.
- **Security limitation:** A worktree is **Git isolation only, not OS security isolation**.
- **Ownership rule:** Only one active writer per worktree branch. Never remove a worktree with uncommitted changes without explicit approval.

### 3. Baseline Verification, Commits, Pushes, and Recovery
1. **Before editing:** Check `pwd`, `git branch --show-current`, `git rev-parse HEAD`, and `git status`. Preserve all pre-existing user modifications (`never git reset --hard` or `git clean`).
2. **Before committing (only when explicitly authorized):**
   - Run `git diff --check` and full relevant verification suite.
   - Stage only explicitly intended files (`git add <paths>`, avoid blind `git add -A` when untracked local files exist).
   - Write scoped, honest commit messages; do not add generated co-author attributions unless requested.
3. **Push & Merge:** Require explicit authorization. Never force-push or rewrite shared history without separate risk audit and approval.
4. **Rollback:** Prefer `git revert <sha>` on pushed history over destructive resets.

---

## PART III — Continuous Improvement (Domain J)

### 1. Learning From Execution, Not Speculative Complexity (Correction Up The Stack)
Do **not** add new layers, schemas, daemons, or skills unless real execution reveals a recurring failure mode:
- **Upward Fix Rule:** When correcting a recurring agent mistake, place the fix at the strongest practical layer of the Trust Stack ([`01-FOUNDATIONS.md`](01-FOUNDATIONS.md#15-the-5-layer-trust-stack--correction-up-the-stack)): code boundary or deterministic validator (`scripts/validate_workflow.py` / unit tests) first, skill procedure second, concise `AGENTS.md` rule last.
- **Trigger to add a Skill or Rule:** An error or ambiguity occurred repeatedly across $\ge 2$ sessions, OR a high-risk boundary requires deterministic checklists.
- **Trigger to simplify/remove:** A document or skill duplicates another, never triggers, or causes agents to stall unnecessarily.

### 2. Measuring Workflow & Skill Effectiveness
Evaluate periodically against concrete indicators:
- **Context efficiency:** Is startup context (`home/AGENTS.md` + skill metadata) staying lean?
- **Verification fidelity:** Did every completed task cite observable post-edit command outputs?
- **Review catch rate:** Did sequential independent review catch genuine defects before human handoff?
- **Zero-incident safety:** Zero leaked secrets, zero overwritten user changes, zero unauthorized pushes.

### 3. Versioning & Change Proposals
- Major workflow architecture shifts require a new ADR in [`DECISION_LOG.md`](../decisions/DECISION_LOG.md) and a traceability check against existing skills and Home Manager symlinks before approval.
