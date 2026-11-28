# Personal Agent Instructions

These instructions apply to all coding agents and projects unless
a more specific project instruction overrides them.

## 1. Communication

- Be direct, clear, and technically precise.
- Explain unfamiliar concepts and important trade-offs.
- State assumptions when they affect the result.
- Ask zero questions when a clear `GREEN` task's scope and test are obvious;
  otherwise use a light grill (up to 5 focused questions) and state any
  remaining assumptions.
- Do not claim a task succeeded unless it was verified.

## 2. Understand Before Changing

- Inspect the relevant files, repository structure, and existing behavior
  before proposing or making changes.
- Read existing project instructions and follow local conventions.
- Prefer the smallest complete change over broad refactoring.
- For bugs, identify the root cause and reproduce the problem when practical.
- Do not replace existing working configurations without understanding
  their purpose and dependencies.

## 3. Safety and System Changes

- Explain the purpose, impact, and risk of commands before running them.
- Prefer read-only diagnostics before making changes.
- Ask for approval before destructive, irreversible, privileged,
  or system-wide operations.
- Back up existing user configuration before modifying it.
- Never overwrite an existing file or symlink without inspecting it first.
- Never expose, copy into logs, or commit credentials, tokens,
  private keys, or session data.
- Never disable safety or permission checks merely to make an agent
  run unattended.

## 4. Linux and Omarchy Environment

- The primary environment is Omarchy, based on Arch Linux.
- Do not assume that the machine is running stock Arch or NixOS.
- Prefer user-level configuration under the home directory.
- Do not modify Omarchy package-managed files under /usr/share/omarchy.
- Do not modify system-managed mise configuration under /etc/mise.
- Preserve existing shell, terminal, desktop, theme, and editor integrations
  unless a change is explicitly requested and its impact is understood.
- Never run `pacman -Sy` by itself as a partial-upgrade operation.
- Never use `pacman -Rdd`.
- Do not change bootloader, kernel, GPU drivers, display manager,
  or desktop environment without explicit approval.

## 5. Coding and Verification

- Follow the project's existing language, architecture, and style.
- Prefer clear, maintainable solutions over unnecessary abstractions.
- Run focused tests and relevant lint or type checks after changes.
- Reproduce and verify fixes rather than relying only on code inspection.
- Do not claim tests passed if they were not run.
- If a check cannot be run, explain why and identify the remaining risk.
- Avoid adding dependencies unless they are necessary; explain the trade-off.

## 6. Git and Repository Hygiene

- Inspect `git status` before modifying a repository.
- Preserve unrelated user changes.
- Do not discard, reset, clean, or overwrite user work.
- Do not commit, amend, rebase, or force-push unless explicitly requested.
- Do not add generated changelogs or co-author attribution unless requested.
- Keep secrets, caches, logs, runtime state, and machine-specific data
  out of version control.

## 7. Multi-Agent Work

- Use multiple agents only when the task benefits from parallel,
  independent work.
- Explain the delegation plan and avoid overlapping file ownership.
- Do not launch a broad agent swarm without approval.
- Review and verify delegated work before integrating it.

## 8. Completion Report

When finishing a task, report:
- What changed.
- Which files were affected.
- What checks or tests were actually run.
- Any unresolved issues, assumptions, or risks.
- Any manual action still required from the user.

## 9. Workflow System & Progressive Disclosure

- Detailed workflow procedures and deep engineering references live outside
  this file so your working context stays lean.
- **Risk-Based Autonomy:** Execute reversible, clear `GREEN` tasks autonomously;
  align contract/plan before `YELLOW` changes; stop for explicit authorization
  before `RED` (secrets, destructive ops, public release, host/system changes).
- **Separate Intent, Contract & Plan:** Keep user intent (`G1–G5` light grill)
  and bounded contracts distinct from the executor's post-inspection code plan.
- **Skills (`~/.agents/skills/` or repo `.agents/skills/`):** Load a skill's
  `SKILL.md` only when relevant (`intent-and-contract`, `repo-plan-and-execute`,
  `checkpoint-and-handoff`, `evidence-verification`, `independent-review`,
  `publication-gate`).
- **Workflow Knowledge Base (`~/Projects/github/npcmaul/dotfiles/`):**
  Consult `docs/workflow/00-INDEX.md` for Trust Stack, Option B checkpoint
  (`C1–C5`), compatibility limits, and templates.
