# Component and Interface Contracts

This document specifies the exact contract of each encapsulated unit (`U-01` through `U-10`) identified in [ARCHITECTURE.md](../ARCHITECTURE.md).
Every contract states what belongs inside the unit, what belongs outside it, and any shared state it reads or writes.

---

## Shared State Disclosure

No two units are claimed independent when they share state. The table below discloses all shared files across units:

| Shared Artifact | Writers | Readers | Coupling Purpose |
|---|---|---|---|
| `.agent-env.json` | `agent_env` | `agent_policy_guard`, `verify_gate`, `agent_env` | Declares project domain and `forbidden_tools` |
| `.verify-gate.json` | `agent_env` (default), Human | `verify_gate`, `anti_cheat_hook`, `validate_workflow` | Declares deterministic verification commands and sandbox flag |
| `retries.json` (`~/.local/state/agent-workflow/`) | `retry_breaker` (via `verify_gate`) | `retry_breaker`, `verify_gate` | Persists consecutive gate failure counts for `MAX_RETRIES=3` |
| `telemetry.sqlite3` (`~/.local/state/agent-workflow/`) | `agent_ops_db` (via `verify_gate` or CLI) | `agent_ops_db`, Human | Stores gate run outcomes and optional token records |
| `profiles/*.json` | Human (repo source) | `agent_env`, `validate_workflow` | Defines Layer 1/Layer 2 policy, conflict groups, and domain profiles |

---

## 1. `agent_policy_guard`

- **Name:** `agent_policy_guard` (`home/guards/agent_policy_guard.py` wrapped by `home/guards/policy-check.sh`).
- **Responsibility:** Evaluates every `PreToolUse` payload for destructive shell operations, secret access, protected guard writes, inline interpreter secret reads, and Layer 2 domain `forbidden_tools`.
- **Scope:** Inside: shell tokenization, wrapper unwrapping, substitution scanning, path normalization, `.agent-env.json` lookup, harness output formatting. Outside: OS process containment (`run-bwrap`), post-edit test execution (`verify_gate`), and human approval prompts.
- **Inputs:** Stdin JSON (or `--payload`) matching Antigravity (`toolCall`) or Codex (`tool_name`, `tool_input`) schemas; optional `--harness {agy,codex}`; optional `.agent-env.json` found by walking up from `cwd` to Git root.
- **Outputs:**
  - `agy`: exit `0` + stdout `{"decision": "allow"}` or `{"decision": "deny", "reason": "..."}`.
  - `codex`: exit `0` + stdout `{}` on allow; exit `2` + `stderr` blocking reason + stdout `{"decision": "block", "reason": "..."}` on deny.
- **Preconditions:** Python `3.13+` stdlib available; invoked before tool execution by harness hook config.
- **Postconditions:** Unsafe commands or forbidden domain tools never pass; zero filesystem mutations occur.
- **Dependencies:** Python stdlib only (`argparse`, `json`, `os`, `pathlib`, `posixpath`, `re`, `shlex`, `sys`).
- **Interfaces:** CLI stdin/stdout/stderr; Python functions `evaluate_command`, `evaluate_payload`, `format_output`.
- **State Ownership:** Stateless (read-only access to `.agent-env.json`).
- **Error Conditions:** Empty stdin, invalid JSON, non-object JSON, missing `tool_name`, missing `command`, malformed wrapper flags.
- **Recovery Behavior:** Fail-closed on every parse or schema error (returns deny / exit `2`). Operator corrects payload or command.
- **Security Boundaries:** Protects `.verify-gate.json`, `.agent-env.json`, `.no-mistakes.yaml`, `.git/hooks/`, `~/.codex/hooks.json`, `~/.gemini/config/hooks.json`, `~/.config/agent-workflow/guards/`, `~/.ssh/`, `.env*`, and system prefixes (`/etc`, `/usr`, `/boot`). Blocks `ALLOW_GUARD_CHANGE` in agent shell commands.
- **Validation Criteria:** All unit tests in `tests/test_agent_policy_guard.py`, fuzz tests in `tests/test_property_based.py`, and live Codex runtime probe (`ALLOW_GUARD_CHANGE=1 echo test` -> blocked exit `2`).

---

## 2. `verify_gate`

