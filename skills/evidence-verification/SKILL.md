---
name: evidence-verification
description: Enforce verification-before-completion, deterministic exit-code-2 verification gates, anti-cheating discipline, and evidence-grounded reporting after every change. Use before claiming any task passes, is fixed, validated, or complete. Do not skip checks, fake PASS on blocked runs, or claim prose enforces runtime controls.
compatibility: Requires CLI shell access to run project tests, linters, or diff checks.
metadata:
  author: npcmaul
  version: "2.0.0"
---

# Evidence-Based Verification Discipline

Never claim success, fixed bugs, or passing checks without fresh, directly observed command output executed *after the final edit*.

## Gate Procedure

1. **Identify Mandatory Verification Commands**
   - Read `.verify-gate.json`, `PLAN_CONTRACT.md` (`G3`), or repository `AGENTS.md` (`git diff --check`, `validate_workflow.py`, `ruff`, `pytest`, `gitleaks`, `nix build --no-link`).

2. **Execute Fresh After Final Edit**
   - Run `~/.config/agent-workflow/guards/verify_gate.py` (wired into harness `Stop` hooks and callable directly; returns exit code `2` on failure).
   - Enforce anti-cheating (`anti_cheat_hook.py`) and `MAX_RETRIES=3` (`retry_breaker.py`): fix root causes instead of deleting assertions, adding `@unittest.skip`/`@pytest.mark.skip`, or weakening guards.
   - Read exact exit codes (`0` vs non-zero) and filtered failure tails.

3. **Classify Outcomes Honestly**
   - **`PASS`:** Ran after final edit, exit code `0`, zero relaxed assertions.
   - **`FAIL`:** Executed and failed; fix root cause or escalate at `MAX_RETRIES=3`.
   - **`INCONCLUSIVE` / `BLOCKED`:** Missing tool or sandbox/network gate. Never upgrade `INCONCLUSIVE` to `PASS`.

4. **Report Concise Evidence**
   - List exact commands, exit codes, affected files, remaining risks, and any manual steps required.

## Reference

- Verification hook & architecture: `~/Projects/github/npcmaul/dotfiles/ARCHITECTURE.md`
