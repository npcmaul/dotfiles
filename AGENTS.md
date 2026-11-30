# Dotfiles Repository — Project Agent Instructions

These instructions apply inside this repository and supplement [`home/AGENTS.md`](home/AGENTS.md).

## 1. Repository Role

This repository is the **Two-Layer Agentic Engineering Platform** (Nix Flakes + Home Manager global profile, red-team hardened guards, upstream Superpowers/Matt Pocock/lavish-axi migrations, and Layer 2 isolated project environments) for Omarchy Linux workstations.

## 2. Non-Negotiable Invariants

- **`home/AGENTS.md`:** Strictly `<= 60` lines, 100% static append-only prefix.
- **Zero Legacy Built-In Skills:** All 6 legacy `skills/*` have been migrated to `vendor/` and `home/guards/audit_repo_hygiene.sh`. Never re-introduce duplicate built-in skills.
- **Two-Layer Isolation:** Never expose `lavish-axi`, `agent-browser`, or frontend/UI skills in `home.nix` (Layer 1 global). Keep domain-specific capabilities strictly inside `profiles/` and `agent_env.py` (Layer 2).
- **Direct Hook Wiring:** Both `~/.gemini/config/hooks.json` and `~/.codex/hooks.json` must remain wired directly in `home.nix`.
- **Trunk-Based Profile Workflow:** Commit and push verified incremental profile/platform updates directly on `master` with commit messages accurately naming the actual change; create a temporary descriptive branch only for high-risk architectural overhauls.

## 3. Mandatory Pre-Completion Verification

Run fresh after the final edit:
1. `git diff --check`
2. `python3 scripts/validate_workflow.py`
3. `ruff check home scripts tests templates benchmarks`
4. `python3 -m mypy --ignore-missing-imports home/guards home/ops scripts templates/ai-agent-arch templates/crisp-dm-ds benchmarks`
5. `python3 -m pytest -q tests templates/ai-agent-arch/eval_4layer_template.py`
6. `find home templates -name '*.sh' -exec bash -n {} +`
7. `nix flake check --no-build` and `nix build --no-link .#homeConfigurations.default.activationPackage`
8. `bash home/guards/audit_repo_hygiene.sh`
9. `python3 benchmarks/run_benchmarks.py --ci`
