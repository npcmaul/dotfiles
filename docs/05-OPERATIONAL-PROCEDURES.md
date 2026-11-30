# Operational Procedures

This document provides ten explicit, sequential operational procedures (`OP-01` through `OP-10`) covering the full workflow lifecycle.
Every procedure uses observable commands and measurable exit criteria.

---

## OP-01 — Initial Global Platform Preparation

- **Purpose:** Provision Layer 1 tools, guards, OS sandbox, `5` global skills, and wired harness hooks via Nix Home Manager.
- **Preconditions:** Linux `x86_64` host with Nix Flakes, `home-manager`, `bwrap`, `git`, and `systemd --user` active.
- **Required Inputs:** Cloned `npcmaul/dotfiles` repository path.
- **Responsible Actor:** Human Engineer.
- **Ordered Actions:**
  1. Change into the repository root: `cd ~/Projects/github/npcmaul/dotfiles`.
  2. Validate repository structure: `python3 scripts/validate_workflow.py`.
  3. Validate Nix flake evaluation: `nix flake check --no-build`.
  4. Apply declarative Home Manager generation with backup: `home-manager switch --impure -b hm-backup --flake .#default`.
  5. Open one interactive Codex session (`codex`) and approve the startup hooks review prompt for `~/.codex/hooks.json`.
  6. Verify runtime binaries and global skill count: `which ruff mypy pytest duckdb agentsview && ls ~/.agents/skills/`.
- **Expected Output:** `validate_workflow.py` prints `PASS`; `home-manager switch` exits `0`; `~/.agents/skills/` contains exactly `5` Home Manager managed global skills (`grilling`, `handoff`, `systematic-debugging`, `test-driven-development`, `verification-before-completion`). Unmanaged host/desktop symlinks (such as Omarchy system skills under `/usr/share/omarchy/default/agents/skills/`) are host OS assets and must remain ignored and isolated from Layer 2 project environments.
- **Validation Criteria:** Exit `0` on steps 2–4; `verify_gate.py --harness codex-stop` exits `0` on clean repo; live Codex probe blocks `ALLOW_GUARD_CHANGE=1 echo test` via `PreToolUse`.
- **Failure Conditions:** Flake evaluation error, file collision without `-b hm-backup`, or Codex hook silently skipped due to unapproved trust hash.
- **Recovery Procedure:** List generations via `home-manager generations` and execute `<previous-gen-path>/activate`.
- **Next Workflow Stage:** `OP-02` (Domain Workflow Initiation).

---

## OP-02 — Domain Workflow Initiation

- **Purpose:** Create an isolated Layer 2 Project Environment for one target repository domain.
- **Preconditions:** `OP-01` complete; target directory exists and is a Git repository.
- **Required Inputs:** Project path `<DIR>` and domain `<DOMAIN>` (`swe`, `agent`, or `ds`).
- **Responsible Actor:** Human Engineer or Primary Builder.
- **Ordered Actions:**
  1. Run `agent_env.py init --project <DIR> --domain <DOMAIN>` (exposed on `PATH` via `~/.local/bin/agent_env.py`, or directly via `~/.config/agent-workflow/ops/agent_env.py`).
  2. (Optional, `swe` only) Pass `--with-web --ui-skill frontend-design` (or `design-taste-frontend`, never both).
  3. Verify isolation: `agent_env.py verify-isolation --project <DIR>`.
  4. Activate the project shell: `source <DIR>/.agent-env/activate.sh`. When launching a multi-pane `tmux` / `tdl` session per subrepo, source `<DIR>/.agent-env/activate.sh` inside each spawned agent and test/terminal pane (child `tmux split-window` shells do not inherit non-session shell exports).
  5. Confirm `.agent-env/`, `.agents/`, and `.lavish/` are listed in `<DIR>/.gitignore` so local shims and ephemeral review artifacts stay untracked.
  6. For multi-subrepo products, create product-level `<PRODUCT>/AGENTS.md` (Shared Product Memory: topology, subrepo boundaries, cross-subrepo contracts) and `<DIR>/AGENTS.md` with an explicit pointer to read `../AGENTS.md` so fresh sessions across separate `.git` boundaries inherit shared product context without sharing raw chat transcripts.
  7. On a brand-new repository with default `.verify-gate.json` (`python3 -m pytest -q`), seed at least one baseline smoke/environment test under `<DIR>/tests/` so `pytest` exits `0` instead of exit `5` (`no tests collected`) on the `Stop` hook.
