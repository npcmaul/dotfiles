# End-to-End Engineering Workflow

This document specifies the complete engineering workflow in chronological order from host preparation to verified delivery.
The workflow contains nine sequential stages (`W0` through `W8`).
Each stage has distinct entry conditions, inputs, responsible actors, validation methods, and failure recovery paths.

```mermaid
flowchart TD
    W0["W0: Global Platform Provisioning"] --> W1["W1: Project Environment Initialization"]
    W1 --> W2["W2: Intent Capture & Grilling"]
    W2 --> W3["W3: Architecture Planning & Worktree Setup"]
    W3 --> W4["W4: Guarded Implementation"]
    W4 --> W5["W5: Inner-Loop Deterministic Verification"]
    W5 -->|FAIL retries < 3| W4
    W5 -->|CIRCUIT_OPEN retries == 3| ESC["Human Escalation"]
    W5 -->|PASS| W6["W6: Independent Fresh-Context Review"]
    W6 -->|Blocking Findings| W4
    W6 -->|Approve| W7["W7: Telemetry Audit & Context Handoff"]
    W7 --> W8["W8: Publication Hygiene & Delivery"]
```

---

## Stage W0 — Global Platform Provisioning

1. **Stage Identifier and Name:** `W0` — Global Platform Provisioning.
2. **Objective:** Provision Layer 1 universal binaries, `5` global skills, shared guards, OS sandbox scripts, and harness hooks declaratively in user-space.
3. **Entry Conditions:** Linux `x86_64` host with Nix Flakes, Home Manager, `bwrap`, `git`, and active `systemd --user`.
4. **Input:** Repository checkout (`flake.nix`, `flake.lock`, `home.nix`, `home/`, `vendor/`).
5. **Responsible Actor or Component:** Human Engineer invoking Nix Home Manager (`home-manager switch --impure -b hm-backup --flake .#default`).
6. **Ordered Operations:**
   1. Run `python3 scripts/validate_workflow.py` and `nix flake check --no-build`.
   2. Execute `home-manager switch --impure -b hm-backup --flake .#default`.
   3. Open one interactive `codex` session if `~/.codex/hooks.json` changed and approve the startup hooks review prompt.
