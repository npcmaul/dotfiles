---
name: evidence-verification
description: Enforce verification-before-completion, 5-layer Trust Stack upward corrections, and evidence-grounded reporting after every change. Use before claiming any task passes, is fixed, validated, or complete. Do not skip checks, fake PASS on blocked runs, or claim prose enforces runtime controls.
compatibility: Requires CLI shell access to run project tests, linters, or diff checks.
metadata:
  author: npcmaul
  version: "1.1.0"
---

# Evidence-Based Verification and Trust Stack Discipline

Never claim success, fixed bugs, or passing checks without fresh, directly observed command output executed *after the final edit*.

## Gate Procedure

1. **Identify Mandatory Verification Commands**
   - List every check required by the Execution Contract, `G3` done test, or repo `AGENTS.md` (e.g., `pytest`, `python3 scripts/validate_workflow.py`, `git diff --check`, `gitleaks`, `nix build --no-link`).

2. **Execute Fresh After Final Edit**
   - Re-run affected checks *after* the last modification (via deterministic drivers such as `~/.config/agent-workflow/guards/verify_gate.py`, returning exit code `2` on failure). Earlier green runs before an edit are stale.
   - Enforce anti-cheating discipline (`anti_cheat_hook.py`) and `MAX_RETRIES=3` (`retry_breaker.py`): fix root causes rather than skipping tests or weakening guards.
   - Read complete exit codes (`0` vs non-zero) and filtered failure diagnostics.

3. **Classify Outcomes Honestly (`K4-23` Honesty Rule)**
   - **`PASS`:** Ran after final edit, exit code `0`, zero relaxed assertions. State exact scope (e.g., structural/prompt check vs. live runtime execution).
   - **`FAIL`:** Executed and failed; fix root cause or report blocker.
   - **`INCONCLUSIVE` / `BLOCKED`:** Tool missing or sandbox/network gated. **Never** upgrade an `INCONCLUSIVE` check to `PASS`.
   - **Graphify vs. Primary Evidence:** Graphify outputs (`query_graph`, `INFERRED`/`AMBIGUOUS` edges, `LESSONS.md`, `.graphify_learning.json`) are derived orientation context only—never cite them as primary proof without inspecting the underlying source files, ADRs, or test outputs.

4. **Check Git Hygiene & Push Corrections Up the Trust Stack**
   - Verify `git status` and `git diff --check`.
   - For recurring defects, recommend moving the safeguard **up the Trust Stack** (architecture/code -> deterministic validator/test -> contract -> skill/prose).

5. **Deliver Evidence-Bounded Report**
   - Distinguish **implemented & verified**, **implemented but unverified**, **documented proposal**, **deferred**, and **blocked**.
   - Separate `COMPLETED` (worker finished) from `VALIDATED` (checks pass) and `ACCEPTED` (human approved).

## Reference

- Trust Stack & Verification Policy: `~/Projects/github/npcmaul/dotfiles/docs/workflow/05-ENGINEERING-AND-SKILLS.md`
- Handoff template: `~/Projects/github/npcmaul/dotfiles/docs/templates/HANDOFF.md`