- **Expected Output:** `.agent-env.json`, `.agent-env/skill-lock.json`, `.agent-env/activate.sh`, `.agents/skills/`, `.verify-gate.json`, and `.codex/hooks.json` exist; `verify-isolation` prints `PASS`.
- **Validation Criteria:** `verify-isolation` exits `0`; in `ds` and `agent`, `agent-browser --help` exits `2`; in `swe`, `agent`, and `ds`, `command -v lavish-axi` points to `<DIR>/.agent-env/bin/lavish-axi`.
- **Failure Conditions:** Policy violation exit `2` (forbidden tool, conflict-group collision, duplicate global skill, or failed skill security audit).
- **Recovery Procedure:** Remove forbidden flags or conflicting skills and re-run step 1 and step 3.
- **Next Workflow Stage:** `OP-03` (Normal Guarded Execution).

---

## OP-03 — Normal Guarded Execution

- **Purpose:** Plan and implement a feature or bugfix inside an isolated worktree under active `PreToolUse` and OS sandbox protection.
- **Preconditions:** `OP-02` complete; requirements clarified via `grilling` (`W2`).
- **Required Inputs:** Agreed task contract, target branch name, and failing test specification.
- **Responsible Actor:** Primary Builder (`agy`).
- **Ordered Actions:**
  1. Create an isolated feature branch or worktree: `git checkout -b feat/<name>` (or `git worktree add ../<name> -b feat/<name>`).
  2. Search codebase using bounded CLI commands (`fd`, `rg --max-count`, `git diff --stat`) instead of reading full unchanged files.
  3. Write failing automated tests covering new behavior and edge cases.
  4. Implement minimal production code changes.
  5. For untrusted scripts or `ds` pipelines, execute inside OS sandbox: `~/.config/agent-workflow/sandbox/run-bwrap.sh --workspace "$PWD" --mem-max 4G -- python3 <script.py>`.
  6. For `swe`, `agent`, or `ds` grilling and visual reviews, execute `lavish-axi` strictly from inside the owning Layer 2 subrepo's dedicated tmux session (`tc-software`, `tc-agent`, etc. - never from a parent/profile workspace; enforced by `PreToolUse` and the `.agent-env/bin/lavish-axi` CWD lock). Follow `lavish-workflow` + the domain intake skill (`swe-intent-intake` / `agent-intent-intake` / `ds-intent-intake`): run `lavish-axi design` + `lavish-axi playbook input` (plus matching playbooks), place outcome-first selectable options at the bottom `<section id="grilling-frontier">`, refine the living `.lavish/<artifact>.html` in-place (never append sequential dumps) with `data-lavish-revisions` on `r2+`, validate via `lavish-lint --mode grilling .lavish/<artifact>.html` (add `--revision` on `r2+`), open with `lavish-axi .lavish/<artifact>.html`, and run `lavish-axi poll .lavish/<artifact>.html` (auto-tagged with the active tmux session `--owner`) until `Frontier = 0` (`Send & End`). Keep `LAVISH_AXI_HOST=127.0.0.1` by default and never call `lavish-axi share` without explicit approval.
- **Expected Output:** Minimal, scoped working-tree diff passing tests with zero `PreToolUse` denials.
- **Validation Criteria:** `git diff --stat` matches planned files; sandboxed commands exit `0` without touching host secrets.
- **Failure Conditions:** `PreToolUse` deny decision, test failure, or sandbox OOM (`SIGKILL` at `4 GiB`).
- **Recovery Procedure:** Revise offending command/code within policy bounds; for memory spikes, switch to streaming Polars `sink_parquet` / DuckDB `memory_limit='4GB'`.
- **Next Workflow Stage:** `OP-05` (Deterministic Validation).

---

## OP-04 — Independent Validator Delegation

