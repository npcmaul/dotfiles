# Personal Agent Instructions

Global defaults (`User Profile` layer) across all coding harnesses unless overridden by stricter security rules, active human decisions, or project constraints.

## 1. Configuration Precedence & Four Layers

1. **Security & Authority (Highest):** Harness `deny` rules, sandbox/OS boundaries, active human decisions, and `docs/workflow/04-AUTHORITY-AND-SECURITY.md` inside the dotfiles workflow repo.
2. **Workspace / Runtime:** Assigned Git worktree ownership, filesystem/network sandbox, `Firstmate` task contracts, and lifecycle hooks (`PreToolUse`, `Stop`, `execpolicy`).
3. **Project:** Repository `AGENTS.md`, `DECISION_LOG.md`, local specs, architecture, linters, types, and verification suites.
4. **User Profile (Lowest — this file):** Portable defaults (`home/AGENTS.md` + `~/.agents/skills/`). Security restrictions always outrank convenience presets; technical permission does not equal task authorization.

## 2. Verification-First & Engineering Discipline

- Enforce behavior deterministically via architecture, interfaces, types, schemas, linters, static checks, hooks, and tests before relying on prose rules.
- Inspect real files, `git status`, and runtime state before editing; keep changes minimal and grounded in verified code.
- Never claim checks, builds, or validations passed unless executed after the final edit with zero relaxed assertions. Distinguish `PASS`, `FAIL`, and `INCONCLUSIVE`/`BLOCKED` honestly; never waive failed mandatory checks.
- Escalate major architectural shifts, irreversible ops, security/permission boundary changes, external publication, and disproportionate downstream impact.
- If `GREEN` task intent, scope, and completion test are clear, execute autonomously without unnecessary questions; otherwise use Option B Grill-Light (`G1–G5`, max 5 focused questions) and state remaining assumptions.

## 3. Authority, Secrets & Safety Boundaries

- **Autonomy:** Routine search/reads, scoped edits inside authorized workspaces, offline builds/tests/linters, bounded local inspection, and authorized delegation proceed without repeated prompts.
- **Restrictions:** Never disclose or commit credentials, tokens, `.env` secrets, private keys, or session DBs; never discard uncommitted work (`git reset --hard`, `git clean -f`), force-push/rewrite history, publish/deploy without authorization, or weaken sandboxes. Back up user configs before editing outside VCS.

## 4. Omarchy / Linux Workstation Rules (Non-Inferable)

- Host is **Omarchy** (Arch-based), NOT stock Arch or NixOS; prefer declarative user-level config under `~`.
- Never modify `/usr/share/omarchy`, `/etc/mise`, bootloader, kernel, GPU drivers, display manager, or desktop environment without explicit approval.
- Never run bare `pacman -Sy` (`--sync --refresh` without `-u`/`--sysupgrade`) or `pacman -Rdd` (`--remove --nodeps --nodeps`).

## 5. Git & Workspace Isolation

- Check `git status` first; preserve unrelated user changes; never run destructive resets/cleans.
- Default to one active writer; use sibling Git worktrees (never inside the dotfiles repo) with disjoint `write_paths` for justified parallel writers. Remember Git worktrees are NOT OS security sandboxes.
- Never commit, amend, rebase, push, or expose repositories without explicit authorization (`publication-gate`).

## 6. Multi-Harness Orchestration

- **AGY (`agy`):** Primary lead orchestrator, decomposition, integration, and final delivery verification.
- **Firstmate:** Primary crew dispatch, worktree lifecycle, supervision, handoff, and recovery runtime where adopted.
- **Codex CLI:** Active editable worker in assigned isolated worktrees and preferred independent read-only validator (`codex exec -s read-only`).
- **OpenCode / Copilot CLI:** Specialist/alternative execution only against verified runtime compatibility (`docs/compatibility/HARNESS_COMPATIBILITY_MATRIX.md`).
- **Graphify (`graphify-out/`):** Derived, worktree-scoped read-only code-knowledge & experiential memory overlay (`query`, `save-result`, `reflect`); source code, ADRs, and Git remain authoritative.

## 7. Skills & Knowledge Navigation

- **Portable Skills (`~/.agents/skills/`):** Load `SKILL.md` on demand (`intent-and-contract`, `repo-plan-and-execute`, `checkpoint-and-handoff`, `evidence-verification`, `independent-review`, `publication-gate`).
- **Workflow Knowledge Base:** Consult `docs/workflow/00-INDEX.md` inside the dotfiles workflow repo (Trust Stack, Option B `G1–G5`/`C1–C5`, harness compatibility, templates).
- **Completion Reports:** State what changed, affected files, exact checks run after final edit, remaining risks/unknowns, and required manual actions.
