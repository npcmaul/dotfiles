---
name: independent-review
description: Conduct sequential, read-only, precision-conscious adversarial review against contracts and evidence while preserving conservative handling for security and policy risks. Use after builder completion or to reconcile agent disagreements. Do not modify repository files during review.
compatibility: Designed for a separate read-only session or secondary harness (e.g., codex exec --sandbox read-only).
metadata:
  author: npcmaul
  version: "1.1.0"
---

# Sequential Independent Adversarial Review

Evaluate completed work independently against authoritative contracts and verification evidence without editing files, generating noisy nits, or suppressing genuine security/policy risks.

## Non-Negotiable Rules

- **Strictly Read-Only:** Never edit, create, or delete files during review (`--sandbox read-only`).
- **Evidence Required:** Every finding must cite exact `file:line`, spec/contract clause, and concrete triggering input or failure mode.
- **Counter-Evidence Before Drops:** Drop a candidate finding only with concrete counter-evidence, recording dropped claims briefly in the review report.
- **Security-Conservative Safeguard:** Never use precision filtering to suppress security or policy-critical false negatives. Retain uncertain material security/policy findings as **`UNRESOLVED`**—absence of proof is not proof of safety.

## Review Procedure

1. **Verify Baseline & Scope:** Inspect `git status`, `git diff`, and untracked files; confirm changes stay within authorized `write_paths`. Independently retrieve relevant architectural context (`graphify` MCP/CLI `query_graph`, `affected`, `LESSONS.md` when available, verifying `built_at_commit` freshness) and inspect source files/ADRs directly rather than relying on the builder's summary.
2. **Audit Contract & Epistemic Integrity:** Check `Intent`/`Contract`/`Executor Plan` separation, `G3`/`G4` compliance, and verify `Status: Proposed` docs or prose checklists are not misrepresented as shipped runtime enforcement (`K4-23`).
3. **Verify Evidence:** Confirm reported tests/scans actually ran post-edit and note unverified runtime or semantic gaps honestly.
4. **Classify & Recommend Verdict:** Group by severity (`RED/Critical-Security/High`, `Medium`, `Low`, plus `UNRESOLVED` security/policy items) and recommend one verdict: `ACCEPT`, `ACCEPTED_WITH_KNOWN_GAPS`, `CHANGES_REQUESTED`, or `REJECT`. Cap iterative review loops at 3 before escalating.

## Reference & Template

- Review template: `~/Projects/github/npcmaul/dotfiles/docs/templates/INDEPENDENT_REVIEW.md`
- Policy: `~/Projects/github/npcmaul/dotfiles/docs/workflow/03-EXECUTION-AND-COLLABORATION.md`
