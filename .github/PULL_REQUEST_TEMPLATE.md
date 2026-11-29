## Summary
- **Scope / Intent:**
- **Decision Record (ADR):** `D-XXX` (or `N/A` for minor fix)

## Verification Evidence (Post-Final-Edit)
- [ ] `git diff --check` (exit `0`)
- [ ] `python3 scripts/validate_workflow.py` (exit `0`)
- [ ] `ruff check home scripts tests templates benchmarks` (exit `0`)
- [ ] `python3 -m pytest -q tests` (exit `0`)
- [ ] `find home skills templates -name '*.sh' -exec bash -n {} +` (exit `0`)
- [ ] `nix flake check --no-build` & `nix build --no-link .#homeConfigurations.default.activationPackage` (exit `0`)
- [ ] `bash skills/publication-gate/scripts/audit_repo_hygiene.sh` (exit `0`, zero `gitleaks` findings)
- [ ] `python3 benchmarks/run_benchmarks.py --ci` (exit `0`)

## Safety & Anti-Cheating Confirmation
- [ ] Zero OS/pacman/sudo mutations
- [ ] Zero deleted tests, skipped assertions, or weakened policy guards
- [ ] Zero personal `/home/<username>` paths or secrets staged
