# Changelog

All notable changes to this repository are documented in this file.

## [Unreleased]

### Added
- **Visual Explainer Figure Set (`docs/assets/`, `D-025`):** 8 single-version 1920x1080 black-canvas SVG figures (enforcement-pipeline hero, system architecture, `W0–W8` enforcement lifecycle, two-role workflow, design principles, sandbox threat model, token economics, `H1–H5` + `BM-1..BM-8` benchmark scoreboard) with real brand logos in official colours and updated platform facts (domains `swe`/`agent`/`ds`, current per-domain skills), replacing the `D-019` light/dark pairs and embedded as plain `<img>` elements.
- **Theme-Aware SVG Figure Set (`docs/assets/`, `D-019`):** 7 professional figures (system architecture & `W0–W8` lifecycle, enforcement lifecycle, two-role workflow, design principles, sandbox threat model, token economics, `H1–H5` benchmark scoreboard), each as transparent light/dark SVG pairs embedded contextually via `<picture>`.
- **README Hero Figure:** Dark hero artwork above the README title — Omarchy/Nix foundation mega-card, the gated pipeline, all 14 vendored skills with upstream credits, guards, and the platform toolchain (`docs/assets/hero-foundation-pipeline-dark.svg`).
- **References and Acknowledgements (`README.md` Section 10):** Public summary of the Appendix A source registry — `obra/superpowers`, `mattpocock/skills`, `kunchenguid/lavish-axi`, `kunchenguid/firstmate`, `kunchenguid/no-mistakes` (evaluated, rolled back), `kenn-io/agentsview`, Anthropic guidance, Agent Skills specification, Bubblewrap/systemd, Nix/Home Manager, CRISP-DM/DuckDB/Polars, and ASD-STE100 — with provenance classifications and licenses.

### Changed
- **README Header:** Centered title, tagline, badge row, and section navigation links.
- **Appendix C:** Diagram index now references the SVG figure set.

### Removed
- **Mermaid Diagrams:** All Mermaid blocks removed from `README.md`, `ARCHITECTURE.md`, and `docs/02-END-TO-END-WORKFLOW.md` (vendored upstream files under `vendor/` unchanged).

## [4.0.0] — 2026-11-29 (Two-Layer Platform, Red-Team Hardening & Upstream Skill Migrations — `D-014`)

### Added
- **Two-Layer Capability Architecture (`home/ops/agent_env.py` + `profiles/`):** Isolated virtualenv-style project environments for `swe`, `agent`, and `ds` with deterministic skill priority, conflict-group exclusion (`frontend-design` XOR `design-taste-frontend`), pre-install security auditing, and SHA256 `skill-lock.json`.
- **Mandatory `lavish-axi` Domain Adoption & Exclusion:** Adopted `lavish-axi@0.1.99` + `lavish` skill exclusively for `swe` and `agent`; enforced programmatic exit-code-2 exclusion in `ds` and zero global exposure.
- **Real Transcript Telemetry (`agentsview v0.48.0`) & Strict Verification Stack:** Packaged `agentsview`, `mypy` (`1.20.1`), and `hypothesis` (`6.151.10`) declaratively in `home.nix`; tightened `ruff.toml` to `["E", "F", "W", "B", "S", "I", "UP"]`; added property-based fuzz tests (`tests/test_property_based.py`) and 3-domain isolation tests (`tests/test_two_layer_isolation.py`).
- **Standard 5 & 6 Upgrades:** Added Pattern 3 (multi-turn SQLite state/memory) and Pattern 4 (multi-agent Builder -> Fresh-Context Validator handoff) to `eval_4layer_template.py`; added dynamic semantic KB updater, semantic duplicate detector, and `ComputeBudgetGuard` to `data_contract_and_gates.py`.

### Changed & Security Fixes (9/9 Red-Team Bypasses Remediated)
- **`verify_gate.py`:** Eliminated silent pass on dirty repos without `.verify-gate.json`, enforced fail-closed exit `2` on empty `"commands": []`, switched anti-cheat inspection to full working tree (`git diff HEAD`), added `--sandbox` execution mode, and fixed honest `NULL` `gate_only` telemetry.
- **`anti_cheat_hook.py`:** Added assertion-dilution tautology detection (`assert True`), multi-language test/skip coverage (Python, JS/TS, Go, Rust), `.verify-gate.json`/`.agent-env.json` protection, and interactive-only override guard.
- **`agent_policy_guard.py`:** Removed dead `copilot` code, blocked `ALLOW_GUARD_CHANGE` env overrides, write-protected `.verify-gate.json`/`.agent-env.json`/`.git/hooks/`, and blocked inline `python3 -c`/`node -e` secret access.
- **`run-bwrap.sh`:** Added `--clearenv` environment sanitization and recursive workspace `.env*` masking.
- **`home.nix`:** Wired `~/.codex/hooks.json` directly instead of a passive blueprint path.

### Migrated & Removed
- **Migrated & Removed All 6 Obsolete Built-In Skills (`skills/*`):** Replaced with curated `obra/superpowers` (11 skills, MIT) + `mattpocock/skills` (`grilling`, `handoff` global; `improve-codebase-architecture`, `domain-modeling`, `diagnosing-bugs` project-scoped, MIT) and moved `audit_repo_hygiene.sh` into `home/guards/audit_repo_hygiene.sh`.

## [3.0.0] — 2026-11-29 (Clean-Slate GreenSlate Overhaul — `D-013`)
- Pruned 37 legacy files, wired initial `Stop` hooks, added cgroup v2 `run-bwrap.sh`, enterprise docs, and `H1–H4` benchmarks.

## [2.0.0] — 2026-11-29 (`D-012`) & [1.0.0] — 2026-11-28 (`D-010`)
- Initial Nix Flakes + Home Manager dotfiles, `agent_policy_guard.py`, and GitHub Actions CI.
