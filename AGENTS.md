# Dotfiles Repository — Project Agent Instructions

These instructions apply inside this repository and supplement [`home/AGENTS.md`](home/AGENTS.md).

## 1. Repository Role

This repository is the **declarative user-space Nix/Home Manager configuration, wired deterministic guard system, and runnable domain template suite** for Omarchy Linux workstations.

- Keep product code and personal/host secrets strictly out of this repository.
- Enforce zero dead code, zero unwired scripts, and zero broken Markdown links (`scripts/validate_workflow.py`).

## 2. Structural & Quality Standards

- **`home/AGENTS.md`:** Strictly `<= 60` lines, 100% static append-only prefix (zero timestamps, zero volatile state, zero personal `/home/<user>` paths).
- **Skills (`skills/<name>/SKILL.md`):** Conform to Agent Skills YAML frontmatter (`name`, `description`), `< 500` lines, zero ALL-CAPS hobbling bloat.
- **Wired Enforcement:** Every guard/telemetry module in `home/guards/` and `home/ops/` must be actively wired into `home/harnesses/` or Git hooks and covered by automated tests.
- **ADRs:** Record material architectural decisions in [`docs/decisions/DECISION_LOG.md`](docs/decisions/DECISION_LOG.md) and update [`CHANGELOG.md`](CHANGELOG.md).

## 3. Mandatory Pre-Completion Verification

Run fresh after the final edit:
1. `git diff --check`
2. `python3 scripts/validate_workflow.py`
3. `ruff check home scripts tests templates benchmarks`
4. `python3 -m pytest -q tests` (or `python3 -m unittest discover -s tests -v`)
5. `find home skills templates -name '*.sh' -exec bash -n {} +`
6. `nix flake check --no-build` and `nix build --no-link .#homeConfigurations.default.activationPackage`
7. `bash skills/publication-gate/scripts/audit_repo_hygiene.sh`
