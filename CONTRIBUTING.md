# Contributing

Thank you for helping improve `npcmaul/dotfiles`. This repository enforces strict verification-first, two-layer isolation, and zero-bloat engineering standards.

## Core Rules

1. **User-Space & Nix Only:** Never introduce `pacman`, `sudo`, or mutations to `/usr/share/omarchy`, `/etc/*`, `/boot`, or GPU drivers.
2. **Respect Two-Layer Boundaries:** Never add domain-specific tools (`lavish-axi`, `agent-browser`, frontend/UI skills) to global `home.nix`; configure them in `profiles/<domain>/profile.json` and `home/ops/agent_env.py`.
3. **Anti-Cheating Discipline:** Never delete tests, inject skip/xfail/ignore markers, dilute assertions (`assert True`), or empty `.verify-gate.json`.
4. **No Personal Data or Secrets:** Never commit personal `/home/<username>` paths, `.env` files, private keys, tokens, or local SQLite databases.
5. **Prefix Hygiene:** Keep `home/AGENTS.md` strictly `<= 60` lines and 100% static.

## Local Verification Suite

```bash
git diff --check
python3 scripts/validate_workflow.py
ruff check home scripts tests templates benchmarks
python3 -m mypy --ignore-missing-imports home/guards home/ops scripts templates/ai-agent-arch templates/crisp-dm-ds benchmarks
python3 -m pytest -q tests templates/ai-agent-arch/eval_4layer_template.py
find home templates -name '*.sh' -exec bash -n {} +
nix flake check --no-build
nix build --no-link .#homeConfigurations.default.activationPackage
bash home/guards/audit_repo_hygiene.sh
python3 benchmarks/run_benchmarks.py --ci
```
