# Project Sandbox with Git Worktree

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

Make changes, inspect them, and commit them on the experiment/sandbox branch.

## Push the branch

After configuring a GitHub remote:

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
