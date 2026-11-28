---
name: repo-plan-and-execute
description: Inspect the actual repository against an approved Execution Contract, author an executor-owned Executor Execution Plan (discovered files, test strategy, rollback risks), and execute bounded ship changes. Use after contract freeze on multi-file or YELLOW/RED tasks. Do not invent file paths before inspecting the codebase.
compatibility: Portable Markdown workflow skill compatible with any Agent Skills harness.
metadata:
  author: npcmaul
  version: "1.0.0"
---

# Repository Inspection, Executor Execution Planning, and Bounded Execution

Bridge the gap between a bounded `Execution Contract` and real codebase changes by inspecting the live repository first and executing only within approved paths.

## Workflow

1. **Inspect Live Repository Baseline**
   - Verify working directory, branch, `HEAD`, and `git status` (never modify or discard pre-existing unrelated user work).
   - Use `graphify` (`query_graph` / `affected` MCP or `graphify query`) alongside targeted searches (`rg`) and slice reads to locate modules and dependencies. Check `built_at_commit` against `HEAD` and note AST-only scope (Markdown/Nix files are skipped unless an explicit semantic pass ran).
   - If live codebase reality contradicts the `Execution Contract`, **stop and escalate** rather than silently expanding scope.

2. **Author Executor Execution Plan (`EXECUTOR_PLAN.md`)**
   - Separate implementation mechanics from user intent: list discovered files (`Modify`/`Create`/`Retain`), minimal design fit, worktree/branch scope, deterministic tests/checks to run, and rollback strategy.
   - On `YELLOW`/`RED` tasks requiring a plan gate, obtain approval before modifying files. On simple `GREEN` tasks, keep the plan concise inline.

3. **Execute Within Bounds**
   - Modify **only** authorized `write_paths`; respect forbidden paths (`/usr/share/omarchy`, `/etc/mise`, sibling repos, credentials). Use a shared checkout for sequential work and a dedicated sibling Git worktree per parallel writer (uncommitted changes in one worktree are invisible to others).
   - Refresh only the active worktree's graph (`graphify update .`) after meaningful code changes; avoid concurrent graph writers in the same worktree.
   - Keep `scout` tasks strictly read-only; never convert `scout` into `ship` without explicit human approval.
   - For destructive or `RED` operations, ensure the backup/recovery strategy is verified before executing.
   - Stop immediately on unexpected dirty state, missing tools blocking required checks, or retry budget exhaustion (max 3 attempts).

## References & Templates

- Executor Execution Plan template: `~/Projects/github/npcmaul/dotfiles/docs/templates/EXECUTOR_PLAN.md`
- Policy: `~/Projects/github/npcmaul/dotfiles/docs/workflow/03-EXECUTION-AND-COLLABORATION.md`
