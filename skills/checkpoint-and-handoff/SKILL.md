---
name: checkpoint-and-handoff
description: Conduct Option B post-step checkpoints (C1-C5) and write compact STATE_OFFLOAD.md handoffs with verified-claim lineage when stopping or resetting context before 150k-200k tokens. Never waive failed mandatory verification at a checkpoint.
compatibility: Portable Markdown workflow skill compatible with any Agent Skills harness.
metadata:
  author: npcmaul
  version: "2.0.0"
---

# Option B Checkpoints and Context-Safe Handoffs

Keep multi-step work aligned with human intent (`C1–C5`), enforce strict verification non-waiver, and prevent context drift via deterministic disk offloading.

## Checkpoint Procedure (`C1–C5`)

1. **Run Mandatory Checks First:** Present fresh verification evidence before checkpoint questions.
2. **Conduct Option B Checkpoint (Max 5 Focused Questions):**
   - `C1`: Did output meet the `G3` completion test (`YES`, `NO`, or `PARTLY` + failing check)?
   - `C2`: What is still missing in one sentence?
   - `C3`: What is the next smallest task in one sentence?
   - `C4`: Is the decision trail clear enough to review?
   - `C5`: Stop or continue? (Continue -> next slice; stop -> write `STATE_OFFLOAD.md`.)
3. **Checkpoint Invariants:**
   - Human approval authorizes proceeding only; it never substitutes for technical verification.
   - A `C1` result of `NO` or `PARTLY` blocks advancement until fixed or explicitly re-scoped.

## Context Offloading & Reset (`STATE_OFFLOAD.md`)

Offload active state to compact local files and reset context before `150k–200k` tokens (or whenever switching roles):
1. Record repo root, branch, `HEAD`, task state (`IN_PROGRESS`/`BLOCKED`/`READY_FOR_REVIEW`), modified files, retry count (`n/3`), and post-edit check results.
2. Separate **Verified Claims** (exact `file:line` or command exit status) from **Open Blockers** so the next session reads distilled state instead of raw logs.
3. Index completed handoff artifacts in `~/.config/agent-workflow/ops/agent_ops_db.py index-trace` (never store secrets or raw chat logs).

## Reference

- State offload template: `~/Projects/github/npcmaul/dotfiles/templates/agentic-swe/STATE_OFFLOAD.md`
- Architecture spec: `~/Projects/github/npcmaul/dotfiles/ARCHITECTURE.md`
