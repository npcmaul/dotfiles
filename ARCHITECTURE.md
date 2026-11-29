# System Architecture and Control Flow

This document decomposes the engineering workflow platform across five structural levels (Section D) and defines its runtime execution and control flow (Section F).
Every architectural unit described here corresponds to executable code in this repository.
Exact unit interface contracts live in [docs/03-COMPONENT-CONTRACTS.md](docs/03-COMPONENT-CONTRACTS.md).

---

## Part 1 — Five-Level Architectural Decomposition

### Level 1 — System

- **System Name:** Two-Layer Agentic Engineering Workflow Platform.
- **System Boundary:** User-space Linux (`x86_64`) workstation configuration, two active AI coding harnesses (`agy` and `codex`), deterministic pre-execution and stop hooks, OS namespace/cgroup sandboxing, isolated Layer 2 project environments, domain templates, and local telemetry.
- **Primary Responsibilities:**
  1. Provision universal verification tools and `5` lean global skills without polluting host OS directories (`/usr`, `/etc`, `/boot`).
  2. Enforce hard security, anti-cheating, domain-exclusion, and memory-ceiling boundaries deterministically.
  3. Isolate project-specific tools and skills per domain (`agentic-swe`, `ai-agent-engineering`, `data-science`).
  4. Provide verifiable gate telemetry and real session cost analytics.
- **External Interfaces:**
  - **Human Interface:** Interactive terminal, Git CLI, Nix Home Manager CLI, and `lavish-axi` HTML review pages (in permitted domains).
  - **Harness Hook Protocol:** JSON stdin/stdout + exit-code contracts for Antigravity (`~/.gemini/config/hooks.json`) and Codex CLI (`~/.codex/hooks.json` + `~/.codex/rules/default.rules`).
  - **OS Kernel Interface:** Linux user/network/PID/IPC/UTS namespaces (`bwrap`) and systemd user cgroups v2 (`systemd-run --user --scope`).
  - **External Network Boundary:** Offline by default inside `run-bwrap.sh` (`--unshare-net`); network allowed only in host harnesses for LLM APIs, `nix`, and explicitly authorized `git push`.

---

### Level 2 — Workflows

The system divides into four sequential, coupled workflows:

| Workflow ID | Name | Purpose | Boundary & Dependencies |
|---|---|---|---|
| **WF-1** | **Declarative Provisioning (`W0`)** | Builds and activates Layer 1 packages, symlinks, skills, and hooks via Nix Home Manager | Inputs: `flake.nix`, `home.nix`. Prerequisite for `WF-2`, `WF-3`, `WF-4`. |
| **WF-2** | **Domain Isolation (`W1`)** | Materializes and verifies isolated Layer 2 Project Environments | Inputs: `profiles/*.json`, `vendor/`. Prerequisite for domain-aware enforcement in `WF-3`. |
| **WF-3** | **Guarded Delivery Loop (`W2–W6`, `W8`)** | Executes requirement grilling, planning, guarded coding, deterministic verification, independent review, and hygiene checks | Depends on `WF-1` hooks/sandbox and `WF-2` `.agent-env.json` + `.verify-gate.json`. |
| **WF-4** | **Assurance & Telemetry (`W7`)** | Records honest gate metrics, syncs real session costs via `agentsview`, and runs self-benchmarks (`H1–H5`) | Reads `telemetry.sqlite3`, `retries.json`, and local harness transcripts. |

---

### Level 3 — Architectural Subsystems

| Subsystem | Workflow Owner | Responsibility | Inputs | Outputs |
|---|---|---|---|---|
| **SS-1: Provisioning & Skill Discovery** | `WF-1` | Manages Nix derivations (`agentPython`, `agentsview`), static `AGENTS.md`, `5` global skills, and harness config links | `flake.lock`, `home.nix`, `vendor/` | `~/.nix-profile/bin/`, `~/.agents/skills/`, `~/.gemini/`, `~/.codex/` |
| **SS-2: Layer 2 Environment Manager** | `WF-2` | Creates isolated project shims, lockfiles, activation scripts, and domain exclusion manifests | `profiles/*.json`, CLI flags | `.agent-env/`, `.agent-env.json`, `.agents/skills/`, `.verify-gate.json` |
| **SS-3: Pre-Execution Policy Gate** | `WF-3` | Intercepts every shell, read, and write tool call before execution across `agy` and `codex` | Harness `PreToolUse` JSON + `.agent-env.json` | `allow`/`deny` JSON (`agy`) or exit `0`/`2` + `stderr` (`codex`) |
| **SS-4: OS Containment Sandbox** | `WF-3` | Runs verification commands and untrusted scripts with stripped env, masked `.env*`, offline net, and `4G` RAM cap | Workspace path + command args | Isolated child stdout/stderr/exit code |
| **SS-5: Stop Verification & Circuit Breaker** | `WF-3` | Runs working-tree anti-cheat, `.verify-gate.json` commands, retry tracking, and fail-closed stop decisions | Working tree + `.verify-gate.json` + `retries.json` | Exit `0`/`2` + `stderr` (`codex-stop`/CLI) or `allow`/`continue` (`agy-stop`) |
| **SS-6: Publication Hygiene & Structural Assurance** | `WF-3`, `WF-4` | Validates repository integrity, zero secret/path leaks, and domain contract compliance | Repo tree + Git history | `PASS`/`FAIL` verdicts + `benchmarks/RESULTS.md` |
| **SS-7: Telemetry & Trace Analytics** | `WF-4` | Logs gate runs honestly (`NULL` tokens on `gate_only`) and queries real session usage via `agentsview` | Gate results + harness transcripts | `telemetry.sqlite3` rows + `agentsview` JSON reports |

