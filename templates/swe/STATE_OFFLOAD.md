# Compact Context Offload State (`state.md`)

Reset agent context before `150k–200k` tokens and resume strictly from this file plus `git status`.

- **Branch / HEAD:** `<branch>` @ `<short-sha>`
- **Task Status:** `IN_PROGRESS` | `BLOCKED` | `READY_FOR_REVIEW`
- **Completed Slices:**
  - `<slice 1 — verified by <cmd> (exit 0)>`
- **Next Smallest Slice:**
  - `<one concrete action>`
- **Verified Facts (Source-Backed):**
  - `<file:line -> verified behavior>`
- **Open Blockers / Retry Count:**
  - `retry_count`: `0/3`
  - `blockers`: `none`
