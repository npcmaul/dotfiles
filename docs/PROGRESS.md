# Development Progress

This document tracks the development of this Omarchy + Nix + Home Manager
environment and the workflow built around it.

## Environment

- Workstation: x86_64 Linux laptop
- OS environment: Omarchy (Arch Linux based)
- Architecture: x86_64
- Shell: Bash
- Terminal: Foot
- Editor: Neovim with LazyVim
- Terminal multiplexer: tmux
- Configuration management: Nix Flakes + standalone Home Manager

## Completed milestones

### 1. Reproducibility foundation

- [x] Nix and standalone Home Manager configured.
- [x] Home Manager Flake created.
- [x] Configuration repository initialized.
- [x] Initial configuration committed and pushed to GitHub.
- [x] Shared agent instructions maintained in `home/AGENTS.md`.

### 2. Shared agent context

- [x] Shared AGENTS.md source created.
- [x] Claude Code instruction path prepared.
- [x] Codex instruction path integrated.
- [x] OpenCode instruction path integrated.
- [x] Pi instruction path integrated.
- [x] Antigravity CLI instruction path linked through `~/.gemini/AGENTS.md`.

### 3. Agent experience

- [x] Codex native login smoke-tested.
- [x] OpenCode reads shared agent instructions.
- [x] Pi configured with custom inference provider.
- [x] Antigravity CLI installed and smoke-tested.
- [x] Claude Code deferred.
- [x] Pi durable-subagents extension removed from the intended setup.

Notes:
- External inference provider quota limits were observed during testing.
- Antigravity CLI is the currently tested alternative.
- Do not assume that all catalogued models or providers are available.

### 4. Developer experience

- [x] Git repository and GitHub remote configured.
- [x] tmux installed and Omarchy configuration inspected.
- [x] tmux session persistence and detach tested.
- [x] Ctrl+B followed by d confirmed as a working detach shortcut.
- [x] Neovim and LazyVim keybindings tested.
- [x] Omarchy tdl development layout tested with OpenCode.

Notes:
- Ctrl+Space detach was inconsistent during testing.
- The tested working fallback is Ctrl+B followed by d.
- The tdl layout combines editor, agent, and terminal panes.
- A tmux layout is workflow integration, not a security sandbox.

## In progress

### 5. Project isolation and workflow

- [ ] Create a separate practice project repository.
- [ ] Create a linked Git worktree for an isolated task.
- [ ] Test the worktree with tmux, Neovim, and OpenCode.
- [ ] Commit and push project branches.
- [ ] Document review and rollback workflow.

## Working principles

- Keep project repositories separate from dotfiles.
- Keep secrets and API keys out of Git.
- Prefer small, verifiable changes.
- Review diffs before committing.
- Do not treat Git worktrees as security sandboxes.
- Test one agent and one task before attempting parallel agents.