- **Purpose:** Execute an adversarial fresh-context code review without exposing mutable files or builder conversation bias.
- **Preconditions:** `OP-05` deterministic verification returned `PASS`; changes are diffable against base branch.
- **Required Inputs:** Repository path `<DIR>`, base ref (`master` or `main`), and review checklist (`templates/swe/FRESH_REVIEW_HANDOFF.md`).
- **Responsible Actor:** Primary Builder or Human Engineer delegating to **Independent Validator** (`codex exec --ephemeral -s read-only`).
- **Ordered Actions:**
  1. Generate a bounded diff: `git -C <DIR> diff <base>..HEAD > /tmp/review.diff`.
  2. Invoke fresh-context read-only Codex review:
     ```bash
     codex exec --ephemeral --json -C <DIR> -s read-only - <<'EOF'
     Audit git diff <base>..HEAD for: (1) correctness edge cases, (2) security or secret/path leaks,
     (3) test/guard regressions. Return JSON: {"verdict": "APPROVE|REJECT", "findings": [...]}.
     EOF
     ```
  3. Read all returned findings verbatim.
  4. If verdict is `REJECT`, return to `OP-03` to fix root causes and re-run `OP-05`.
- **Expected Output:** Structured JSON review verdict with file/line citations and zero workspace mutations.
- **Validation Criteria:** Verdict is `APPROVE` with zero unresolved high/medium correctness or security defects.
- **Failure Conditions:** Codex CLI quota exhaustion, network failure, or blocking review findings.
- **Recovery Procedure:** On findings, fix root causes and re-verify (`OP-05`). On Codex API/quota outage, record `BLOCKED` honestly and perform human diff review (`git diff <base>..HEAD`).
- **Next Workflow Stage:** `OP-08` (Telemetry & Hygiene) or `W8` delivery.

---

## OP-05 — Deterministic Validation

- **Purpose:** Run the full anti-cheat, linter, type-check, and test gate after the final edit.
- **Preconditions:** Edits complete in `<DIR>`; `.verify-gate.json` exists and has non-empty `commands`.
- **Required Inputs:** Project path `<DIR>` and task identifier `<TASK_ID>`.
- **Responsible Actor:** Primary Builder (`agy`) or Stop hook (`verify_gate.py`).
- **Ordered Actions:**
  1. Execute fresh verification:
     ```bash
     ~/.config/agent-workflow/guards/verify_gate.py \
       --harness cli --cwd <DIR> --task-id <TASK_ID> --log-telemetry
     ```
  2. Confirm `anti_cheat_hook.py --working-tree` passed before `.verify-gate.json` commands ran.
  3. Capture verbatim command output and exit code (`0`).
- **Expected Output:** JSON summary `{"passed": true, ...}` on stdout and exit code `0`.
- **Validation Criteria:** Exit `0` after the **final** edit (stale pre-edit runs do not count).
- **Failure Conditions:** Exit code `2` (`VERIFY_GATE_FAILED` or `ANTI_CHEAT_HOOK_BLOCKED`).
- **Recovery Procedure:** Follow `OP-06` (Failure Handling & Circuit-Breaker Escalation).
- **Next Workflow Stage:** `OP-04` (Independent Validator Delegation).

---

## OP-06 — Failure Handling and Circuit-Breaker Escalation

- **Purpose:** Diagnose gate failures systematically and prevent infinite retry loops.
- **Preconditions:** `OP-05` returned exit code `2` or `agy-stop` returned `continue`.
- **Required Inputs:** Failing command output tail and `~/.local/state/agent-workflow/retries.json`.
- **Responsible Actor:** Primary Builder (`agy`); Human Engineer on `CIRCUIT_OPEN`.
- **Ordered Actions:**
  1. Inspect breaker status: `~/.config/agent-workflow/guards/retry_breaker.py status --task <TASK_ID> --gate <GATE>`.
  2. If `failures < 3` (`RETRY_ALLOWED`), load `systematic-debugging`, reproduce the root cause, fix the implementation (never delete or skip tests), and re-run `OP-05`.
  3. If `failures >= 3` (`CIRCUIT_OPEN`), stop autonomous edits immediately.
  4. Report raw error output, failing command, attempted hypotheses, and current `git diff --stat` to the Human Engineer.
