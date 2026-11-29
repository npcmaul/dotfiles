# Architectural Evolution

This document defines how the workflow platform evolves safely without introducing context bloat, cross-domain leakage, or unverified complexity.

---

## 1. Architectural Constraints (Non-Negotiable Invariants)

Any future change must preserve all seven constraints below:

1. **User-Space Declarative Boundary:** Never mutate `/usr/share/omarchy`, `/etc/mise`, `/etc/systemd`, `/boot`, kernel, GPU drivers, or desktop environment configs without explicit human approval.
2. **Hardware Ceiling (`15 GiB` RAM):** Never add persistent background vector databases, heavy indexing daemons, or default workflows exceeding `2` concurrent agent/LSP sessions or `MemoryMax=4G` per sandboxed process.
3. **Two-Layer Separation:** Universal verification primitives belong in Layer 1 (`home.nix`). Domain-specific tools and skills belong strictly in Layer 2 (`profiles/` + `agent_env.py`).
4. **Zero Duplicate Skills:** No skill installed in Layer 1 (`global_skills`) may be duplicated in any Layer 2 `mandatory_skills` list.
5. **Static Prefix Budget:** `home/AGENTS.md` must stay `<= 60` lines (currently `31` lines) with zero timestamps or volatile state.
6. **Fail-Closed Enforcement:** New guards or hooks must fail closed (exit `2` / `deny`) on empty, malformed, or unexpected inputs.
7. **Empirical Overhead Guardrail:** Any new orchestration or review layer must prove live overhead `<= +30%` time/cost over `codex exec -s read-only` OR demonstrate a measured first-pass acceptance improvement; otherwise it must be rolled back (as executed in [D-017](decisions/DECISION_LOG.md#d-017--evaluate-and-rollback-no-mistakes-after-live-overhead-guardrail-breach)).

---

## 2. Official Extension Points

| Extension Point | Location | Permitted Additions | Enforcement Mechanism |
|---|---|---|---|
| **New Layer 2 Domain** | `profiles/<domain>/profile.json` + `home/ops/agent_env.py` (`DOMAINS`) | Distinct engineering discipline with clear tool/skill isolation needs | `agent_env.py verify-isolation` + `tests/test_two_layer_isolation.py` |
| **New Layer 2 Project Skill** | `vendor/<source>/` + `profiles/<domain>/profile.json` + `vendor/PROVENANCE.json` | Audited MIT/permissive `SKILL.md` (`< 500` lines, valid YAML frontmatter) | `audit_skill_directory` + SHA256 `.agent-env/skill-lock.json` |
| **New Conflict Group** | `profiles/skill_policy.json` (`conflict_groups`) | Mutually exclusive skills that cause Context Clash if co-installed | `agent_env.py add-skill` rejects second member (exit `2`) |
| **New Policy Guard Rule** | `home/guards/agent_policy_guard.py` + `home/harnesses/codex/rules/default.rules` | Deterministic command/path deny rules | `tests/test_agent_policy_guard.py` + `tests/test_property_based.py` |
| **New Language in Anti-Cheat** | `home/guards/anti_cheat_hook.py` (`TEST_FILE_RE`, `SKIP_MARKER_RE`, `ASSERT_RE`) | Additional test file patterns and skip/tautology detectors | `tests/test_gates_and_ops.py` |
| **New Harness Adapter** | `home/harnesses/<harness>/` + `home.nix` | Only if an active role is added or replaced by explicit ADR | `scripts/validate_workflow.py` + live runtime probe (`OP-01`) |

---

## 3. Replaceable Components

Because responsibilities are cleanly encapsulated behind CLI and JSON contracts, the following components can be swapped independently without rewriting the workflow:

| Component | Replacement Interface | Example Replacement |
|---|---|---|
| **Primary Builder (`agy`)** | `PreToolUse` JSON stdin/stdout + `Stop` hook JSON + `~/.agents/skills/` | Any coding agent supporting `PreToolUse`/`Stop` hooks and `agentskills.io` |
| **Independent Validator (`codex`)** | Non-interactive read-only CLI accepting a Git diff on stdin | Any read-only CLI model/harness with `--sandbox read-only` semantics |
| **Visual Artifact Editor (`lavish-axi`)** | `AGENT_VISUAL_EDITOR` env var + `.agent-env/bin/` shim | Another Layer 2 HTML/review CLI pinned in `profiles/` |
| **OS Sandbox (`run-bwrap.sh`)** | CLI contract `--workspace DIR --mem-max SIZE -- <cmd...>` | `home/sandbox/run-container.sh` (rootless Podman/Docker when enabled) |
| **Transcript Analytics (`agentsview`)** | CLI returning daily/session JSON token and cost summaries | Any local-first JSONL transcript analyzer |

---

## 4. Compatibility, Migration, and Deprecation Procedures

### 4.1 Compatibility Requirements

- Nix flake inputs (`flake.lock`) must remain pinned to explicit revisions; `nix flake check --no-build` must pass in pure evaluation mode (`username="user"`, `homeDirectory="/home/user"`).
- `agent_policy_guard.py` must maintain dual-harness compatibility (`--harness agy` JSON stdout exit `0`; `--harness codex` exit `2` + `stderr` reason + stdout JSON).
- `.agent-env.json` schema changes must increment `schema_version` and preserve backward-compatible defaults for `domain` and `forbidden_tools`.

### 4.2 Migration Procedure

1. Create a local recovery Git tag (`git tag backup/pre-<migration>-<date>`) and work on a feature branch.
2. Implement the migration in small, testable commits.
3. Prove runtime enforcement live (never rely solely on unit tests — see Phase 0 Codex runtime discovery in `D-016`).
4. Run `home-manager switch --impure -b hm-backup --flake .#default` so previous host files remain backed up.
5. Update `DECISION_LOG.md`, `vendor/PROVENANCE.json`, and `docs/appendices/APPENDICES.md`.

### 4.3 Deprecation and Pruning Procedure

1. Mark the superseded ADR as `SUPERSEDED` in `docs/decisions/DECISION_LOG.md` with a forward link to the replacing ADR (never silently delete historical ADRs).
2. Remove dead code, dead adapters, and unused vendored skills completely (zero passive/dead code policy).
3. Add a negative regression check in `scripts/validate_workflow.py` (for example, asserting rolled-back `no-mistakes` and removed duplicate skills cannot silently re-enter `home.nix`).
4. Apply `home-manager switch` so orphan symlinks are cleaned automatically from `$HOME`.

---

## 5. Mandatory Regression Gate Before Merging Any Evolution

Every architectural change must pass all six checks after the final edit:

1. `python3 scripts/validate_workflow.py` (`0` errors, `0` duplicate skills, `0` personal paths).
2. `ruff check .` and `mypy` (`0` warnings/errors).
3. `python3 -m pytest -q tests templates/ai-agent-arch/eval_4layer_template.py` (`100%` pass, `0` skips).
4. `nix flake check --no-build` (pure evaluation passes).
5. `~/.config/agent-workflow/guards/anti_cheat_hook.py --working-tree` (`0` tampering violations).
6. `~/.config/agent-workflow/guards/audit_repo_hygiene.sh` (`gitleaks` `0` leaks).

---

**Next Document:** [Appendices A–G](appendices/APPENDICES.md)
