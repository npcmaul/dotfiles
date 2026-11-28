# Project Sandbox with Git Worktree

- **Purpose:** Practical guide for isolating parallel branches using linked Git worktrees while clarifying OS security boundaries.
- **Scope:** All project repositories under `~/Projects/github/npcmaul/` (never store project worktrees inside `dotfiles`).
- **Status:** Accepted
- **Version:** `1.1.0`
- **Source / Provenance:** Baseline milestone documentation (`2026-11-10`), preserved with metadata header, explicit commit/push approval notes, and Graphify worktree isolation verification (`2026-11-28`).
- **Related Documents:** [`docs/workflow/06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md`](workflow/06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md), [`docs/workflow/04-AUTHORITY-AND-SECURITY.md`](workflow/04-AUTHORITY-AND-SECURITY.md).
- **Maintenance:** Update if worktree directory conventions or removal safeguards change.

## Purpose

A Git worktree provides a separate working directory and branch while
sharing the same underlying Git repository.

It is useful for testing a task without disturbing the main working tree.

A worktree is not a security sandbox. It does not isolate processes,
network access, or filesystem permissions.

## Intended directory structure

Example:

    ~/Projects/github/npcmaul/
    ├── dotfiles/
    ├── workflow-lab/
    └── workflow-lab-sandbox/

The project repository and its linked worktree are siblings.
Neither is stored inside the dotfiles repository.

## Create a project repository

    mkdir -p ~/Projects/github/npcmaul/workflow-lab
    cd ~/Projects/github/npcmaul/workflow-lab
    git init -b main

Add project files, then create the initial commit before creating
a linked worktree.

## Create a linked worktree

From the main project repository:

    git worktree add -b experiment/sandbox \
      ../workflow-lab-sandbox

This creates:
- A new branch named experiment/sandbox.
- A linked working directory at ../workflow-lab-sandbox.
- A starting point based on the current HEAD.

## Inspect worktrees

    git worktree list
    git branch --list

## Work in the sandbox

    cd ../workflow-lab-sandbox

Make changes, inspect them, and verify them. When explicitly authorized by the project owner, commit them on the `experiment/sandbox` branch (never commit or push autonomously without explicit approval; see [`04-AUTHORITY-AND-SECURITY.md`](workflow/04-AUTHORITY-AND-SECURITY.md)).

## Push the branch

After configuring a GitHub remote and obtaining explicit push approval:

    git push -u origin experiment/sandbox

## Return to the main project

    cd ../workflow-lab

The main working directory remains on its own branch.

## Remove a worktree

Before removal:
- Commit or preserve any work that matters.
- Ensure no process is using the worktree.
- Check its Git status.

Then run:

    git worktree remove ../workflow-lab-sandbox

Remove a branch only when it is no longer needed and its work has
been preserved or merged.

## Important distinction

A linked worktree separates working directories and branches.
It does not provide security isolation. Use OS-level sandboxing or
a container when process and filesystem restrictions are required.

Uncommitted changes in one worktree are **not** automatically visible in another worktree; use a shared checkout for sequential single-writer execution and separate sibling worktrees for parallel writers.

## Worktree-scoped Graphify knowledge (`graphify-out/`)

- Each worktree maintains its own derived `<worktree>/graphify-out/` directory and `built_at_commit` stamp; never assume a graph from `main` reflects a feature worktree or vice versa.
- Exclude `graphify-out/` via local `.git/info/exclude` (shared across linked worktrees in `.git`) or `.gitignore` so derived artifacts never appear as untracked source files.
- Refresh only the active worktree after code edits (`graphify update .`), and pass that exact worktree path as `project_path` when querying via `graphify-mcp`.