- **Expected Output:** Either a genuine root-cause fix passing `OP-05` (`failures` reset to `0`) or a clean escalation report at attempt `3`.
- **Validation Criteria:** Zero anti-cheat violations; zero autonomous attempts past `failures == 3`.
- **Failure Conditions:** Attempting to pass `ALLOW_GUARD_CHANGE=1`, weaken assertions, or empty `.verify-gate.json` (all deterministically blocked with exit `2`).
- **Recovery Procedure:** After human resolves the underlying blocker, run `OP-05` (which resets counter on `PASS`) or explicitly run `retry_breaker.py reset --task <TASK_ID> --gate <GATE>`.
- **Next Workflow Stage:** `OP-05` (re-validation) or `OP-07` (Rollback Recovery).

---

## OP-07 — State and Rollback Recovery

- **Purpose:** Recover cleanly from failed migrations, bad Home Manager activations, or mid-task context exhaustion.
- **Preconditions:** Unwanted local mutation, broken generation, or context exceeding `150k` tokens.
- **Required Inputs:** Target recovery scope (Git branch, Home Manager generation, or session handoff).
- **Responsible Actor:** Human Engineer (for destructive Git/generation rollback) or Primary Builder (for non-destructive context handoff).
- **Ordered Actions:**
  1. **Context Recovery (`> 150k` tokens):** Write current state, verified facts, and exact next command to `STATE_OFFLOAD.md`, commit or save cleanly, and start a fresh session.
  2. **Home Manager Rollback:** Run `home-manager generations`, identify the last working generation path, and execute `<gen-path>/activate`.
  3. **Git Checkpoint Recovery (Human Only):** Verify backup tag or commit (`git log --oneline -n 10`), create a recovery branch (`git checkout -b rescue/<date> <good-sha>`), and never run `git reset --hard` without human execution.
- **Expected Output:** Restored working user-space generation or clean fresh-context session with zero lost state.
- **Validation Criteria:** `home-manager switch` / generation activation exits `0`; `validate_workflow.py` exits `0`.
- **Failure Conditions:** Missing backup tag or unlogged in-flight edits.
- **Recovery Procedure:** Inspect `.hm-backup` files created by `-b hm-backup` and Git reflog (`git reflog -n 20`).
- **Next Workflow Stage:** `OP-05` (re-verify restored state).

---

## OP-08 — Telemetry, Hygiene, and Maintenance

- **Purpose:** Measure real session token/cost usage, audit publication hygiene, and keep storage/caches clean.
- **Preconditions:** Active Layer 1 installation (`agentsview`, `gitleaks`, `storage-hygiene.sh`).
- **Required Inputs:** Target repository path and lookback window (default `7d`).
- **Responsible Actor:** Human Engineer or Primary Builder.
- **Ordered Actions:**
  1. Sync transcripts and query usage:
     ```bash
     agentsview source sync
     agentsview report stats --since 7d --json
     agentsview report usage daily --since 7d --json
     ```
  2. Inspect local gate ledger: `~/.config/agent-workflow/ops/agent_ops_db.py summary`.
  3. Run full publication hygiene audit before any commit or push: `~/.config/agent-workflow/guards/audit_repo_hygiene.sh`.
  4. Periodically inspect disk caches without deleting active work: `~/.config/agent-workflow/sandbox/storage-hygiene.sh --dry-run`.
- **Expected Output:** Real session token/cost JSON from `agentsview`, SQLite gate pass/fail summary, and `gitleaks` `0 leaks found`.
- **Validation Criteria:** `audit_repo_hygiene.sh` exits `0`; `agentsview` reports real session counts and non-synthetic microdollar costs.
- **Failure Conditions:** `gitleaks` secret hit, personal path leak in `validate_workflow.py`, or stale `agentsview` index.
- **Recovery Procedure:** Remove leaked file/string before pushing; re-run `agentsview source sync` if recent sessions are missing.
- **Next Workflow Stage:** Authorized delivery (`git commit` and human-authorized `git push`).

---

## OP-09 — Safe Platform Extension