- **Name:** `verify_gate` (`home/guards/verify_gate.py`).
- **Responsibility:** Orchestrates deterministic post-edit and Stop-hook verification across working-tree anti-cheating, `.verify-gate.json` command execution, optional `run-bwrap` sandboxing, retry circuit breaking, and honest gate telemetry logging.
- **Scope:** Inside: config parsing, anti-cheat invocation, `.venv`-aware fallback test detection, sandbox wrapping, retry tracking, harness stop formatting. Outside: pre-execution blocking (`agent_policy_guard`) and live transcript cost scraping (`agentsview`).
- **Inputs:** CLI flags (`--harness {cli,agy-stop,codex-stop}`, `--cwd`, `--cmd`, `--config`, `--sandbox`, `--task-id`, `--max-retries`, `--state-file`, `--db`, `--log-telemetry`), optional Stop hook stdin JSON, `.verify-gate.json`, `.agent-env.json`.
- **Outputs:**
  - `cli`: exit `0` + JSON summary on pass; exit `2` + `stderr` failure tail on fail.
  - `codex-stop`: exit `0` + stdout `{}` on pass; exit `2` + `stderr` reason + stdout `{"decision": "block", "reason": "..."}` on fail.
  - `agy-stop`: exit `0` + stdout `{"decision": "allow"}` on pass or `CIRCUIT_OPEN`, or `{"decision": "continue", "reason": "..."}` while `retries < MAX_RETRIES`.
- **Preconditions:** Sibling modules (`anti_cheat_hook.py`, `retry_breaker.py`) exist in `Path(os.path.abspath(__file__)).parent`.
- **Postconditions:** `retries.json` and (when requested) `telemetry.sqlite3` reflect exact check outcome.
- **Dependencies:** `anti_cheat_hook`, `retry_breaker`, optional `agent_ops_db`, optional `run-bwrap.sh`, `git`.
- **Interfaces:** CLI + Stop hook stdin/stdout/stderr; Python `run_verification`, `load_config`.
- **State Ownership:** Delegates state writes to `retry_breaker` (`retries.json`) and `agent_ops_db` (`telemetry.sqlite3`).
- **Error Conditions:** Empty `commands: []`, invalid `.verify-gate.json`, dirty repo with test tampering, missing `run-bwrap.sh` when `--sandbox` requested, command timeout (`120 s` / `45 s` fallback).
- **Recovery Behavior:** Fails closed (exit `2` or `continue`) until root cause is fixed or `MAX_RETRIES=3` triggers `CIRCUIT_OPEN` escalation.
- **Security Boundaries:** Never allows silent pass on dirty repos with tampered tests; never writes fake `0`-token counts (`telemetry_source='gate_only'`, `NULL` tokens).
- **Validation Criteria:** `tests/test_gates_and_ops.py` (including Home Manager symlink resolution test), `H2` red-team benchmark, and live Phase 0/2 executions.

---

## 3. `anti_cheat_hook`

- **Name:** `anti_cheat_hook` (`home/guards/anti_cheat_hook.py`).
- **Responsibility:** Inspects Git diffs for test deletions/renames, skip/xfail/ignore bypass markers, assertion dilution tautologies, net assertion drops, empty `.verify-gate.json` commands, and weakened guard rules.
- **Scope:** Inside: diff inspection (`--staged`, `--working-tree`, `--range`, `--diff-file`) across Python, TS/JS, Go, and Rust test files plus protected guard files. Outside: running test suites (`verify_gate`) and semantic code review (`codex exec -s read-only`).
- **Inputs:** Git repo path (`--repo`), mode flag, or `--diff-file`.
- **Outputs:** Exit `0` (`ANTI_CHEAT_HOOK_PASS`) or exit `2` + `stderr` violation list (`ANTI_CHEAT_HOOK_BLOCKED`).
- **Preconditions:** Target path is a readable Git repository (unless `--diff-file` is passed).
- **Postconditions:** Zero files modified; deterministic violation list printed on failure.
- **Dependencies:** Python stdlib + `git`.
- **Interfaces:** CLI; Python `inspect_name_status`, `inspect_unified_diff`.
- **State Ownership:** Stateless.
- **Error Conditions:** `git diff` error or unreadable diff file -> fail-closed exit `2` (`ANTI_CHEAT_HOOK_ERROR`).
- **Recovery Behavior:** Restore deleted/weakened assertions or guards and fix the underlying implementation bug. Interactive human override (`ALLOW_GUARD_CHANGE=1`) works only in a non-agent TTY (`sys.stdin.isatty()`) and is blocked in agent shells by `agent_policy_guard`.
- **Security Boundaries:** Protects `home/guards/*`, `home/harnesses/*`, `scripts/validate_workflow.py`, `.verify-gate.json`, `.agent-env.json`, `.no-mistakes.yaml`, and multi-language test files.
- **Validation Criteria:** `tests/test_gates_and_ops.py`, `tests/test_property_based.py`, and `H2` benchmark.

