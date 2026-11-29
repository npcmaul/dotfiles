# Changelog

All notable changes to this repository are documented in this file.

## [3.0.0] — 2026-11-29 (Clean-Slate GreenSlate Overhaul — `D-013`)

### Added
- **Wired Stop Verification Hooks:** Connected `home/guards/verify_gate.py` directly into `home/harnesses/antigravity/hooks.json` (`Stop`) and `home/harnesses/codex/hooks.json` (`Stop`), orchestrating `.verify-gate.json`, `anti_cheat_hook.py`, `retry_breaker.py` (`MAX_RETRIES=3`), and `agent_ops_db.py` telemetry.
- **User-Space Cgroup v2 Isolation:** Upgraded `home/sandbox/run-bwrap.sh` with `systemd-run --user --scope -p MemoryMax=4G -p TasksMax=256` and workspace `.env` masking.
- **Declarative Python Eval & DS Runtime:** Added `ruff` and `python3.withPackages [ pytest polars duckdb ]` to `home.nix` (zero `pacman`/`sudo`).
- **Real Local Benchmark Suite (`H1–H4`):** Added `benchmarks/run_benchmarks.py` and `benchmarks/RESULTS.md` measuring live sandbox latency/security, exit-code-2 enforcement, token-footprint reduction, and end-to-end SWE/AI-Agent/CRISP-DM domain readiness.
- **Enterprise Open-Source Governance:** Added `ARCHITECTURE.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`, `LICENSE` (MIT), `.verify-gate.json`, `.github/ISSUE_TEMPLATE/`, and `.github/PULL_REQUEST_TEMPLATE.md`.

### Changed
- **Telemetry Schema (`home/ops/agent_ops_db.py`):** Added `gate_status`, `retries`, and `duration_ms` columns with automatic SQLite migration.
- **Runnable Domain Templates:** Upgraded `templates/ai-agent-arch/eval_4layer_template.py` to native `pytest` tests and `templates/crisp-dm-ds/data_contract_and_gates.py` to execute real memory-capped DuckDB + Polars `LazyFrame` pipelines.
- **Clean-Slate `README.md` & Skills:** Rebuilt `README.md` with Mermaid architecture diagram and verified benchmarks; updated all 6 `skills/*/SKILL.md` manifests to remove legacy links.

### Removed
- Pruned **37 legacy files**: unused OpenCode & Copilot harness configs, unwired baseline snapshots, 15 stale 9-layer/7-harness prose docs and legacy SVGs, 7 duplicate generic templates, and 9 synthetic static JSON replay stubs (`evaluation/`).

## [2.0.0] — 2026-11-29 (Agentic v2 Overhaul — `D-012`)

- Hardened OpenCode guard fail-closed handling, introduced `home/sandbox/`, `verify_gate.py`, `retry_breaker.py`, `anti_cheat_hook.py`, `agent_ops_db.py`, and initial domain templates.

## [1.0.0] — 2026-11-28 (Initial Declarative Dotfiles & PreToolUse Guards — `D-010`)

- Established Nix Flakes + Home Manager dotfiles, canonical `home/AGENTS.md`, shared `agent_policy_guard.py`, 6 portable skills, and GitHub Actions CI.