- **Purpose:** Add a new tool, skill, or guard rule without introducing cross-domain pollution or regressions.
- **Preconditions:** Extension satisfies Layer 1 vs Layer 2 placement criteria in [Architectural Evolution](06-ARCHITECTURAL-EVOLUTION.md).
- **Required Inputs:** Upstream repository URL, pinned commit/version/SHA256, MIT/compatible license, and target domain.
- **Responsible Actor:** Primary Builder (`agy`) with Human Engineer approval for Layer 1 additions.
- **Ordered Actions:**
  1. Audit upstream source (`LICENSE`, `< 500` lines `SKILL.md`, zero blocked security patterns).
  2. Place cross-domain primitives in `home.nix` (pinned SHA256) or domain capabilities in `vendor/` + `profiles/<domain>/profile.json` + `vendor/PROVENANCE.json`.
  3. Add regression tests in `tests/` and update `scripts/validate_workflow.py` expectations.
  4. Record an ADR entry in `docs/decisions/DECISION_LOG.md` and update [Appendix A](appendices/APPENDICES.md#appendix-a--source-and-reference-registry).
  5. Run full validation (`OP-05`, `nix flake check --no-build`, `audit_repo_hygiene.sh`).
  6. Run a live benchmark comparing overhead against baseline before finalizing (rollback if overhead exceeds `+30%` without raising acceptance).
- **Expected Output:** Extension passes all automated tests, `validate_workflow.py`, and empirical overhead criteria.
- **Validation Criteria:** `0` duplicate skills, `0` cross-domain leaks, `pytest` `100%` pass, `nix flake check` pass.
- **Failure Conditions:** Overhead guardrail breach (`> +30%`), conflict-group clash, or security audit failure.
- **Recovery Procedure:** Revert the extension commit, record a `REJECTED` decision in `DECISION_LOG.md`, and re-apply `home-manager switch`.
- **Next Workflow Stage:** `OP-04` (Independent Review) -> `OP-08` (Delivery).

---

## OP-10 — Runtime Troubleshooting

- **Purpose:** Diagnose and fix common runtime failures in hooks, sandboxes, or Python virtual environments.
- **Preconditions:** Observed hook failure, unexpected exit code, or sandbox error.
- **Required Inputs:** Raw error message and failing command.
- **Responsible Actor:** Human Engineer or Primary Builder.
- **Ordered Actions:**
  1. **Codex `PreToolUse` did not block:** Check `~/.codex/config.toml` `[hooks.state]` for matching `trusted_hash`; run interactive `codex` to approve changed hooks; confirm `agent_policy_guard.py --harness codex` writes blocking reason to `stderr` on exit `2`.
  2. **`verify_gate.py` `ModuleNotFoundError: anti_cheat_hook`:** Verify `verify_gate.py` uses `os.path.abspath(__file__)` (not `.resolve()`) so Home Manager Nix symlinks keep sibling directory `~/.config/agent-workflow/guards/` in `sys.path`.
  3. **`git diff --check` fails inside `run-bwrap.sh` in a worktree:** Confirm `run-bwrap.sh` binds `git rev-parse --git-common-dir` and `--git-dir` read-only (`--ro-bind`).
  4. **False-positive `pytest` import errors in external Python repo:** Create local `.venv` so `verify_gate.py` `_detect_fallback_test_cmd` automatically selects `.venv/bin/python`, or commit an explicit `.verify-gate.json`.
  5. **`ds` Polars/DuckDB `ModuleNotFoundError: pyarrow`:** Replace `df.to_arrow()` with streaming `filtered.sink_parquet(staged_path)` and DuckDB `read_parquet(staged_path)`.
- **Expected Output:** Root cause isolated and verified with a fresh passing run.
- **Validation Criteria:** Re-running the failing command exits `0` (or expected blocking exit `2` for policy probes).
- **Failure Conditions:** Issue persists after `3` diagnostic iterations.
- **Recovery Procedure:** Halt edits, capture full trace logs, and escalate to Human Engineer.
- **Next Workflow Stage:** `OP-05` (Deterministic Validation).

---

**Next Document:** [Architectural Evolution](06-ARCHITECTURAL-EVOLUTION.md)
