# Fresh-Context Independent Review & Evidence Handover

Run in a clean read-only session (`codex exec -s read-only` or fresh critic session). Never modify repo files during review.

## 1. Diff & Scope Audit

- **Reviewed Branch / Commit:** `<branch>` @ `<sha>`
- **Scope Compliance:** All modified files inside `PLAN_CONTRACT.md` `write_paths`? `YES` | `NO`
- **Anti-Cheating Check:** Zero test deletions, `@unittest.skip` injections, or guard weakenings? `YES` | `NO`

## 2. Post-Edit Verification Evidence

| Check Command | Exit Code | Status (`PASS`/`FAIL`/`INCONCLUSIVE`) | Notes |
|---|---:|---|---|
| `git diff --check` | `0` | `PASS` | |
| `<test suite>` | `0` | `PASS` | |

## 3. Findings (Cite `file:line` + Triggering Input)

- **Critical / Security / Unresolved:** `<none or concrete evidence>`
- **Functional / Contract Mismatch:** `<none or concrete evidence>`

## 4. Verdict

- **Recommendation:** `ACCEPT` | `ACCEPTED_WITH_KNOWN_GAPS` | `CHANGES_REQUESTED` | `REJECT`
- **Manual Actions Required:** `<none or explicit user step>`