---

### Level 4 — Encapsulated Units

Every architectural unit below owns a narrow responsibility with explicit inputs, outputs, and unit/integration tests (detailed in [docs/03-COMPONENT-CONTRACTS.md](docs/03-COMPONENT-CONTRACTS.md)):

| Unit | Subsystem | File Location | Encapsulated Responsibility |
|---|---|---|---|
| **U-01: `agent_policy_guard`** | `SS-3` | `home/guards/agent_policy_guard.py` + `policy-check.sh` | Parses shell segments, detects wrappers/substitutions/inline secret reads, protects guard configs, and enforces `.agent-env.json` `forbidden_tools` |
| **U-02: `verify_gate`** | `SS-5` | `home/guards/verify_gate.py` | Orchestrates working-tree anti-cheat, fail-closed `.verify-gate.json` execution (optional sandbox), `.venv`-aware fallback, retry tracking, and telemetry logging |
| **U-03: `anti_cheat_hook`** | `SS-5` | `home/guards/anti_cheat_hook.py` | Inspects unified Git diffs (`--staged`, `--working-tree`, `--range`) for test deletions, skips, assertion dilution, net assertion drops, and guard weakening |
| **U-04: `retry_breaker`** | `SS-5` | `home/guards/retry_breaker.py` | Tracks per-`(task, gate)` consecutive failure counts in `retries.json` and emits `CIRCUIT_OPEN` at `MAX_RETRIES=3` |
| **U-05: `run-bwrap`** | `SS-4` | `home/sandbox/run-bwrap.sh` | Constructs Bubblewrap + systemd user cgroup v2 invocation with `--clearenv`, `--unshare-net`, `.env*` `/dev/null` masking, and read-only git worktree dir mount |
| **U-06: `audit_repo_hygiene`** | `SS-6` | `home/guards/audit_repo_hygiene.sh` | Runs whitespace/conflict checks, sensitive filename checks, raw key regex checks, and full-history `gitleaks` scan |
| **U-07: `agent_env`** | `SS-2` | `home/ops/agent_env.py` | Initializes, audits, lockfiles, activates, and verifies Layer 2 project environments across `3` domains |
| **U-08: `agent_ops_db`** | `SS-7` | `home/ops/agent_ops_db.py` | Manages `telemetry.sqlite3` schema, logs gate/session runs without fake `0`-token rows, and summarizes `agentsview` daily usage |
| **U-09: `validate_workflow`** | `SS-6` | `scripts/validate_workflow.py` | Verifies two-layer skill counts (`0` duplicates), hook wiring, `AGENTS.md <= 60` lines, markdown links/anchors, and zero personal `/home/<user>` leaks |
| **U-10: `domain-templates`** | `SS-6` | `templates/{agentic-swe,ai-agent-arch,crisp-dm-ds}/` | Supplies executable 4-pattern agent evals, SQLite fact schema, and CRISP-DM DuckDB/Polars anti-leakage + `ComputeBudgetGuard` templates |

---

### Level 5 — Implementation Primitives

| Primitive Category | Concrete Mechanism | Observable System Behavior |
|---|---|---|
| **Process & Memory Containment** | `bwrap --clearenv --unshare-net --unshare-pid --tmpfs $HOME` + `systemd-run --user --scope -p MemoryMax=4G -p TasksMax=256` | Child processes cannot access `~/.ssh`, host env vars, network sockets, or >4 GiB RAM |
| **Shell Command Parsing** | Python `shlex` tokenization, wrapper unwrapping (`env`, `timeout`, `nice`, `nohup`), `$(...)`/backtick scanning, and `bash -c` recursion | Blocks obfuscated destructive commands (`env ALLOW_GUARD_CHANGE=1 ...`, `sh -c "git reset --hard"`) |
| **Dual-Harness Transport** | `agy`: JSON stdout (`allow`/`deny`/`continue`), exit `0`; `codex`: exit `2` + `stderr` blocking reason + JSON stdout | Verified live blocking in both Antigravity CLI and Codex CLI `0.172.0` |
| **Home Manager Symlink Resolution** | `os.path.abspath(__file__)` in `verify_gate.py` (preserving symlink dir `~/.config/agent-workflow/guards/`) | Sibling guard modules and `../ops`, `../sandbox` resolve reliably across separate Nix store derivations |
| **Git Worktree Read-Only Mount** | `git rev-parse --path-format=absolute --git-common-dir` / `--git-dir` mounted `--ro-bind` inside `run-bwrap.sh` | `git diff --check` works offline inside `git worktree add` directories without granting write access to parent `.git` |
| **Streaming Data Execution** | Polars `scan_csv` -> `filter` -> `sink_parquet` -> DuckDB `read_parquet` (`memory_limit='4GB'`) | Processes `60,000` rows in `0.23 s` at `17.02 MiB` Peak RSS without `pyarrow` |
| **Cryptographic Provenance** | `hashlib.sha256` directory/file hashing in `agent_env.py` and `data_contract_and_gates.py` | Detects skill tampering (`.agent-env/skill-lock.json`) and stale data caches (`cache_manifest.json`) |

