# Dotfiles Repository — Agent Instructions

These instructions apply specifically when operating inside `~/Projects/github/npcmaul/dotfiles` and supplement [`home/AGENTS.md`](home/AGENTS.md).

## 1. Repository Role

This repository is the **declarative user configuration and personal agent workflow knowledge base**.

- Keep product code and unrelated projects out of this repository.
- Maintain clear separation between:
  - **Accepted policy / verified facts**
  - **Proposals / unvalidated drafts**
  - **Historical records** (preserve rather than silently rewriting)

## 2. Authority and Safety Boundaries

- **Home Manager (`flake.nix`, `home.nix`):** Inspect existing symlinks on the host before changing `home.file` targets. Never overwrite OS-managed (`/usr/share/omarchy`, `/etc/mise`) or uninspected user configs.
- **Canonical instructions (`home/AGENTS.md`):** Keep concise and navigational (~100 lines max). Place detailed procedures in `skills/` and deep technical knowledge in `docs/`.
- **Publication safety:** This repository may be public. Never stage, commit, or push API keys, tokens, credentials, local runtime databases, private host secrets, or unattributed third-party code.

## 3. Documentation & Skill Standards

- Every substantive document in `docs/` must include a metadata header (`Purpose`, `Scope`, `Status`, `Version`, `Source / Provenance`, `Related Documents`, `Maintenance`).
- Every skill in `skills/<name>/SKILL.md` must conform to the [Agent Skills specification](https://agentskills.io/specification) (`name`, `description`, concise body under 500 lines, progressive disclosure into `references/` or `scripts/`).
- Update [`docs/decisions/DECISION_LOG.md`](docs/decisions/DECISION_LOG.md) when making material architectural or policy changes.

## 4. Verification Before Completion

Before claiming changes in this repository are complete:
1. Run `python3 scripts/validate_workflow.py`.
2. Run `python3 -m unittest discover -s tests -v`.
3. Run `bash skills/publication-gate/scripts/audit_repo_hygiene.sh`.
4. Validate Nix/Home Manager configuration (`nix flake check` and `home-manager build --impure --no-out-link --flake .#default` or `nix build --no-link`) whenever `flake.nix`, `home.nix`, or managed `home/` sources change (do not run `home-manager switch` without authorization).
5. Confirm `git status` shows only intended changes and no untracked secrets or build artifacts (`result`, `result-*`).
