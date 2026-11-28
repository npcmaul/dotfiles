---
name: evidence-verification
description: Enforce verification-before-completion and evidence-grounded reporting after every code, config, or documentation change. Use before claiming any task passes, is fixed, validated, or complete. Do not skip checks or upgrade blocked/inconclusive runs to PASS.
compatibility: Requires CLI shell access to run project tests, linters, or diff checks.
metadata:
  author: npcmaul
  version: "1.0.0"
---

# Evidence-Based Verification Before Completion

Never claim success, fixed bugs, or passing checks without fresh, directly observed command output executed *after the final edit*.

## Gate Procedure

1. **Identify Verification Commands**
   - List every command required by the Execution Contract or repository `AGENTS.md` (e.g., `pytest`, `git diff --check`, `gitleaks`, `nix flake check`, link/schema validators).

2. **Execute Fresh After Final Edit**
   - Re-run affected checks *after* the last modification. Prior green runs before an edit are invalid as final proof.
   - Read complete output and verify the exit code (`0` vs non-zero).

3. **Classify Each Result Honestly**
   - **`PASS`:** Ran after final edit, exit code `0`, zero skipped/relaxed core assertions.
   - **`FAIL`:** Executed and failed; fix root cause or report blocker honestly.
   - **`INCONCLUSIVE` / `BLOCKED`:** Tool unavailable or gated by offline sandbox/network (e.g., `osv-scanner` DNS failure). **Never** report an `INCONCLUSIVE` check as `PASS`.

4. **Check Git & Working-Tree Hygiene**
   - Run `git status` and `git diff --check` to ensure zero trailing whitespace errors, conflict markers, leaked credentials, or stray untracked build artifacts.

5. **Deliver Evidence-Bounded Report**
   - Report only file paths, symbols, behaviors, and numbers directly observed in tool output.
   - State exact scope of any mocked/offline tests rather than claiming live production verification.
   - Separate `COMPLETED` (worker finished) from `VALIDATED` (all checks pass) and `ACCEPTED` (owner approved).

## Reference

- Full engineering verification standard: `~/Projects/github/npcmaul/dotfiles/docs/workflow/05-ENGINEERING-AND-SKILLS.md`
- Handoff template: `~/Projects/github/npcmaul/dotfiles/docs/templates/HANDOFF.md`
