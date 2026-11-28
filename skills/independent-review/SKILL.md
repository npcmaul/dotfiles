---
name: independent-review
description: Conduct a sequential, read-only adversarial review of completed work against authoritative specifications, task contracts, and verification evidence. Use after a builder finishes implementation or documentation changes, or when reconciling disagreements between agents. Do not modify target repository files during review.
compatibility: Designed for a separate read-only session or secondary harness (e.g., codex exec --sandbox read-only).
metadata:
  author: npcmaul
  version: "1.0.0"
---

# Sequential Independent Adversarial Review

Evaluate completed work independently against authoritative specs, scope boundaries, and verification evidence without modifying files or rubber-stamping builder claims.

## Non-Negotiable Rules

- **Strictly Read-Only:** Never edit, create, or delete project files during review (`--sandbox read-only` when invoking external reviewer).
- **No Rubber-Stamping:** Passing tests alone are insufficient; check scope fidelity, missing failure paths, security boundaries, and doc/schema drift.

## Review Procedure

1. **Verify Baseline & Scope Compliance**
   - Check `git status`, `git diff`, and untracked files.
   - Confirm all modifications fall strictly within authorized `write_paths` and do not touch forbidden repos or unrelated user work.

2. **Check Contract & Specification Alignment**
   - Compare actual code/docs line-by-line against acceptance criteria, schemas, and `DECISION_LOG.md`.
   - Flag unapproved scope expansion, skipped edge cases, or `Status: Proposed` treated as active policy.

3. **Audit Verification Evidence**
   - Verify whether reported test/scanner runs were genuinely executed after the last edit or contain unverified/mocked gaps.

4. **Classify Findings by Severity**
   - **Critical / High:** Data loss, security exposure, broken invariants, unauthorized mutations.
   - **Medium:** Contract gaps, missing error handling, edge-case false positives/negatives.
   - **Low:** Minor spec ambiguity, maintainability, non-blocking test coverage gaps.

5. **Issue Verdict & Reconcile Disagreements**
   - Recommend exactly one verdict: `ACCEPT`, `ACCEPTED_WITH_KNOWN_GAPS`, `CHANGES_REQUESTED`, or `REJECT`.
   - If builder and reviewer disagree, cite exact file paths, lines, and spec clauses so the human owner can decide.

## Reference & Template

- Review template: `~/Projects/github/npcmaul/dotfiles/docs/templates/INDEPENDENT_REVIEW.md`
- Collaboration policy: `~/Projects/github/npcmaul/dotfiles/docs/workflow/03-EXECUTION-AND-COLLABORATION.md`