---

## 4. `retry_breaker`

- **Name:** `retry_breaker` (`home/guards/retry_breaker.py`).
- **Responsibility:** Enforces the `MAX_RETRIES=3` circuit breaker per `(task, gate)` key.
- **Scope:** Inside: reading/updating JSON failure counters and returning `PASS`, `RETRY_ALLOWED`, or `CIRCUIT_OPEN`. Outside: executing commands or notifying users.
- **Inputs:** State file path (`retries.json`), `task_id`, `gate_name`, optional `reason`, `max_retries` (default `3`).
- **Outputs:** CLI exit `0` (`PASS`), exit `2` (`RETRY_ALLOWED`), or exit `3` (`CIRCUIT_OPEN`) + JSON state on stdout.
- **Preconditions:** Writable parent directory for state file (`~/.local/state/agent-workflow/retries.json`).
- **Postconditions:** Atomic-safe JSON update persisted to `retries.json`.
- **Dependencies:** Python stdlib only.
- **Interfaces:** CLI (`record-fail`, `record-pass`, `status`, `reset`) and Python functions.
- **State Ownership:** Sole writer of `retries.json`.
- **Error Conditions:** Corrupt `retries.json` resets cleanly to empty state dict on load and logs new state.
- **Recovery Behavior:** Reset counter via `record-pass` when fixed, or `reset` after human resolution.
- **Security Boundaries:** User-space state file only; contains no secrets.
- **Validation Criteria:** `tests/test_gates_and_ops.py` and `H2` benchmark sequence `[2, 2, 3]`.

---

## 5. `run-bwrap`

- **Name:** `run-bwrap` (`home/sandbox/run-bwrap.sh`).
- **Responsibility:** Executes a target command inside isolated Bubblewrap Linux namespaces and a `systemd --user` cgroup v2 scope (`MemoryMax=4G`, `TasksMax=256`).
- **Scope:** Inside: namespace setup, `--clearenv`, ephemeral `--tmpfs $HOME`, workspace `.env*` `/dev/null` masking, read-only Nix store and git worktree metadata binds, cgroup wrapping. Outside: container image builds (`run-container.sh`) and tool-call JSON parsing (`agent_policy_guard`).
- **Inputs:** Flags (`--workspace`, `--mem-max`, `--tasks-max`, `--allow-net`, `--ro`, `--no-cgroup`, `--dry-run`) followed by `-- <command...>`.
- **Outputs:** Child process stdout/stderr and exit code; `--dry-run` prints shell-escaped command without execution.
- **Preconditions:** `bwrap` installed; `--workspace` must not equal `$HOME`.
- **Postconditions:** Ephemeral sandbox namespaces and cgroup scope terminate immediately when child exits.
- **Dependencies:** `bwrap`, `systemd-run` (when user bus active), `git` (for worktree metadata detection), `find`.
- **Interfaces:** POSIX CLI wrapper.
- **State Ownership:** Stateless (writes inside scoped `--workspace` unless `--ro` is passed).
- **Error Conditions:** Missing command, `--workspace == $HOME`, missing `bwrap` -> exit `2`. OOM above `MemoryMax=4G` -> kernel OOM kill (`SIGKILL`).
- **Recovery Behavior:** Inspect failure cause; lower batch/worker concurrency or switch to streaming Polars/DuckDB execution if `MemoryMax=4G` is hit.
- **Security Boundaries:** Hides `~/.ssh`, `~/.gnupg`, `~/.aws`, `~/.config/gh`; strips all inherited env vars (`--clearenv`); blocks network (`--unshare-net` default); masks `.env*` (except `.env.example`/`.template`/`.sample`) to `EACCES`.
- **Validation Criteria:** `H1` benchmark (`12.82 ms` bare, `27.7 ms` 4G cgroup, `~/.ssh` & `.env` blocked, `--clearenv` verified), `tests/test_gates_and_ops.py`, and Phase 1/2 worktree & DS runs.

---

## 6. `audit_repo_hygiene`