---

## Part 2 — Execution and Control Flow

### 2.1 Guarded Tool Execution and Stop Verification Sequence

```mermaid
sequenceDiagram
    participant H as Human Engineer
    participant B as Primary Builder (agy)
    participant PG as Policy Guard (PreToolUse)
    participant VG as Verify Gate (Stop)
    participant AC as Anti-Cheat Hook
    participant SB as OS Sandbox (run-bwrap.sh)
    participant RB as Retry Breaker
    participant V as Independent Validator (codex)

    H->>B: Task request + W2 grilling answers
    B->>PG: Tool call JSON (shell / read / write)
    alt Policy or Domain Violation
        PG-->>B: deny / exit 2 + stderr reason
        B->>B: Revise action within policy
    else Allowed
        PG-->>B: allow / exit 0
        B->>B: Apply edit or run bounded command
    end

    B->>VG: Turn end (Stop hook payload + cwd)
    VG->>AC: git diff --no-prefix HEAD
    alt Tampering Detected
        AC-->>VG: exit 2 + violation list
        VG->>RB: record_fail(task, gate)
        RB-->>VG: RETRY_ALLOWED (1..2) or CIRCUIT_OPEN (3)
        VG-->>B: continue / block (or allow+escalate if CIRCUIT_OPEN)
    else Diff Clean
        AC-->>VG: exit 0
        VG->>SB: Execute .verify-gate.json commands (MemoryMax=4G)
        SB-->>VG: exit codes + output tails
        alt Any Command Failed
            VG->>RB: record_fail(task, gate)
            VG-->>B: VERIFY_GATE_FAILED (retry n/3)
        else All Commands Passed
            VG->>RB: record_pass(task, gate)
            VG-->>B: PASS (exit 0 / allow)
            B->>V: codex exec --ephemeral -s read-only (diff)
            V-->>H: Structured review verdict (APPROVE / REJECT)
        end
    end
```

### 2.2 Retry Breaker and Escalation State Machine

```mermaid
stateDiagram-v2
    [*] --> PASS: Gate succeeds (failures = 0)
    PASS --> RETRY_1: Failure 1 (record_fail)
    RETRY_1 --> PASS: Root cause fixed & gate passes (record_pass)
    RETRY_1 --> RETRY_2: Consecutive failure 2 (record_fail)
    RETRY_2 --> PASS: Root cause fixed & gate passes (record_pass)
    RETRY_2 --> CIRCUIT_OPEN: Consecutive failure 3 (MAX_RETRIES=3)
    CIRCUIT_OPEN --> HumanEscalation: Halt autonomous loop & emit raw evidence
    HumanEscalation --> PASS: Human resolves blocker & resets gate
```

### 2.3 Parallelism, Delegation, and Context Transfer Rules

1. **Sequential by Default (`<= 2` Concurrent Sessions):** To stay safely below the `15 GiB` RAM host ceiling, the Primary Builder executes sequentially. Parallel work is limited to independent read-only lookups or at most `2` concurrent agent/LSP sessions.
2. **Delegation Boundary:** The Primary Builder (`agy`) owns writes inside its assigned worktree. The Independent Validator (`codex exec -s read-only`) receives only the Git diff and checklist; it cannot write workspace files or share mutable conversation history.
3. **Context Transfer:** Cross-session state moves exclusively through durable files (`STATE_OFFLOAD.md`, `PLAN_CONTRACT.md`, `FRESH_REVIEW_HANDOFF.md`, `DECISION_LOG.md`, `telemetry.sqlite3`), never via hidden daemon memory.
4. **Failure Propagation:**
   - `PreToolUse` failure stops the single tool call before side effects occur.
   - `anti_cheat_hook` failure aborts `verify_gate.py` immediately before running project tests.
   - `.verify-gate.json` command failure stops at the first failing command, logs `FAIL` to `telemetry.sqlite3`, increments `retries.json`, and returns exit `2` (`codex-stop`/CLI) or `continue` (`agy-stop`).
   - `CIRCUIT_OPEN` (`failures >= 3`) returns `allow` with `CIRCUIT_OPEN` reason on `agy-stop` so the turn stops cleanly and hands raw error evidence to the human rather than looping forever.
5. **Completion Conditions:** A task is complete only when (a) `verify_gate.py` exits `0` after the final edit, (b) `codex exec -s read-only` (or human review if Codex quota is unavailable) reports zero unresolved blocking findings, and (c) `audit_repo_hygiene.sh` exits `0`.

---

**Next Document:** [Component and Interface Contracts](docs/03-COMPONENT-CONTRACTS.md)
