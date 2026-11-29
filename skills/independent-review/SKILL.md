---
name: independent-review
description: Conduct sequential, read-only, fresh-context adversarial review against contracts and evidence while preserving conservative handling for security and policy risks. Use after builder completion or to reconcile agent disagreements. Do not modify repository files during review.
compatibility: Designed for a separate read-only session or secondary harness (e.g., codex exec -s read-only).
metadata:
  author: npcmaul
  version: "2.0.0"
---

# Sequential Independent Fresh-Context Review

Evaluate completed work in a clean read-only session (`codex exec -s read-only`) against authoritative contracts and verification evidence without editing files or suppressing security risks.

## Non-Negotiable Rules

- **Strictly Read-Only:** Never edit, create, or delete files during review.
- **Evidence Required:** Every finding must cite exact `file:line`, contract clause, and concrete triggering input or failure mode.
- **Counter-Evidence Before Drops:** Drop a candidate finding only with concrete counter-evidence.
- **Security-Conservative Safeguard:** Retain uncertain material security/policy findings as **`UNRESOLVED`** — absence of proof is not proof of safety.

## Review Procedure

1. **Verify Baseline & Scope:** Inspect `git status`, `git diff --stat`, and untracked files via CLI first; confirm changes stay within authorized `write_paths` and pass `anti_cheat_hook.py`.
2. **Audit Contract & Wiring Integrity:** Verify `PLAN_CONTRACT.md` compliance, confirm guards/hooks are actively wired (not passive scripts), and check that prose does not misrepresent unverified controls as shipped runtime enforcement.
3. **Verify Evidence:** Confirm reported tests/scans ran post-edit and flag unverified runtime gaps honestly.
4. **Classify & Recommend Verdict:** Group by severity (`Critical/Security`, `High`, `Medium`, `Low`, plus `UNRESOLVED`) and emit one verdict: `ACCEPT`, `ACCEPTED_WITH_KNOWN_GAPS`, `CHANGES_REQUESTED`, or `REJECT` (cap review loops at `3`).

## Reference

- Review handover template: `~/Projects/github/npcmaul/dotfiles/templates/agentic-swe/FRESH_REVIEW_HANDOFF.md`
- Architecture spec: `~/Projects/github/npcmaul/dotfiles/ARCHITECTURE.md`