- **Name:** `audit_repo_hygiene` (`home/guards/audit_repo_hygiene.sh`).
- **Responsibility:** Performs pre-publication diff, filename, regex secret, and full-history `gitleaks` hygiene checks.
- **Scope:** Inside: whitespace/conflict checks, sensitive filename detection, raw credential pattern checks, `gitleaks detect` across full Git history. Outside: personal path/link/schema validation (`validate_workflow`) and remote `git push`.
- **Inputs:** Optional target repository directory (defaults to `$PWD`).
- **Outputs:** Exit `0` on clean audit; non-zero exit + diagnostic report on first violation.
- **Preconditions:** Target is a Git repository; `gitleaks` available in `PATH`.
- **Postconditions:** Zero files modified.
- **Dependencies:** `bash`, `git`, `rg` (or `grep`), `gitleaks`.
- **Interfaces:** CLI script.
- **State Ownership:** Stateless.
- **Error Conditions:** Unresolved conflict markers, tracked sensitive files (`.env`, `*.pem`, `id_rsa`), raw secret token hits, or `gitleaks` findings -> non-zero exit.
- **Recovery Behavior:** Remove leaked files/secrets before committing or pushing; rotate any exposed secret immediately.
- **Security Boundaries:** Read-only scanner; never prints secret file contents.
- **Validation Criteria:** Executed cleanly across all `38+` commits (`0` leaks found) and syntax-checked by `validate_workflow.py` (`bash -n`).

---

## 7. `agent_env`

- **Name:** `agent_env` (`home/ops/agent_env.py`).
- **Responsibility:** Initializes, extends, audits, activates, and verifies isolated Layer 2 Project Environments for `agentic-swe`, `ai-agent-engineering`, and `data-science`.
- **Scope:** Inside: domain profile validation, conflict-group mutual exclusion, global skill deduplication, pre-install security audit, SHA256 lockfile generation, shim creation (`lavish-axi@0.1.99`, optional `agent-browser`), activation shell script generation. Outside: Layer 1 Home Manager packages (`home.nix`).
- **Inputs:** Subcommands `init`, `add-tool`, `add-skill`, `verify-isolation` with `--project`, `--domain`, `--dotfiles-root`, optional `--with-web`, `--ui-skill`.
- **Outputs:** Exit `0` + JSON summary on success; exit `2` + `stderr` policy error on violation. Materializes `.agent-env/`, `.agent-env.json`, `.agents/skills/`, `.gemini/config/skills.json`, `.codex/hooks.json`, and `.verify-gate.json`.
- **Preconditions:** Valid `profiles/skill_policy.json` and `profiles/<domain>/profile.json`.
- **Postconditions:** Lockfile `.agent-env/skill-lock.json` records SHA256 hashes of every installed project skill; `verify-isolation` confirms zero forbidden tools/skills and zero global duplicates.
- **Dependencies:** Python stdlib only.
- **Interfaces:** CLI + Python functions `init_project`, `audit_skill_directory`, `verify_isolation`.
- **State Ownership:** Owns `.agent-env.json` and `.agent-env/*` inside each initialized project.
- **Error Conditions:** Unknown domain, forbidden tool/skill (`lavish-axi` in `data-science`), conflict-group collision (`frontend-design` + `design-taste-frontend`), global skill duplicate, skill `>= 500` lines or blocked security pattern (`curl | bash`, `ALLOW_GUARD_CHANGE=1`, etc.) -> exit `2`.
- **Recovery Behavior:** Remove offending flag/skill and re-run `verify-isolation`.
- **Security Boundaries:** Enforces domain isolation at install time, shell activation time (blocker shell functions returning exit `2`), and runtime (manifest read by `agent_policy_guard`).
- **Validation Criteria:** `tests/test_two_layer_isolation.py`, `H5` benchmark, and Phase 2 3-domain live runs.

---

## 8. `agent_ops_db`

- **Name:** `agent_ops_db` (`home/ops/agent_ops_db.py`).
- **Responsibility:** Stores local gate/task telemetry in SQLite (`telemetry.sqlite3`) without fabricating `0`-token counts and wraps `agentsview` for real session token and cost summaries.
- **Scope:** Inside: SQLite schema initialization, `log-run`, `summary`, `agentsview-usage` (`agentsview report usage daily --since 28d --json`). Outside: scraping harness transcripts directly (`agentsview` owns transcript ingestion).
- **Inputs:** CLI flags or Python `log_run(db_path, record)` dict.
- **Outputs:** SQLite rows in `telemetry_runs` and `trace_index`; JSON summaries on stdout.
- **Preconditions:** Writable SQLite directory (`~/.local/state/agent-workflow/`).
- **Postconditions:** Connection cleanly closed via context manager (`ResourceWarning`-free); `gate_only` runs store `NULL` for unmeasured token/cost columns.
- **Dependencies:** Python stdlib (`sqlite3`, `json`, `subprocess`) + optional `agentsview` binary.
- **Interfaces:** CLI + Python `log_run`, `summarize`, `resolve_db_path`.
- **State Ownership:** Sole writer of `telemetry.sqlite3`.
- **Error Conditions:** Missing `agentsview` binary returns clear error message without corrupting SQLite.
- **Recovery Behavior:** Re-run `init` (idempotent `CREATE TABLE IF NOT EXISTS`) or inspect DB via `sqlite3`.
- **Security Boundaries:** Stores only aggregate metrics and truncated notes (`<= 200` chars); never stores raw prompts or credentials.
- **Validation Criteria:** `tests/test_gates_and_ops.py` and Phase 2 live SQLite inspection.

