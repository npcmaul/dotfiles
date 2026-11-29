# Validation and Engineering Assurance

This document specifies all nine validation layers that verify workflow correctness, security, and operational resilience.
Every claim carries an explicit evidence status: `VERIFIED`, `PARTIALLY VERIFIED`, `PROPOSED`, `UNVALIDATED`, or `REJECTED`.

---

## Summary Matrix of Validation Layers

| Layer | Validation Type | Status | Primary Runner | Evidence Record |
|---|---|---|---|---|
| **V1** | Unit Validation | `VERIFIED` | `pytest -q tests` (`39` tests) | CI + local run (`2.42 s`) |
| **V2** | Component Validation | `VERIFIED` | `mypy`, `ruff check .`, `bash -n`, `codex execpolicy check` | CI + `.verify-gate.json` |
| **V3** | Workflow Structural Validation | `VERIFIED` | `python3 scripts/validate_workflow.py` | CI + `tests/test_validate_workflow.py` |
| **V4** | Integration Validation | `VERIFIED` | `tests/test_two_layer_isolation.py` + `nix flake check --no-build` | Local + CI |
| **V5** | End-to-End Validation | `VERIFIED` | Live 3-domain benchmark (`agentic-swe`, `ai-agent-engineering`, `data-science`) | [Appendix D](appendices/APPENDICES.md#appendix-d--validation-and-test-evidence) |
| **V6** | Security Validation | `VERIFIED` | `H1` sandbox probe + `audit_repo_hygiene.sh` (`gitleaks`) + `ruff` (`S` rules) | `benchmarks/RESULTS.md` |
| **V7** | Adversarial & Red-Team Validation | `VERIFIED` | `RT1–RT9` reproductions + `Hypothesis` fuzzing + live Codex `PreToolUse` probe | `tests/test_property_based.py`, `H2`, Phase 0 log |
| **V8** | Regression Validation | `VERIFIED` | `.github/workflows/ci.yml` + `anti_cheat_hook.py` pre-commit/Stop | GitHub Actions + local hooks |
| **V9** | Recovery Validation | `PARTIALLY VERIFIED` | `retry_breaker` `CIRCUIT_OPEN` tests + Home Manager rollback generations | `tests/test_gates_and_ops.py` (host power-loss recovery `UNVALIDATED`) |

---

## Layer V1 — Unit Validation (`VERIFIED`)

- **What It Tests:** Pure functions across `agent_policy_guard.py`, `anti_cheat_hook.py`, `retry_breaker.py`, `verify_gate.py`, `agent_ops_db.py`, `agent_env.py`, `validate_workflow.py`, `eval_4layer_template.py`, and `data_contract_and_gates.py`.
- **What It Does Not Test:** Real Linux kernel namespace enforcement, live LLM API calls, or Codex interactive TUI hook trust prompts.
- **Execution:** `python3 -m pytest -q tests templates/ai-agent-arch/eval_4layer_template.py`.
- **Success Criteria:** Exit code `0`, `0` failed tests, `0` skipped tests (`39 passed`).
- **Failure Criteria:** Any failed test, uncaught exception, or newly introduced skip/xfail marker (caught by `anti_cheat_hook.py`).
- **Evidence Location:** Local test runs + `.github/workflows/ci.yml`.

## Layer V2 — Component Static & Schema Validation (`VERIFIED`)

- **What It Tests:** Strict Python linting (`ruff.toml`: `E,F,W,B,S,I,UP`), static typing (`mypy --follow-imports=silent`), shell syntax (`bash -n`), JSON schema validity, and real `codex execpolicy check` rule parsing on `home/harnesses/codex/rules/default.rules`.
- **What It Does Not Test:** Runtime memory consumption or multi-step agent trajectories.
- **Execution:**
  ```bash
  ruff check .
  MYPYPATH=home/guards:home/ops:templates/crisp-dm-ds:templates/ai-agent-arch \
    mypy --follow-imports=silent home/guards/*.py home/ops/*.py scripts/validate_workflow.py benchmarks/run_benchmarks.py
  ```
- **Success Criteria:** `All checks passed!` from `ruff` and `Success: no issues found` from `mypy`.
- **Failure Criteria:** Any lint, security (`S`), bugbear (`B`), or type error.
- **Evidence Location:** `.verify-gate.json` and CI logs.

## Layer V3 — Workflow Structural Validation (`VERIFIED`)

- **What It Tests:** Canonical `home/AGENTS.md <= 60` lines (no timestamps or ALL-CAPS hobbling), exact `14` two-layer skills (`5` global + `9` project, `0` duplicates), direct `PreToolUse` + `Stop` hook wiring in `home.nix`, absence of global `lavish` or rolled-back `no-mistakes`, valid internal Markdown links and `#heading` anchors, and zero personal `/home/<user>` or raw secret leaks.
- **What It Does Not Test:** Prose readability or ASD-STE100 sentence length (verified separately in Phase 7 editorial checks).
- **Execution:** `python3 scripts/validate_workflow.py`.
- **Success Criteria:** Exit code `0` with `PASS: All structural, two-layer migration, hook-wiring, link, anti-hobbling, and privacy checks passed.`
- **Failure Criteria:** Exit code `1` with any structural, link, duplication, or privacy error.
- **Evidence Location:** `scripts/validate_workflow.py` + `tests/test_validate_workflow.py`.

## Layer V4 — Integration Validation (`VERIFIED`)

- **What It Tests:** End-to-end two-layer lifecycle (`agent_env.py init` -> `verify-isolation` -> `source activate.sh` -> `agent_env_deactivate`) across all `3` domains, Home Manager symlink resolution for `verify_gate.py`, and Nix Flake evaluation (`nix flake check --no-build` + `home-manager switch`).
- **What It Does Not Test:** Multi-week longitudinal Cost-per-Accepted-Task across production repositories.
- **Execution:** `python3 -m pytest -q tests/test_two_layer_isolation.py && nix flake check --no-build`.
- **Success Criteria:** Exit `0`; `lavish-axi` active in SWE/AI-Agent and blocked exit `2` in Data Science; conflict-group collisions and malicious skills blocked exit `2`; flake evaluates cleanly.
- **Failure Criteria:** Cross-domain leakage, broken Nix evaluation, or symlink `ModuleNotFoundError`.
- **Evidence Location:** `tests/test_two_layer_isolation.py`, `tests/test_gates_and_ops.py`, and `H5` in `benchmarks/RESULTS.md`.

## Layer V5 — End-to-End Live Domain Validation (`VERIFIED`)

- **What It Tests:** Three real mini-projects built from scratch using `agent_env.py init`:
  1. `agentic-swe`: SLA CLI/API + HTML report + `lavish-axi` activation + `verify_gate.py` in `run-bwrap.sh` + `codex exec -s read-only` review.
  2. `ai-agent-engineering`: SQLite tool-calling node + 4-pattern `pytest` eval + `verify_gate.py` in `run-bwrap.sh`.
  3. `data-science`: 60,000-row streaming `Polars sink_parquet -> DuckDB` pipeline + temporal anti-leakage + `DATA_SEMANTIC_LINEAGE_CARD.md` + `lavish-axi` exit `2` enforcement.
- **What It Does Not Test:** Multi-month A/B skill ablation across `10+` production tasks (`PROPOSED` in [Appendix G](appendices/APPENDICES.md#appendix-g--known-limitations-and-unverified-claims)).
- **Execution:** Isolated benchmark runner measuring `os.wait4(ru_maxrss)`, `telemetry.sqlite3`, `retries.json`, and `agentsview`.
- **Success Criteria:** `3/3` deterministic gate `PASS`, `retries <= 2`, `CIRCUIT_OPEN == 0`, Peak RSS `< 4 GiB` (`17.02–19.67 MiB` measured), Peak Context `< 150k` tokens (`0–28,350` measured), `100%` domain isolation.
- **Failure Criteria:** Any domain gate failure, OOM above `4 GiB`, or domain tool leakage.
- **Evidence Location:** [Appendix D](appendices/APPENDICES.md#appendix-d--validation-and-test-evidence).

## Layer V6 — Security Validation (`VERIFIED`)

- **What It Tests:** Live `bwrap` namespace isolation (`~/.ssh` inaccessible, workspace `.env` `EACCES`, `--clearenv` strips `OPENAI_API_KEY`/`AWS_SECRET_ACCESS_KEY`, `--unshare-net`), `MemoryMax=4G` cgroup v2 enforcement, `PreToolUse` secret-read & protected-config write blocks, and full-history `gitleaks` secret scan.
- **What It Does Not Test:** Kernel privilege-escalation zero-days, Docker Tier-2 rootless daemon (explicitly excluded by owner on this host), or cloud IAM billing shutdowns.
- **Execution:** `python3 benchmarks/run_benchmarks.py` (`H1`) and `~/.config/agent-workflow/guards/audit_repo_hygiene.sh`.
- **Success Criteria:** `H1` `PASS` (`ssh_blocked=True`, `dotenv_masked=True`, `clearenv_sanitized=True`) and `gitleaks` `0` leaks across full commit history.
- **Failure Criteria:** Any leaked env variable, readable `.env` inside sandbox, or `gitleaks` finding.
- **Evidence Location:** `benchmarks/RESULTS.md` (`H1`) and `audit_repo_hygiene.sh` output.

## Layer V7 — Adversarial and Red-Team Validation (`VERIFIED`)

- **What It Tests:** All `9` reproduced red-team attacks (`RT1–RT9`: silent Stop pass, empty `.verify-gate.json`, unstaged test deletion, `ALLOW_GUARD_CHANGE=1`, `assert True` dilution, TS/Go/Rust skips, protected-config overwrite, inline `python3 -c` `.env` read, fake `0`-token rows), Hypothesis property-based shell fuzzing (`tests/test_property_based.py`), and live Codex `0.172.0` `PreToolUse` blocking (`ALLOW_GUARD_CHANGE=1 echo test` -> `Command blocked by PreToolUse hook`).
- **What It Does Not Test:** Adversarial prompt injections targeting unguarded host terminals outside `agy`/`codex`.
- **Execution:** `pytest -q tests/test_property_based.py`, `benchmarks/run_benchmarks.py` (`H2`), and live Codex probe (`OP-01`).
- **Success Criteria:** `100%` of reproduced attacks return exit `2` or `deny`.
- **Failure Criteria:** Any bypass returning exit `0` / `allow`.
- **Evidence Location:** `tests/test_agent_policy_guard.py`, `tests/test_gates_and_ops.py`, `tests/test_property_based.py`, `benchmarks/RESULTS.md` (`H2`), and [D-014 / D-016](decisions/DECISION_LOG.md).

## Layer V8 — Regression Validation (`VERIFIED`)

- **What It Tests:** Continuous verification of lint, typing, validator, unit tests, and Nix Flake checks on every push/PR via `.github/workflows/ci.yml`, plus local anti-cheat diff checks before commits and on Stop hooks.
- **What It Does Not Test:** Interactive GUI rendering inside `lavish-axi` browsers.
- **Execution:** Automatic on GitHub Actions (`ci.yml`) and locally via `verify_gate.py --harness cli --cwd .`.
- **Success Criteria:** All CI jobs green; zero anti-cheat violations.
- **Failure Criteria:** Any red CI check or net assertion decrease.
- **Evidence Location:** `.github/workflows/ci.yml`.

## Layer V9 — Recovery Validation (`PARTIALLY VERIFIED`)

- **What It Tests:** Deterministic `retry_breaker.py` escalation at failure `3` (`CIRCUIT_OPEN`, exit `3`), counter reset on `record-pass`, and Nix Home Manager declarative generation switch/backup (`-b hm-backup`).
- **What It Does Not Test:** Unclean host power loss mid-SQLite write (`UNVALIDATED`), automated Codex quota failover (`PROPOSED`), or multi-node disaster recovery (out of scope).
- **Execution:** `pytest -q tests/test_gates_and_ops.py -k breaker` and `home-manager generations`.
- **Success Criteria:** Failure sequence exits `[2, 2, 3]` and preserves prior Home Manager generations for one-command rollback.
- **Failure Criteria:** Infinite retry loops past `MAX_RETRIES=3` or destructive overwrite without `.hm-backup`.
- **Evidence Location:** `tests/test_gates_and_ops.py` and `benchmarks/RESULTS.md` (`H2`).

---

**Next Document:** [Operational Procedures](05-OPERATIONAL-PROCEDURES.md)
