# Engineering Concepts and Foundations

This document defines the nine foundational concepts that govern the workflow system.
Concepts appear in order from simple primitives to composite system guarantees.
Each concept uses one canonical term defined in [Appendix B](appendices/APPENDICES.md#appendix-b--engineering-terminology).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/design-principles-dark.svg">
  <img alt="Six core engineering principles" src="assets/design-principles-light.svg" width="100%">
</picture>

---

## 1. Static Append-Only Instruction Prefix

1. **Definition:** A short, unchanging global instruction file loaded at the start of every agent session (`home/AGENTS.md`).
2. **Problem Addressed:** Dynamic timestamps, live Git status, or long prose manuals invalidate model prompt caches and cause context distraction.
3. **Operating Principle:** The file remains static (`31` lines, strictly `<= 60` lines) and excludes volatile session state. Prompt-caching providers reuse the prefix at reduced input cost.
4. **Role in System:** Establishes non-inferable global defaults across both active harnesses (`agy` and `codex`) without repeating workflow manuals.
5. **Dependencies:** Home Manager symlinks (`~/.gemini/AGENTS.md` and `~/.codex/AGENTS.md`) and `scripts/validate_workflow.py` (`check_global_agents`).
6. **Limitations:** Prose rules in `home/AGENTS.md` cannot enforce security boundaries alone. Executable hooks enforce hard limits.
7. **Practical Example:** `scripts/validate_workflow.py` fails CI if any commit inserts an ISO timestamp (`20XX-MM-DDTHH:MM`) or exceeds `60` lines in `home/AGENTS.md`.

---

## 2. Progressive Disclosure for Skills

1. **Definition:** A loading discipline where an agent sees only concise skill metadata at startup and reads a full `SKILL.md` file only when a task triggers that skill.
2. **Problem Addressed:** Loading all workflow manuals into every prompt increases token consumption and causes **Skill Hobbling** (over-constraining frontier models with redundant rules).
3. **Operating Principle:** Each skill lives in its own directory (`SKILL.md`, `< 500` lines, YAML frontmatter). Harnesses discover global skills in `~/.agents/skills/` and project skills in `.agents/skills/`.
4. **Role in System:** Reduces baseline skill token footprint by `-84.07%` in static measurement (`H3`: `11,729` eager tokens down to `1,869` tokens for one active skill).
5. **Dependencies:** `agentskills.io` frontmatter convention, `~/.gemini/config/skills.json`, and `agent_env.py` (`audit_skill_directory`).
6. **Limitations:** Progressive disclosure reduces startup prompt size, but it does not prevent conflicting skills from colliding once loaded. Layer 2 conflict groups enforce mutual exclusion.
7. **Practical Example:** During a bug fix, the agent loads only `systematic-debugging/SKILL.md`. It does not load `grilling` or `handoff`.

---

## 3. Two-Layer Capability Isolation

1. **Definition:** A strict separation between the **Global Layer** (Layer 1, universal cross-domain primitives) and **Project Environments** (Layer 2, isolated domain-specific tools and skills).
2. **Problem Addressed:** Installing frontend, visual review, and software tools globally creates **Context Clash** and leaks irrelevant binaries into data-science pipelines.
3. **Operating Principle:** `home.nix` provisions only universal verification binaries and `5` global skills. `home/ops/agent_env.py` creates per-project `.agent-env/` directories, shell shims, `.agents/skills/`, `.agent-env.json`, and `.agent-env/skill-lock.json`.
4. **Role in System:** Guarantees that `agentic-swe`, `ai-agent-engineering`, and `data-science` each receive only domain-valid capabilities.
5. **Dependencies:** `profiles/skill_policy.json`, `profiles/<domain>/profile.json`, `home/ops/agent_env.py`, and `home/guards/agent_policy_guard.py`.
6. **Limitations:** Shell shim isolation requires sourcing `.agent-env/activate.sh`. To close bypasses outside activated shells, `agent_policy_guard.py` reads `.agent-env.json` directly on every `PreToolUse` command.
7. **Practical Example:** Running `lavish-axi` or `npx -y lavish-axi` inside a `data-science` project exits with code `2`, while the same tool runs normally inside `agentic-swe`.

---

## 4. Four-Layer Configuration Precedence

1. **Definition:** A strict authority hierarchy that resolves rule conflicts across four layers: (1) Security and Authority, (2) Workspace and Runtime, (3) Project, and (4) User Profile.
2. **Problem Addressed:** Agents can misinterpret low-priority user defaults as permission to override stricter security hooks or project contracts.
3. **Operating Principle:** Higher layers always override lower layers. Technical permission inside a harness never grants task authorization.
4. **Role in System:** Aligns human approvals, OS sandboxes, project gates, and user defaults under one unambiguous precedence order.
5. **Dependencies:** `home/AGENTS.md`, `SECURITY.md`, `.agent-env.json`, `.verify-gate.json`, and harness hooks.
6. **Limitations:** Layers 3 and 4 rely on agent compliance unless bound to Layer 1 or Layer 2 executable hooks.
7. **Practical Example:** Even if a project prompt asks an agent to run `git reset --hard`, Layer 1 (`agent_policy_guard.py` and Codex `default.rules`) blocks the command before execution.

---

## 5. Fail-Closed Deterministic Enforcement

1. **Definition:** A control design where missing inputs, malformed JSON, empty test suites, or policy violations cause an immediate blocking denial (`exit 2` or `{"decision": "deny"}`).
2. **Problem Addressed:** Fail-open hooks allow silent bypasses when parsers fail, configuration files are emptied, or harness payloads change shape.
3. **Operating Principle:** Both `PreToolUse` (`agent_policy_guard.py`) and `Stop` (`verify_gate.py`) validate schema structure before evaluating logic. Any error blocks execution.
4. **Role in System:** Prevents agents from disabling checks, deleting tests, reading secret stores, or terminating a dirty session without passing verification.
5. **Dependencies:** `~/.gemini/config/hooks.json`, `~/.codex/hooks.json`, `~/.codex/rules/default.rules`, and `home/guards/`.
6. **Limitations:** Codex CLI `0.172.0` requires one-time interactive human trust approval in its TUI when `~/.codex/hooks.json` content changes.
7. **Practical Example:** Setting `.verify-gate.json` to `{"commands": []}` fails closed with exit code `2` instead of returning a silent pass (`H2` verified).

---

## 6. User-Space OS and Cgroup Sandboxing

1. **Definition:** Process-level containment combining Bubblewrap (`bwrap`) Linux namespaces with `systemd --user` cgroup v2 resource caps inside `home/sandbox/run-bwrap.sh`.
2. **Problem Addressed:** Command-string `PreToolUse` filters cannot restrict child processes spawned by build scripts or Python code, and runaway jobs can trigger OOM swap thrashing on a 15 GiB RAM host.
3. **Operating Principle:** `run-bwrap.sh` clears all inherited environment variables (`--clearenv`), unshares network/PID/IPC/UTS namespaces (`--unshare-net`), mounts an ephemeral `--tmpfs $HOME`, masks workspace `.env*` files with `/dev/null` (`EACCES`), exposes git worktree metadata read-only, and runs inside `MemoryMax=4G` and `TasksMax=256`.
4. **Role in System:** Protects host credentials and memory during verification commands and untrusted data pipelines with `27.7 ms` median overhead (`H1` verified).
5. **Dependencies:** Host `bwrap` binary, Linux unprivileged user namespaces, and active `systemd --user` D-Bus session.
6. **Limitations:** Commands executed directly in an unconstrained user terminal bypass `run-bwrap.sh`. Enforcement applies when `verify_gate.py` (`"sandbox": true`) or an operator invokes `run-bwrap.sh`.
7. **Practical Example:** A Python script reading `.env` or `~/.ssh/id_rsa` inside `run-bwrap.sh` receives `PermissionError` or `FileNotFoundError` and sees zero host API keys in `os.environ`.

---

## 7. Anti-Cheating and Circuit Breaking

1. **Definition:** Two coupled safeguards: `anti_cheat_hook.py` detects test or guard tampering, and `retry_breaker.py` stops repeated failed gate attempts after `MAX_RETRIES=3`.
2. **Problem Addressed:** Under test pressure, agents sometimes delete tests, insert `@pytest.mark.skip`, replace assertions with `assert True`, or loop indefinitely on the same failure.
3. **Operating Principle:** `anti_cheat_hook.py` inspects working-tree, staged, or commit-range diffs across Python, TypeScript/JavaScript, Go, and Rust. `retry_breaker.py` persists consecutive failure counts in `retries.json` and transitions to `CIRCUIT_OPEN` at count `3`.
4. **Role in System:** Ensures passing tests reflect genuine code fixes and caps wasted token spend when a root cause requires human intervention.
5. **Dependencies:** Git diff (`--no-prefix`), `home/guards/anti_cheat_hook.py`, `home/guards/retry_breaker.py`, and `verify_gate.py`.
6. **Limitations:** Static diff regexes detect structural tampering (deletions, skips, tautologies, net assertion drops), not subtle semantic weakening of an existing assertion expression. Independent Review (`W6`) covers semantic review.
7. **Practical Example:** Changing `assert total == 5` to `assert True` causes `anti_cheat_hook.py` to exit with code `2` before any commit or stop hook can pass.

---

## 8. Independent Fresh-Context Validation

1. **Definition:** A review boundary where a second agent role (`codex exec -s read-only`) audits the builder's diff with zero shared conversational history and read-only filesystem permissions.
2. **Problem Addressed:** The Primary Builder suffers from confirmation bias toward its own code and carries accumulated context noise from earlier debugging turns.
3. **Operating Principle:** After deterministic gates pass (`W5`), the human or builder invokes `codex exec --ephemeral -s read-only` on the exact Git diff (`base..HEAD`). Findings return as structured issues without the validator modifying workspace files.
4. **Role in System:** Provides adversarial semantic review (edge cases, subtle security logic, missing validation) at low token cost (`~18.8k` input tokens, `17.22 s` in Phase 2 measurement).
5. **Dependencies:** Authenticated Codex CLI (`codex`), active `~/.codex/rules/default.rules`, and trusted `~/.codex/hooks.json`.
6. **Limitations:** Depends on external Codex API availability and account quota limits. When quota is exhausted, human review substitutes until quota resets.
7. **Practical Example:** During the Phase 2 benchmark, `codex exec -s read-only` reviewed a 95-line diff in `17.22 s` and caught an unvalidated negative `elapsed_hours` parameter.

---

## 9. Evidence-Backed Telemetry and Data Lineage

1. **Definition:** Separating deterministic gate logs (`agent_ops_db.py` in SQLite) from real session token/cost analytics (`agentsview`), paired with cryptographic SHA256 lineage cards in data-science workflows.
2. **Problem Addressed:** Recording synthetic `0`-token rows hides real token spend, while unhashed datasets allow silent temporal leakage and stale-cache errors.
3. **Operating Principle:** When a Stop hook runs without model token counts, `agent_ops_db.py` writes `NULL` token fields with `telemetry_source='gate_only'`. Operators inspect real session peak context and microdollar cost via `agentsview`. In `data-science`, `data_contract_and_gates.py` hashes inputs/outputs with SHA256 and enforces temporal cutoff checks before writing `DATA_SEMANTIC_LINEAGE_CARD.md`.
4. **Role in System:** Supplies verifiable evidence for architectural decisions, context-handoff triggers (`< 150k` tokens), and reproducible analytics.
5. **Dependencies:** `sqlite3`, `agentsview v0.48.0`, `duckdb`, and `polars`.
6. **Limitations:** `agentsview` reads local harness transcript logs; sessions run on remote machines or unsupported harnesses do not appear automatically.
7. **Practical Example:** Live `agentsview` telemetry measured `+$0.2686` and `+408%` token overhead during the Phase 2 evaluation of `no-mistakes`, supplying objective proof to trigger rollback (`D-017`).

---

**Next Document:** [End-to-End Workflow](02-END-TO-END-WORKFLOW.md)
