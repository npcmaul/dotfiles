# Binary Plan Contract (`plan.md`) — Agentic Software Development

## 1. Intent & Scope (`G1–G5`)

- **G1 (Single Deliverable):** `<one concrete behavioral or code outcome>`
- **G2 (Out of Scope):** `<explicitly excluded modules, refactors, or infra>`
- **G3 (Binary Completion Test):** `<exact command(s) that must exit 0 after final edit>`
- **G4 (Required Evidence):** `<exact files, logs, or specs cited; N/A if purely local code>`
- **G5 (Do Not Invent):** Never fabricate test runs, file paths, API fields, or approvals.

## 2. Execution Boundaries

- **Risk Tier:** `GREEN` | `YELLOW` | `RED`
- **Active Branch / Worktree:** `<branch-name>` (sibling worktree for parallel writers)
- **Authorized `write_paths`:**
  - `<path/to/module>`
  - `<tests/test_module.py>`
- **Forbidden Paths:** `.env`, `~/.ssh/`, system directories, unrelated tests/guards.
- **Circuit Breaker:** `MAX_RETRIES = 3` per failing gate (`retry_breaker.py`).
- **Sandbox Command:** `~/.config/agent-workflow/sandbox/run-bwrap.sh --workspace "$PWD" -- <cmd>`

## 3. Binary Verification Checklist

- [ ] `git diff --check` exits `0`
- [ ] `~/.config/agent-workflow/guards/verify_gate.py --cmd "<test_cmd>"` exits `0`
- [ ] `~/.config/agent-workflow/guards/anti_cheat_hook.py --staged` exits `0`
- [ ] Fresh-context independent review verdict is `ACCEPT` or `ACCEPTED_WITH_KNOWN_GAPS`