---

## 9. `validate_workflow`

- **Name:** `validate_workflow` (`scripts/validate_workflow.py`).
- **Responsibility:** Enforces structural, wiring, two-layer skill count (`14` skills, `0` duplicates), link/anchor, anti-hobbling, and privacy invariants across the dotfiles repository.
- **Scope:** Inside: checking `home/AGENTS.md <= 60` lines, verifying `home.nix` exposures and exclusions (no global `lavish` or rolled-back `no-mistakes`), verifying `home/harnesses/*/hooks.json`, validating JSON/shell/rules syntax, checking all markdown links/anchors, and blocking `/home/<user>` or raw secret leaks. Outside: running domain Python unit tests (`pytest`).
- **Inputs:** Repository root directory.
- **Outputs:** Exit `0` (`PASS`) + counts summary, or exit `1` + `stderr` error list.
- **Preconditions:** Python `3.13+` and `bash` available.
- **Postconditions:** Zero files modified.
- **Dependencies:** Python stdlib + `bash -n`.
- **Interfaces:** CLI + Python `validate_repo(repo_root)`.
- **State Ownership:** Stateless.
- **Error Conditions:** Missing managed file, duplicate Layer 1/Layer 2 skill, broken link/anchor, personal `/home/<user>` leak, or timestamp in `home/AGENTS.md` -> exit `1`.
- **Recovery Behavior:** Fix each reported violation and re-run until exit `0`.
- **Security Boundaries:** Blocks accidental publication of personal paths or credential strings in docs and configs.
- **Validation Criteria:** `tests/test_validate_workflow.py` and GitHub Actions CI (`ci.yml`).

---

## 10. `domain-templates`

- **Name:** `domain-templates` (`templates/agentic-swe/`, `templates/ai-agent-arch/`, `templates/crisp-dm-ds/`, `templates/effort-sweep/`).
- **Responsibility:** Provides runnable domain verification templates: 4-pattern multi-turn/multi-agent `pytest` evals (`eval_4layer_template.py`), SQLite fact schema (`schema_facts.sql`), CRISP-DM DuckDB/Polars lazy pipeline with dynamic lineage card, semantic dedup, and `ComputeBudgetGuard` (`data_contract_and_gates.py`), plus SWE contract/handoff/effort-sweep templates.
- **Scope:** Inside: reusable domain patterns verified by automated tests. Outside: project-specific business logic.
- **Inputs:** Sample CSV/JSON/SQLite test fixtures or project data paths.
- **Outputs:** `pytest` eval results, Parquet outputs, updated `DATA_SEMANTIC_LINEAGE_CARD.md`, and budget-violation exceptions (`ComputeBudgetExceededError`).
- **Preconditions:** Layer 1 `agentPython` (`pytest`, `duckdb`, `polars`, `hypothesis`).
- **Postconditions:** Deterministic contract checks fail closed on temporal leakage, stale SHA256 cache, or exceeded compute budget.
- **Dependencies:** `pytest`, `duckdb`, `polars`, Python stdlib.
- **Interfaces:** Python modules and Markdown templates.
- **State Ownership:** Writes only to caller-supplied paths.
- **Error Conditions:** Temporal leakage (`event_ts > cutoff_ts`), stale SHA256 manifest, or budget exceedance raise explicit exceptions.
- **Recovery Behavior:** Fix upstream data cutoff, invalidate stale cache, or raise explicit budget ceiling after review.
- **Security Boundaries:** Runs offline inside `run-bwrap.sh` (`MemoryMax=4G`).
- **Validation Criteria:** `pytest -q templates/ai-agent-arch/eval_4layer_template.py`, `tests/test_gates_and_ops.py`, and `H4` benchmark.

---

**Next Document:** [Validation and Engineering Assurance](04-VALIDATION-AND-ASSURANCE.md)
