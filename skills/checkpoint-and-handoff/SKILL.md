---
name: checkpoint-and-handoff
description: Conduct Option B post-step checkpoints (C1-C5) and write session handoffs with verified-claim lineage when stopping or resetting context. Use at milestone gates, before starting the next slice, or when context becomes noisy. Never waive failed mandatory verification at a checkpoint.
compatibility: Portable Markdown workflow skill compatible with any Agent Skills harness.
metadata:
  author: npcmaul
  version: "1.0.0"
---

# Option B Checkpoints and Context-Safe Handoffs

Keep multi-step work aligned with human intent (`C1–C5`), enforce strict verification non-waiver (`K4-01`), and preserve verified state across session resets.

## Checkpoint Procedure (`C1–C5`)

1. **Run Mandatory Checks First:** Present fresh verification evidence before asking checkpoint questions.
2. **Conduct Option B Checkpoint (Max 5 Focused Questions):**
   - `C1`: Did output meet the `G3` completion test (`YES`, `NO`, or `PARTLY` + any failing check)?
   - `C2`: What is still missing in one sentence?
   - `C3`: What is the next smallest task in one sentence? (Split if broad.)
   - `C4`: Did the user understand how output was produced and main decisions? (`NO` requires a smaller slice and clearer explanation next.)
   - `C5`: Stop or continue? (If continue -> run `G1–G5` on next slice; if stop -> write `HANDOFF.md`.)
3. **Enforce Checkpoint Invariants (`K4-01`):**
   - **Approval != Validity:** Human approval authorizes proceeding only; never claim it certifies technical correctness, scientific validity, or safety.
   - **No Silent Waiver:** A `C1` result of `NO` or `PARTLY` blocks advancement until fixed or explicitly re-scoped in writing without dropping mandatory safety or evidence checks.

## Session Handoff & Context Offloading (`plan.md` / `state.md` / `HANDOFF.md`)

Offload active state to compact local files and reset context before `150k–200k` tokens (or whenever stopping/switching roles):
1. Record exact repo root, worktree path, branch, `HEAD`, task state (`COMPLETED`/`BLOCKED`/`FAILED`), modified/produced artifacts, unresolved blockers, and post-edit verification results.
2. Separate **Verified Claims** (citing exact unchanged source path, hash, or command exit status) from **Unverified / Missing** items so the next session re-checks only what changed instead of re-reading raw logs or hallucinating memory.
3. Keep handoff files concise and deterministic; use optional `graphify save-result`/`reflect` only when an indexed graph is actively maintained (never persist raw chat logs, secrets, or unapproved proposals).

## References & Templates

- Checkpoint template: `~/Projects/github/npcmaul/dotfiles/docs/templates/CHECKPOINT.md`
- Handoff template: `~/Projects/github/npcmaul/dotfiles/docs/templates/HANDOFF.md`
- Policy: `~/Projects/github/npcmaul/dotfiles/docs/workflow/03-EXECUTION-AND-COLLABORATION.md`
