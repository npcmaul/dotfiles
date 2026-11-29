# Contributing

Thank you for helping improve `npcmaul/dotfiles`. This repository follows strict verification-first, zero-bloat engineering standards.

## Core Rules

1. **User-Space & Nix Only:** Never introduce `pacman`, `sudo`, or mutations to `/usr/share/omarchy`, `/etc/*`, `/boot`, or GPU drivers.
2. **Zero Passive Scripts:** Any new guard, hook, or telemetry script must be actively wired into a harness hook, Git hook, or CI workflow and covered by automated tests.
3. **Anti-Cheating Discipline:** Never delete tests, inject `@unittest.skip` / `@pytest.mark.skip`, or weaken policy guards to achieve a green build.
4. **No Personal Data or Secrets:** Never commit personal `/home/<username>` paths, `.env` files, private keys, tokens, or local SQLite databases.
5. **Prefix Hygiene:** Keep `home/AGENTS.md` strictly `<= 60` lines and 100% static (no timestamps or volatile runtime state).

## Local Development Workflow

```bash
# 1. Create a feature branch
git checkout -b feat/<short-topic>

# 2. Install the anti-cheating pre-commit hook
cp templates/agentic-swe/pre-commit-anti-cheat.sh .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit

# 3. Run the mandatory verification suite after your final edit
git diff --check
python3 scripts/validate_workflow.py
ruff check home scripts tests templates benchmarks
python3 -m pytest -q tests
find home skills templates -name '*.sh' -exec bash -n {} +
nix flake check --no-build
nix build --no-link .#homeConfigurations.default.activationPackage
bash skills/publication-gate/scripts/audit_repo_hygiene.sh
python3 benchmarks/run_benchmarks.py --ci
```

## Pull Request Checklist

- Document material architectural changes in [`docs/decisions/DECISION_LOG.md`](docs/decisions/DECISION_LOG.md) and [`CHANGELOG.md`](CHANGELOG.md).
- Include fresh post-edit verification output in your PR description.
- Ensure zero broken Markdown links and zero `gitleaks` findings.