7. **Decision Points:** If `nix flake check` or `validate_workflow.py` fails, halt provisioning before switching generations.
8. **Information Exchanged:** Declarative Nix store symlinks written to `~/.nix-profile/bin/`, `~/.agents/skills/`, `~/.config/agent-workflow/`, `~/.gemini/`, and `~/.codex/`.
9. **Output:** Active Home Manager generation with wired `PreToolUse` and `Stop` hooks for both `agy` and `codex`.
10. **Exit Conditions:** All global binaries resolve from `~/.nix-profile/bin/`, `~/.agents/skills/` exposes exactly `5` managed universal skills, and Codex runtime probe blocks `ALLOW_GUARD_CHANGE=1 echo test` with exit `2`.
11. **Validation Method:** Execute `OP-01` verification commands in [Operational Procedures](05-OPERATIONAL-PROCEDURES.md#op-01--initial-global-platform-preparation).
12. **Failure and Recovery Behavior:** If activation breaks user config, roll back immediately with `home-manager generations` and `<previous-generation>/activate`.
13. **Next Stage:** `W1` — Project Environment Initialization.

---

## Stage W1 — Project Environment Initialization

1. **Stage Identifier and Name:** `W1` — Project Environment Initialization.
2. **Objective:** Isolate Layer 2 project capabilities for one target domain (`swe` / `agentic-swe`, `agent` / `ai-agent-engineering`, or `ds` / `data-science`).
3. **Entry Conditions:** `W0` complete; target Git repository path exists.
4. **Input:** Target project directory, domain identifier (`swe` | `agent` | `ds` or canonical profile name), optional `--with-web` or `--ui-skill` flags (`swe` / `agentic-swe` only).
5. **Responsible Actor or Component:** Human Engineer or Primary Builder invoking `agent_env.py` (`~/.local/bin/agent_env.py` or `~/.config/agent-workflow/ops/agent_env.py`).
6. **Ordered Operations:**
   1. Execute `agent_env.py init --project <dir> --domain <domain>` (short aliases `swe`, `agent`, `ds` normalize to `agentic-swe`, `ai-agent-engineering`, `data-science`).
   2. Verify isolation with `agent_env.py verify-isolation --project <dir>`.
   3. Source `<dir>/.agent-env/activate.sh` in the active terminal shell (and in any newly spawned `tmux` / `tdl` agent or terminal panes).
   4. For multi-subrepo products (e.g., `<product>/software/` and `<product>/agent/`), establish **Shared Product Memory** via `<product>/AGENTS.md` and add a pointer in each subrepo's `<subrepo>/AGENTS.md` to read `../AGENTS.md` (separate `.git` roots stop automatic parent `AGENTS.md` traversal).
7. **Decision Points:** `agent_env.py` rejects forbidden tools/skills, global skill duplicates, conflict-group collisions (`frontend-design` XOR `design-taste-frontend`), and skills failing pre-install security audits (exit `2`).
8. **Information Exchanged:** `profiles/skill_policy.json` and `profiles/<domain>/profile.json` materialize `.agent-env.json`, `.agent-env/skill-lock.json`, `.agent-env/bin/`, `.agent-env/activate.sh`, `.agents/skills/`, `.gemini/config/skills.json`, `.codex/hooks.json`, and `.verify-gate.json`.
9. **Output:** Isolated Layer 2 Project Environment with SHA256 skill provenance lockfile.
10. **Exit Conditions:** `agent_env.py verify-isolation` returns exit `0`.
11. **Validation Method:** Confirm `verify-isolation` exits `0` and forbidden tools return exit `2` in the activated shell.
12. **Failure and Recovery Behavior:** Fix invalid domain flags or remove conflicting/unsafe skill inputs; re-run `agent_env.py init`.
13. **Next Stage:** `W2` — Intent Capture and Grilling.

---

## Stage W2 — Intent Capture and Grilling

1. **Stage Identifier and Name:** `W2` — Intent Capture and Grilling.
2. **Objective:** Eliminate requirement ambiguity, hidden assumptions, and scope drift before editing code.
3. **Entry Conditions:** `W1` complete; human supplies a task objective.
4. **Input:** User task request, existing repository docs, and `DECISION_LOG.md`.
5. **Responsible Actor or Component:** Human Engineer and Primary Builder (`agy`) loading Layer 1 `grilling` skill (`vendor/mattpocock/global/grilling/SKILL.md`).
6. **Ordered Operations:**
   1. Inspect bounded repository structure via `fd` and `rg` (CLI-first, never dump unbounded files).
   2. Ask targeted design-decision questions one branch at a time until shared understanding is reached.
   3. Record explicit scope boundaries, acceptance criteria, and non-goals.
7. **Decision Points:** Proceed only when all blocking ambiguities and risk boundaries (destructive ops, network needs, schema changes) are explicitly resolved by the human.
8. **Information Exchanged:** Structured Q&A decisions and agreed acceptance criteria.
9. **Output:** Explicit task contract (inline agreement or `PLAN_CONTRACT.md` using `templates/agentic-swe/PLAN_CONTRACT.md`).
10. **Exit Conditions:** Human confirms requirements and constraints; zero unresolved blocking questions remain.
11. **Validation Method:** Human confirmation of scope and verifiable acceptance checks.
12. **Failure and Recovery Behavior:** If requirements contradict repository constraints or security rules, escalate conflict to human and revise scope before planning.
13. **Next Stage:** `W3` — Architecture Planning and Worktree Setup.

---

## Stage W3 — Architecture Planning and Worktree Setup

1. **Stage Identifier and Name:** `W3` — Architecture Planning and Worktree Setup.
2. **Objective:** Break the approved contract into testable increments inside an isolated Git branch or worktree.
3. **Entry Conditions:** `W2` contract agreed; clean Git working tree or explicit checkpoint commit.
4. **Input:** Approved task contract and Layer 2 planning skills (`writing-plans`, `using-git-worktrees`, `domain-modeling`, or `improve-codebase-architecture`).
5. **Responsible Actor or Component:** Primary Builder (`agy`).
6. **Ordered Operations:**
   1. Create an isolated feature branch or `git worktree add` directory so `master`/`main` stays untouched.
   2. Define ordered implementation tasks, affected files, and failing-first test cases.
   3. Confirm `.verify-gate.json` contains deterministic test, lint, and type-check commands.
7. **Decision Points:** If changes affect protected system paths or require external dependencies, request explicit human approval before writing code.
8. **Information Exchanged:** Ordered task plan, target branch/worktree path, and test matrix.
9. **Output:** Active feature branch/worktree and concrete execution plan.
10. **Exit Conditions:** Branch/worktree exists, baseline tests pass, and `.verify-gate.json` is non-empty.
11. **Validation Method:** `git status -sb` shows clean branch/worktree; baseline `verify_gate.py --harness cli --cwd .` returns exit `0`.
12. **Failure and Recovery Behavior:** If baseline checks fail before new edits, switch to `systematic-debugging` to isolate pre-existing defects before layering new changes.
13. **Next Stage:** `W4` — Guarded Implementation.

---

## Stage W4 — Guarded Implementation

1. **Stage Identifier and Name:** `W4` — Guarded Implementation.
2. **Objective:** Implement the planned changes and automated tests while every tool invocation is gated by `PreToolUse` policies and OS sandboxing.
3. **Entry Conditions:** `W3` branch/worktree ready.
4. **Input:** Execution plan, Layer 1 `test-driven-development` and `systematic-debugging` skills, and domain templates (`templates/`).
5. **Responsible Actor or Component:** Primary Builder (`agy`) guarded by `agent_policy_guard.py` (`PreToolUse`) and `run-bwrap.sh`.
6. **Ordered Operations:**
   1. Write failing automated tests (unit, property-based `hypothesis`, 4-pattern agent eval, or CRISP-DM data contract).
   2. Implement minimal code changes to satisfy the tests.
   3. In `agentic-swe` or `ai-agent-engineering`, generate reviewable HTML artifacts with `lavish-axi` when visual review clarifies diffs, diagrams, or reports.
   4. In `data-science`, run streaming Polars (`scan_csv` -> `sink_parquet`) and DuckDB (`memory_limit='4GB'`) pipelines inside `run-bwrap.sh` and generate `DATA_SEMANTIC_LINEAGE_CARD.md`.
7. **Decision Points:** On every tool call, `agent_policy_guard.py` allows or denies execution based on destructive Git/OS rules, secret path protection, protected guard files, and `.agent-env.json` domain `forbidden_tools`.
8. **Information Exchanged:** Harness tool JSON payloads on stdin -> `agent_policy_guard.py` allow/deny JSON (`agy`) or exit `2` + stderr (`codex`).
9. **Output:** Modified source files, new automated tests, and domain artifacts in the working tree.
10. **Exit Conditions:** Planned code and tests are written without policy violations.
11. **Validation Method:** Zero `PreToolUse` denials remaining; `git diff --stat` matches planned scope.
12. **Failure and Recovery Behavior:** If `PreToolUse` denies an action, do not attempt bypasses (`ALLOW_GUARD_CHANGE=1` is blocked). Revise the approach within policy bounds or escalate to the human.
13. **Next Stage:** `W5` — Inner-Loop Deterministic Verification.

---

## Stage W5 — Inner-Loop Deterministic Verification

1. **Stage Identifier and Name:** `W5` — Inner-Loop Deterministic Verification.
2. **Objective:** Prove code correctness, zero test/guard tampering, and bounded resource usage before declaring work ready for review.
3. **Entry Conditions:** `W4` edits complete; triggered explicitly (`verification-before-completion`) and automatically on turn end (`Stop` hook).
4. **Input:** Working tree, `.verify-gate.json`, `.agent-env.json`, and `retries.json`.
5. **Responsible Actor or Component:** `verify_gate.py` orchestrating `anti_cheat_hook.py`, `run-bwrap.sh`, `retry_breaker.py`, and `agent_ops_db.py`.
6. **Ordered Operations:**
   1. Run `anti_cheat_hook.py --working-tree` across `git diff --no-prefix HEAD` to detect deleted tests, skip markers, tautologies, net assertion drops, or guard tampering.
   2. Load `.verify-gate.json` fail-closed (reject empty `commands: []` or invalid JSON).
   3. Execute each configured command (`git diff --check`, `ruff check`, `mypy`, `pytest`, `validate_workflow.py`) inside `run-bwrap.sh` (`MemoryMax=4G`, `--unshare-net`, `--clearenv`) when `"sandbox": true`.
   4. Update `retry_breaker.py` state (`PASS` resets counter; `FAIL` increments counter up to `MAX_RETRIES=3`).
   5. Record gate outcome in `telemetry.sqlite3` (`telemetry_source='gate_only'`, `NULL` tokens).
7. **Decision Points:**
   - All checks pass -> exit `0` (`PASS`), advance to `W6`.
   - Any check fails and `failures < 3` -> emit `VERIFY_GATE_FAILED` (exit `2` or `agy-stop` `continue`), loop back to `W4`.
   - Same gate fails `3` consecutive times -> transition to `CIRCUIT_OPEN`, halt autonomous retries, and escalate to human.
8. **Information Exchanged:** Check commands -> sandboxed stdout/stderr/exit codes -> `retries.json` & `telemetry.sqlite3` rows -> harness stop verdict.
9. **Output:** Verified clean working tree with fresh `PASS` output captured verbatim.
10. **Exit Conditions:** `anti_cheat_hook.py` exits `0`, all `.verify-gate.json` commands exit `0`, and `retry_breaker.py` records `PASS`.
11. **Validation Method:** Fresh execution of `verify_gate.py --harness cli --cwd . --log-telemetry` returning exit `0` after the final edit.
12. **Failure and Recovery Behavior:** Read raw failure trace, apply `systematic-debugging` in `W4`, and re-run `W5`. On `CIRCUIT_OPEN`, stop looping and report raw error evidence to human.
13. **Next Stage:** `W6` — Independent Fresh-Context Review.

---

## Stage W6 — Independent Fresh-Context Review

1. **Stage Identifier and Name:** `W6` — Independent Fresh-Context Review.
2. **Objective:** Detect semantic bugs, edge-case defects, security flaws, and scope leakage using a fresh, read-only validator separated from the builder.
3. **Entry Conditions:** `W5` returned `PASS`; changes are committed or cleanly diffable against the base branch.
4. **Input:** `git diff <base>..HEAD` (or working-tree diff) and review criteria (`templates/agentic-swe/FRESH_REVIEW_HANDOFF.md`).
5. **Responsible Actor or Component:** **Independent Validator** (`codex exec --ephemeral -s read-only`) guarded by `~/.codex/rules/default.rules` and `~/.codex/hooks.json`.
6. **Ordered Operations:**
   1. Run `codex exec --ephemeral -s read-only -C <repo>` with the bounded diff and explicit audit checklist (privacy leaks, edge cases, contract violations, security regressions).
   2. Inspect returned structured findings (`APPROVE` or `REJECT` with file/line citations).
   3. If blocking findings exist, return to `W4` to fix root causes and re-run `W5`.
7. **Decision Points:** Approve only when zero unresolved high/medium correctness or security defects remain. Retain uncertain security findings as `UNRESOLVED` for human decision.
8. **Information Exchanged:** Diff + audit prompt -> fresh-context Codex session -> structured review verdict + token usage JSON.
9. **Output:** Independent review verdict with cited findings or clean approval.
10. **Exit Conditions:** Zero open blocking findings; all fixes re-verified through `W5`.
11. **Validation Method:** Captured verbatim output of `codex exec -s read-only` (or documented human review if external Codex quota is unavailable).
12. **Failure and Recovery Behavior:** If Codex CLI fails due to quota exhaustion or network outage, record status honestly as `BLOCKED` and fall back to human code review rather than fabricating approval.
13. **Next Stage:** `W7` — Telemetry Audit and Context Handoff.

---

## Stage W7 — Telemetry Audit and Context Handoff

1. **Stage Identifier and Name:** `W7` — Telemetry Audit and Context Handoff.
2. **Objective:** Prevent context rot (`> 150k` tokens), preserve durable state across session resets, and record honest empirical cost telemetry.
3. **Entry Conditions:** `W6` approved (or session approaching `150k–200k` context tokens mid-task).
4. **Input:** Local harness transcripts, `telemetry.sqlite3`, `retries.json`, and active task state.
5. **Responsible Actor or Component:** Primary Builder (`agy`) or Human Engineer using `agentsview`, `agent_ops_db.py`, and Layer 1 `handoff` skill.
6. **Ordered Operations:**
   1. Sync and inspect session token/cost metrics via `agentsview source sync`, `agentsview report stats --since 7d --json`, and `agentsview report usage daily --since 7d --json`.
   2. If context approaches `150k` tokens or work spans multiple sessions, write `STATE_OFFLOAD.md` (`templates/agentic-swe/STATE_OFFLOAD.md`) or run `/handoff` before resetting context.
   3. Inspect `agent_ops_db.py summary` for retry spikes or gate regressions.
7. **Decision Points:** If peak session context exceeds `150,000` tokens, trigger context handoff before starting the next task.
8. **Information Exchanged:** Local transcript JSONL -> `agentsview` SQLite index -> structured token/cost/peak-context metrics.
9. **Output:** Updated telemetry summary and optional `STATE_OFFLOAD.md` / handoff prompt.
10. **Exit Conditions:** Session telemetry synced; durable state offloaded if continuing in a new session.
11. **Validation Method:** `agentsview report usage daily --since 1d --json` returns exit `0` with non-zero real token/cost data.
12. **Failure and Recovery Behavior:** If `agentsview` reports stale sessions, re-run `agentsview source sync`. Never invent synthetic token estimates.
13. **Next Stage:** `W8` — Publication Hygiene and Delivery.

---

## Stage W8 — Publication Hygiene and Delivery

1. **Stage Identifier and Name:** `W8` — Publication Hygiene and Delivery.
2. **Objective:** Guarantee zero secret leaks, zero personal path leaks, clean Git history, and authorized-only remote publication.
3. **Entry Conditions:** `W5` (`PASS`) and `W6` (approved) complete; changes ready to commit and optionally push.
4. **Input:** Staged diff, full Git commit history, and explicit human publication authorization (required for any `git push` or visibility change).
5. **Responsible Actor or Component:** Primary Builder (`agy`) running `audit_repo_hygiene.sh` (`gitleaks`), `anti_cheat_hook.py --staged`, and `validate_workflow.py`; Human Engineer authorizing remote push.
6. **Ordered Operations:**
   1. Run `~/.config/agent-workflow/guards/audit_repo_hygiene.sh` (checks diff whitespace/conflict markers, sensitive filenames, raw secret regexes, and `gitleaks detect` across full history).
   2. Run `python3 scripts/validate_workflow.py` (verifies zero personal `/home/<user>` leaks, valid links/anchors, and schema integrity).
   3. Stage intended files (`git add <paths>`) and create a clean local commit (`anti_cheat_hook.py --staged` passes).
   4. Push to remote **only** after explicit human authorization using non-force `git push` (never `--force`, `--mirror`, or `--delete`).
7. **Decision Points:** Any `gitleaks` hit, personal path leak, or missing push authorization halts publication immediately.
8. **Information Exchanged:** Repository diff + Git history -> hygiene/secret scanners -> clean commit SHA -> authorized remote ref update.
9. **Output:** Clean local commit (and pushed remote branch when explicitly authorized).
10. **Exit Conditions:** `audit_repo_hygiene.sh` exits `0` (`0` leaks), `validate_workflow.py` exits `0`, `git status -sb` is clean, and remote push (if authorized) succeeds cleanly.
11. **Validation Method:** Capture verbatim outputs of `audit_repo_hygiene.sh`, `validate_workflow.py`, `git log -n 1`, and `git push` exit code `0`.
12. **Failure and Recovery Behavior:** If a secret or personal path is detected before push, remove it and amend/rewrite local branch before any push. If already pushed, revoke the credential immediately and follow [SECURITY.md](../SECURITY.md).
13. **Next Stage:** Workflow complete (return to `W2` for next task).

---

**Next Document:** [Architecture and Control Flow](../ARCHITECTURE.md)
