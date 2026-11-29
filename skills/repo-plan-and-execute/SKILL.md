---
name: repo-plan-and-execute
description: Inspect the actual repository against an approved Execution Contract, author a minimal execution plan (discovered files, test strategy, rollback risks), and execute bounded ship changes. Use after contract freeze on multi-file or YELLOW/RED tasks. Do not invent file paths before inspecting the codebase.
compatibility: Portable Markdown workflow skill compatible with any Agent Skills harness.
metadata:
  author: npcmaul
  version: "2.0.0"
---

# Repository Inspection, Planning, and Bounded Execution

Bridge a frozen `PLAN_CONTRACT.md` to live codebase changes by inspecting real files via CLI first and mutating only authorized `write_paths`.

## Workflow

1. **Inspect Live Repository Baseline**
   - Check branch, `HEAD`, and `git status` (preserve unrelated user work).
   - Use filtered CLI discovery (`rg`, `fd`, `git diff --stat`) and bounded slice reads as primary navigation.
   - If live codebase reality contradicts the contract, stop and escalate rather than silently expanding scope.

2. **Author Concrete Execution Plan**
   - List exact files (`Modify` / `Create` / `Delete`), deterministic verification commands (`verify_gate.py` / `.verify-gate.json`), and rollback steps.
   - Keep `GREEN` task plans inline; obtain plan-gate approval on `YELLOW`/`RED` changes before editing.

3. **Execute Within Bounds**
   - Mutate only authorized `write_paths`; respect hard-deny OS paths (`/usr/share/omarchy`, `/etc/mise`, `/etc/systemd`, `/boot`) and secret stores.
   - Run untrusted or resource-heavy commands inside `~/.config/agent-workflow/sandbox/run-bwrap.sh` (`MemoryMax=4G`, `--unshare-net`).
   - Use sibling Git worktrees (never nested inside dotfiles) for parallel writers.
   - Stop immediately if a gate hits `MAX_RETRIES=3` (`retry_breaker.py` exit code `3`) or required verification tools are missing.

## Reference

- Contract & state templates: `~/Projects/github/npcmaul/dotfiles/templates/agentic-swe/`
- Architecture spec: `~/Projects/github/npcmaul/dotfiles/ARCHITECTURE.md`
