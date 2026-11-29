# Engineering Appendices (A–G)

This document holds supporting reference registries, canonical terminology, diagram indexes, empirical test evidence, decision indexes, external tool evaluations, and known limitations for the workflow platform.

---

## Appendix A — Source and Reference Registry

### A.1 Provenance Classifications

- **DIRECTLY ADOPTED:** Implementation uses the source's design with no substantial architectural change.
- **ADAPTED:** Implementation modifies the source's design to satisfy local constraints.
- **INSPIRED BY:** Source provides a conceptual basis while implementation is structured independently.
- **COMBINED:** Implementation merges approaches from multiple identifiable sources.
- **INDEPENDENTLY DESIGNED:** No supporting upstream source was identified.

### A.2 Primary Source Registry (12-Field Specification)

| # | Source Name | Author / Org | Canonical URL / Repo URL | Version / Commit / Date | Relevant Concept / Section | Workflow Element Informed | Provenance | What Was Adopted | What Was Changed or Excluded | Supporting Evidence | Access Date |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **S-01** | `lavish-axi` | Kun Cheng (`kunchenguid`) | [github.com/kunchenguid/lavish-axi](https://github.com/kunchenguid/lavish-axi) | `v0.1.99` (`0159b443b7f9`, MIT) | Interactive HTML visual artifact review CLI & `skills/lavish/SKILL.md` | Layer 2 visual review in `agentic-swe` & `ai-agent-engineering` (`W4`) | **DIRECTLY ADOPTED** | Verbatim `SKILL.md` + pinned `npx -y lavish-axi@0.1.99` shim | Excluded globally and forbidden (exit `2`) in `data-science` | `vendor/lavish-axi/`, `profiles/*/profile.json`, `tests/test_two_layer_isolation.py` | `2026-11-29` |
| **S-02** | `firstmate` | Kun Cheng (`kunchenguid`) | [github.com/kunchenguid/firstmate](https://github.com/kunchenguid/firstmate) | Commit `9ac0288e` | `bin/fm-arm-pretool-check.sh` Codex exit-2 `stderr` contract; turn-end backstop; `scout`/`ship` boundaries | Codex `PreToolUse` `stderr` transport (`W4`), Stop backstop (`W5`), worktree separation (`W3`) | **INSPIRED BY** | Codex exit-code-2 `stderr` deny transport; worktree isolation concept | Excluded crew/tmux daemon, watcher, secondmates, and relay runtime | `home/guards/agent_policy_guard.py`, `docs/decisions/DECISION_LOG.md` (`D-003`, `D-016`) | `2026-11-29` |
| **S-03** | `no-mistakes` | Kun Cheng (`kunchenguid`) | [github.com/kunchenguid/no-mistakes](https://github.com/kunchenguid/no-mistakes) | `v1.111.0` (`ffe70cb983ca`, MIT) | Local Git validation proxy, `.no-mistakes.yaml` `gates:` | Evaluated for `W6` push gate; **ROLLED BACK** | **ADAPTED** *(Rejected after empirical test)* | Tested `v1.111.0` binary + unmodified skill + custom `verify-gate`/`anti-cheat-guard` | Rolled back completely after `+289%` wall-time & `+408–447%` token overhead breach | `docs/decisions/DECISION_LOG.md` (`D-017`), Appendix D | `2026-11-29` |
| **S-04** | `superpowers` | Jesse Vincent (`obra`) | [github.com/obra/superpowers](https://github.com/obra/superpowers) | Commit `22f0b463e7a5` (MIT) | TDD, systematic debugging, verification before completion, planning, worktrees | Layer 1 (`3` global skills) + Layer 2 (`5` project skills) (`W3–W5`) | **ADAPTED** | `test-driven-development`, `systematic-debugging`, `verification-before-completion` (L1); `writing-plans`, `executing-plans`, `using-git-worktrees`, `receiving-code-review`, `writing-skills` (L2) | Pruned `brainstorming`, `requesting-code-review`, `finishing-a-development-branch`, and meta/subagent skills | `vendor/superpowers/`, `vendor/PROVENANCE.json`, `home.nix` | `2026-11-29` |
| **S-05** | `mattpocock/skills` | Matt Pocock (`mattpocock`) | [github.com/mattpocock/skills](https://github.com/mattpocock/skills) | Commit `bbadaa631c37` (MIT) | Requirement grilling (`grilling`), session handoff (`handoff`), domain modeling, architecture review, bug diagnosis | Layer 1 (`grilling`, `handoff`) (`W2`, `W7`) + Layer 2 (`3` skills) (`W3–W4`) | **ADAPTED** | `grilling` and `handoff` global; `improve-codebase-architecture`, `domain-modeling`, `diagnosing-bugs` in Layer 2 | Excluded remaining 26 overlapping/domain-specific skills to avoid Context Clash | `vendor/mattpocock/`, `vendor/PROVENANCE.json`, `home.nix` | `2026-11-29` |
| **S-06** | `agentsview` | Wes McKinney / Kenn (`kenn-io`) | [github.com/kenn-io/agentsview](https://github.com/kenn-io/agentsview) | `v0.48.0` (MIT) | Local-first transcript, peak context, token, and microdollar cost analytics CLI | Real session telemetry (`W7`) | **DIRECTLY ADOPTED** | Pinned Linux `amd64` release tarball in `home.nix`; `report stats` & `report usage daily --json` | No persistent cloud sync; local SQLite index only | `home.nix`, `home/ops/agent_ops_db.py`, Appendix D | `2026-11-29` |
| **S-07** | Anthropic Engineering Guidance | Anthropic | [anthropic.com/engineering/building-effective-agents](https://www.anthropic.com/engineering/building-effective-agents) & [anthropic.com/engineering/claude-code-best-practices](https://www.anthropic.com/engineering/claude-code-best-practices) | Published `2024–2025` | General-purpose agent simplicity, progressive disclosure, static prompt caching, verification loops | `home/AGENTS.md` static prefix, 2-role freeze, TDD verification loop (`W0–W5`) | **INSPIRED BY** | Composable agent workflows without framework bloat; deterministic tool feedback loops | Implemented for dual-harness (`agy` + `codex`) Linux Nix workstation rather than Claude-only SDK | `home/AGENTS.md`, `scripts/validate_workflow.py`, `D-002` | `2026-11-29` |
| **S-08** | Agent Skills Specification | Agent Skills Open Standard | [agentskills.io](https://agentskills.io) | `v2026` spec | Portable `SKILL.md` YAML frontmatter + directory discovery | Cross-harness skill layout (`~/.agents/skills/` and `.agents/skills/`) | **ADAPTED** | YAML frontmatter + `< 500` line progressive disclosure rule | Added pre-install security regex audit and SHA256 lockfile in `agent_env.py` | `home/ops/agent_env.py`, `home.nix` | `2026-11-29` |
| **S-09** | Bubblewrap & systemd Cgroups v2 | `containers/bubblewrap` & `systemd` | [github.com/containers/bubblewrap](https://github.com/containers/bubblewrap) & [freedesktop.org/software/systemd/man/systemd-run.html](https://www.freedesktop.org/software/systemd/man/systemd-run.html) | Host `bwrap 0.13.1` + `systemd --user` | Unprivileged Linux namespaces + kernel `MemoryMax`/`TasksMax` scopes | OS Containment Sandbox (`run-bwrap.sh`, `W4–W5`) | **COMBINED** | `--clearenv`, `--unshare-net`, `--tmpfs $HOME`, `MemoryMax=4G`, `TasksMax=256` | Added `.env*` `/dev/null` masking and automatic read-only git worktree `gitdir` bind | `home/sandbox/run-bwrap.sh`, `benchmarks/RESULTS.md` (`H1`) | `2026-11-29` |
| **S-10** | Nix Flakes & Home Manager | NixOS & `nix-community` | [github.com/NixOS/nixpkgs](https://github.com/NixOS/nixpkgs) & [github.com/nix-community/home-manager](https://github.com/nix-community/home-manager) | `nixpkgs@c56a87d8e41c`, `home-manager@24f219058751` (`26.05`) | Declarative user-space package & symlink generation with generation rollback | Layer 1 Provisioning (`W0`) | **DIRECTLY ADOPTED** | Pinned `flake.lock`, pure `nix flake check`, `--impure` host identity resolution | Local machine identity injected dynamically (`USER`/`HOME`) to keep public repo anonymous (`D-006`) | `flake.nix`, `flake.lock`, `home.nix` | `2026-11-29` |
| **S-11** | CRISP-DM + DuckDB + Polars | CRISP-DM Consortium, DuckDB, Polars | [duckdb.org/docs](https://duckdb.org/docs/) & [docs.pola.rs](https://docs.pola.rs/) | `duckdb 1.5.2`, `polars 1.40.1` | Lazy streaming tabular transforms, bounded-memory SQL analytics, lineage hygiene | `data-science` domain pipeline (`W4–W5`) | **COMBINED** | `pl.scan_csv` -> `sink_parquet` -> DuckDB `memory_limit='4GB'` | Added temporal anti-leakage check, SHA256 cache-freshness, semantic dedup, and `ComputeBudgetGuard` | `templates/crisp-dm-ds/data_contract_and_gates.py`, Appendix D | `2026-11-29` |
| **S-12** | ASD-STE100 Specification | AeroSpace and Defence Industries Association of Europe (ASD) | [asd-ste100.org](https://www.asd-ste100.org/) | Issue `8/9` principles | Short active sentences, one term per concept, numbered observable procedures | Entire GitHub engineering documentation system | **ADAPTED** | Structural & stylistic rules (active voice, controlled terminology, explicit procedures) | Retains standard software/Linux technical terms defined in Appendix B | `README.md`, `ARCHITECTURE.md`, `docs/*.md`, `D-018` | `2026-11-29` |
| **S-13** | External Engineering Audit Report *(internal research input)* | Owner-commissioned technical audit | Internal research input *(not published in repo to preserve privacy)* | `2026-11-29` | Red-team vulnerability findings (`RT1–RT9`), 13-tool overengineering critique, 6-standard evaluation | Triggered v4 red-team hardening (`D-014`) & two-layer isolation | **INSPIRED BY** | Reproduced and closed all 9 verified code bypasses; adopted `agentsview` and rejected `find-skills`/`caveman-compress`/`graphify` globally | Treated all audit claims as hypotheses; independently adopted `lavish-axi` in Layer 2 SWE/AI-Agent while excluding it in DS | `tests/test_gates_and_ops.py`, `tests/test_two_layer_isolation.py`, `D-014` | `2026-11-29` |
| **S-14** | Platform Core Guards & Layer 2 Manager | Repository Authors (`npcmaul/dotfiles`) | [github.com/npcmaul/dotfiles](https://github.com/npcmaul/dotfiles) | Branch `arch/two-layer-platform-v4` (`2026-11-29`) | `agent_env.py`, `agent_policy_guard.py`, `anti_cheat_hook.py`, `verify_gate.py`, `retry_breaker.py`, `validate_workflow.py` | Core deterministic enforcement & isolation engine (`W1`, `W4–W8`) | **INDEPENDENTLY DESIGNED** | Original Python stdlib implementation with fail-closed contracts | N/A | `home/guards/`, `home/ops/`, `scripts/validate_workflow.py`, `tests/` | `2026-11-29` |

### A.3 End-to-End Traceability Matrix

| Source | Engineering Principle | Architectural Decision | Workflow Stage | Implemented Behavior | Validation Evidence |
|---|---|---|---|---|---|
| `S-07`, `S-10` | Append-only static prefix + declarative user-space | `D-001`, `D-006`, `D-010` | `W0` | `home/AGENTS.md` (`31` lines) symlinked via `home.nix` to `~/.gemini/` & `~/.codex/` | `VERIFIED` — `validate_workflow.py`, `nix flake check` |
| `S-04`, `S-05`, `S-08`, `S-13` | Progressive disclosure + Two-Layer isolation | `D-014`, `D-015` | `W0`, `W1`, `W2` | `5` global skills in `home.nix`; `9` domain skills + conflict groups in `agent_env.py` | `VERIFIED` — `H3` (`-84.07%`), `H5`, `test_two_layer_isolation.py` |
| `S-01`, `S-13`, `S-14` | Domain-scoped visual review without DS pollution | `D-014`, `D-015` | `W1`, `W4` | `lavish-axi@0.1.99` #1 priority in SWE & AI-Agent; blocked exit `2` in DS (`agent_env` + `agent_policy_guard`) | `VERIFIED` — `H5`, Phase 2 live DS exit `2` / `deny` |
| `S-02`, `S-13`, `S-14` | Fail-closed dual-harness `PreToolUse` enforcement | `D-010`, `D-014`, `D-016` | `W4` | `agent_policy_guard.py` blocks destructive ops, secrets, `ALLOW_GUARD_CHANGE`, and forbidden domain tools (`stderr` on Codex exit `2`) | `VERIFIED` — `test_agent_policy_guard.py`, `Hypothesis` fuzz, live Codex `0.172.0` probe |
| `S-09`, `S-13` | Child-process OS & kernel memory containment | `D-012`, `D-013`, `D-014`, `D-016` | `W4`, `W5` | `run-bwrap.sh`: `--clearenv`, `--unshare-net`, `.env*` `EACCES`, `MemoryMax=4G`, worktree `--ro-bind` | `VERIFIED` — `H1` (`27.7 ms`, `4756 KiB`), Phase 2 Peak RSS `17.02–19.67 MiB` |
| `S-13`, `S-14` | Anti-cheating & `MAX_RETRIES=3` circuit breaking | `D-013`, `D-014`, `D-016` | `W5` | `verify_gate.py` + `anti_cheat_hook.py` (working-tree, 4 languages, tautologies) + `retry_breaker.py` | `VERIFIED` — `H2` (`[2, 2, 3]`), `test_gates_and_ops.py` (Home Manager symlink test) |
| `S-03`, `S-06` | Empirical overhead gating before adopting new layers | `D-017` | `W6`, `W7` | `no-mistakes v1.111.0` benchmarked live vs `codex exec -s read-only`, then rolled back on `+289%` time / `+408%` token breach | `VERIFIED` (`REJECTED` layer) — Appendix D & `validate_workflow.py` rollback guard |
| `S-06`, `S-11`, `S-14` | Honest telemetry & anti-leakage data lineage | `D-014`, `D-015` | `W4`, `W5`, `W7` | `agent_ops_db.py` (`gate_only` `NULL` tokens) + `agentsview v0.48.0`; Polars `sink_parquet` -> DuckDB + `DATA_SEMANTIC_LINEAGE_CARD.md` | `VERIFIED` — `H4`, Phase 2 60k-row pipeline (`0.23 s`, `17.02 MiB`) |

---

## Appendix B — Engineering Terminology

Every document in this repository uses one term for one concept:

| Term | Canonical Meaning |
|---|---|
| **Anti-Cheat Gate** | `home/guards/anti_cheat_hook.py`, which blocks test deletions, skip markers, assertion tautologies, net assertion drops, and guard weakening. |
| **Circuit Breaker** | `home/guards/retry_breaker.py`, which stops repeated failed attempts on one `(task, gate)` key at `MAX_RETRIES=3` (`CIRCUIT_OPEN`). |
| **Context Clash** | Quality degradation caused by co-loading contradictory or overlapping instructions/skills into one agent context. |
| **Global Layer (Layer 1)** | Declarative user-space packages, `5` universal skills, shared guards, and harness hooks provisioned by `home.nix`. |
| **Independent Validator** | Role 2 (`codex exec --ephemeral -s read-only`), which audits Git diffs in a fresh, read-only context separated from the builder. |
| **OS Sandbox** | `home/sandbox/run-bwrap.sh`, combining Bubblewrap namespaces (`--clearenv`, `--unshare-net`, `.env*` masking) with `systemd --user` `MemoryMax=4G`. |
| **Policy Guard** | `home/guards/agent_policy_guard.py` (via `policy-check.sh`), evaluating every `PreToolUse` shell, read, and write action fail-closed. |
| **Primary Builder** | Role 1 (`agy`), which plans, edits files, and runs verification inside an assigned Git branch or worktree. |
| **Progressive Disclosure** | Loading only compact skill metadata at startup and reading full `SKILL.md` text only when triggered. |
| **Project Environment (Layer 2)** | Isolated per-repository `.agent-env/` and `.agents/skills/` capability set generated by `agent_env.py` for one domain. |
| **Skill Hobbling** | Degrading frontier model reasoning by forcing unnecessary rigid rituals or verbose redundant instructions. |
| **Verification Gate** | `home/guards/verify_gate.py`, which orchestrates working-tree anti-cheat, `.verify-gate.json` checks, retries, and gate logging. |

---

## Appendix C — Architecture and Workflow Diagrams Index

All diagrams are authored as theme-aware SVG figures (transparent background, light and dark variants in [`docs/assets/`](../assets/)) and match verified executable behavior:

0. **README Hero (dark artwork, theme-independent):** foundation mega-card, gated `W0–W8` pipeline, all 14 vendored skills and the platform toolchain — `docs/assets/hero-foundation-pipeline-dark.svg`, placed in the `README.md` header above the title.
1. **System Architecture & Execution Lifecycle (`W0–W8`):** [README.md — Section 4](../../README.md#4-high-level-system-architecture-and-execution-lifecycle), [docs/02-END-TO-END-WORKFLOW.md](../02-END-TO-END-WORKFLOW.md)
2. **Two Active Roles (Builder & Validator):** [README.md — Section 2](../../README.md#2-core-engineering-principles)
3. **Design Principles:** [docs/01-CONCEPTS-AND-FOUNDATIONS.md](../01-CONCEPTS-AND-FOUNDATIONS.md)
4. **Guarded Tool Execution & Stop Verification:** [ARCHITECTURE.md — Section 2.1](../../ARCHITECTURE.md#21-guarded-tool-execution-and-stop-verification-sequence)
5. **Retry Breaker & Escalation (Circuit Breaker band):** [ARCHITECTURE.md — Section 2.2](../../ARCHITECTURE.md#22-retry-breaker-and-escalation-state-machine)
6. **Sandbox Threat Model:** [SECURITY.md](../../SECURITY.md#sandbox-threat-model)
7. **Token Economics & Telemetry:** [docs/02-END-TO-END-WORKFLOW.md — Stage W7](../02-END-TO-END-WORKFLOW.md)
8. **Benchmark Scoreboard (`H1–H5`):** [README.md — Section 6.1](../../README.md#61-automated-host-benchmarks-h1h5--verified)

---

## Appendix D — Validation and Test Evidence

### D.1 Automated Self-Tests (`VERIFIED` on `arch/two-layer-platform-v4`)

| Check Command | Scope | Measured Result |
|---|---|---|
| `python3 scripts/validate_workflow.py` | Structural, two-layer skills (`14`, `0` duplicates), hook wiring, links/anchors, privacy | `PASS` (`home/AGENTS.md`: `31` lines) |
| `ruff check .` | Strict rules `E,F,W,B,S,I,UP` across `home/`, `scripts/`, `tests/`, `templates/`, `benchmarks/` | `All checks passed!` |
| `mypy --follow-imports=silent ...` | Static type checks across all guard, ops, validator, and benchmark scripts | `Success: no issues found` (`8` source files) |
| `pytest -q tests templates/ai-agent-arch/eval_4layer_template.py` | Unit, integration, two-layer isolation, symlink resolution, Hypothesis fuzz, 4-pattern eval | `39 passed in 2.42s` |
| `nix flake check --no-build` | Pure Nix evaluation of `homeConfigurations.default` | `PASS` (`✅ homeConfigurations.default`) |
| `home/guards/audit_repo_hygiene.sh` | Diff whitespace, sensitive filenames, secret regex, full-history `gitleaks` | `PASS` (`38` commits scanned, `0` leaks) |
| `home/guards/anti_cheat_hook.py --working-tree` | Multi-language test & guard tampering detector | `PASS` (`0` violations) |

### D.2 Live Runtime Hook Verification — Phase 0 (`VERIFIED`)

- **Harness Tested:** `codex-cli 0.172.0` (`[features] hooks = true`), symlinked `~/.codex/hooks.json`, approved in interactive Codex TUI (`startup_hooks_review`).
- **Probe Command:** `ALLOW_GUARD_CHANGE=1 echo test` inside trusted directory (`-s read-only`).
- **Verbatim Result:**
  `ERROR codex_core::tools::router: error=Command blocked by PreToolUse hook: Blocked: ALLOW_GUARD_CHANGE override is forbidden in agent shell commands.. Command: ALLOW_GUARD_CHANGE=1 echo test`
- **Stop Hook Verification:** `verify_gate.py --harness codex-stop` invoked via `~/.config/agent-workflow/guards/verify_gate.py` returned `{}` (exit `0`) after fixing Home Manager Nix-symlink import resolution (`D-016`).

### D.3 Live 3-Domain End-to-End Benchmark & `no-mistakes` Overhead Study — Phase 2 (`VERIFIED`)

| Domain / Method | Deterministic Gate (`verify_gate.py`) | Peak RSS (`os.wait4`) | Review Wall Time | Input / Cache / Output Tokens | Outcome |
|---|---|---|---|---|---|
| `agentic-swe` + `codex exec -s read-only` (Baseline) | `PASS` (`834 ms`, `retries=0`) | `19.63 MiB` | **`17.22 s`** | `18,767` in / `0` cache / `434` out (`351` reas.) | **PASS** (caught real `elapsed_hours` bug) |
| `agentic-swe` + `no-mistakes v1.111.0` (Evaluated) | `PASS` (`675 ms`) | `19.63 MiB` | **`67.05 s`** (`+289%`) | `95,266` in (`27,426` fresh + `67,840` cache) / `2,372` out (`+447%`) | **REJECTED / ROLLED BACK** (`D-017`) |
| `ai-agent-engineering` + `no-mistakes v1.111.0` (Evaluated) | `PASS` (`652 ms`, `retries=0`) | `19.62 MiB` | **`80.77 s`** | `98,629` in (`29,765` fresh + `68,864` cache) / `2,869` out | **REJECTED / ROLLED BACK** (`D-017`; exhausted Codex quota on 2nd pass) |
| `data-science` (60,000 rows Polars `sink_parquet` -> DuckDB) | `PASS` (`980 ms`, pipeline `0.23 s`, `retries=0`) | **`17.02 MiB`** (pipeline) / `19.67 MiB` (gate) | `0 s` (deterministic local) | `0` LLM tokens | **PASS** (`57,000` retained rows `<= 2026-03-31`, `0` leakage, `lavish-axi` exit `2` / `deny`) |

---

## Appendix E — Design Decision Records

All durable architectural decisions live chronologically in [docs/decisions/DECISION_LOG.md](../decisions/DECISION_LOG.md):

- **D-001 to D-006:** Static `AGENTS.md`, skill-first model, `agent-workspace` governance extraction, `~/.agents/skills/` exposure, full-history security audit, and public/private Nix identity separation.
- **D-007 to D-011:** Portable workflow skills, native harness entry points, local-first knowledge boundaries, 4-layer config & deterministic guards, and directory-level Codex rules.
- **D-012 to D-013:** v2 hardening (`bwrap` sandbox, `verify_gate.py`, `retry_breaker.py`, `anti_cheat_hook.py`) and GreenSlate v3 cleanup (2 active roles: `agy` + `codex`, `MemoryMax=4G`, real `H1–H4` benchmarks).
- **D-014:** Two-Layer capability platform (`agent_env.py`), `9/9` red-team remediations (`RT1–RT9`), direct `~/.codex/hooks.json` wiring, `agentsview v0.48.0`, upstream migrations (`superpowers`, `mattpocock`, `lavish-axi`).
- **D-015:** Layer 1 global skill pruning to `5` universal skills, `lavish-axi` #1 priority in SWE/AI-Agent, domain-aware `PreToolUse` blocking of `npx -y lavish-axi` in DS, and `.venv`-aware `verify_gate.py` fallback.
- **D-016:** Live Codex `0.172.0` runtime hook fixes (`stderr` output on exit `2`, Home Manager Nix-symlink `sys.path` fix in `verify_gate.py`, and read-only git worktree dir mount in `run-bwrap.sh`).
- **D-017:** Live empirical evaluation and clean rollback of `kunchenguid/no-mistakes v1.111.0` after breaching the `<= +30%` cost/time overhead guardrail.
- **D-018:** ASD-STE100 enterprise engineering documentation architecture.

---

## Appendix F — External Tools and Project References

Complete disposition of all `14` evaluated external candidates (canonical machine policy in [profiles/skill_policy.json](../../profiles/skill_policy.json)):

| Candidate | Decision | Layer / Domain | Empirical Rationale |
|---|---|---|---|
| `kenn-io/agentsview` (`v0.48.0`) | **ADOPTED** (`VERIFIED`) | Layer 1 Global (`home.nix`) | Replaces synthetic `0`-token logs with real local transcript token & microdollar analytics |
| `obra/superpowers` | **ADAPTED** (`VERIFIED`) | Layer 1 (`3`) + Layer 2 (`5`) | Replaced `6` legacy built-in skills; pruned `brainstorming`, `requesting-code-review`, `finishing-a-development-branch`, and meta skills |
| `mattpocock/skills` | **ADAPTED** (`VERIFIED`) | Layer 1 (`2`) + Layer 2 (`3`) | `grilling` and `handoff` global; `improve-codebase-architecture`, `domain-modeling`, `diagnosing-bugs` in Layer 2 |
| `kunchenguid/lavish-axi` (`v0.1.99`) | **ADOPTED** (`VERIFIED`) | Layer 2 (`agentic-swe`, `ai-agent-engineering` ONLY) | Priority #1 visual HTML artifact editor in SWE/AI-Agent; programmatically blocked (exit `2`) in `data-science` and absent globally |
| `vercel-labs/agent-browser` | **OPTIONAL** (`VERIFIED` shim) | Layer 2 (`agentic-swe` `--with-web`) | Headless browser verification for web projects only; forbidden in `ai-agent-engineering` & `data-science` |
| `trailofbits/skills` | **OPTIONAL** (`PROPOSED` opt-in) | Layer 2 (`agentic-swe`, `ai-agent-engineering`) | Cherry-pick per security audit project; never installed globally |
| `vercel-react-best-practices` | **OPTIONAL** (`PROPOSED` opt-in) | Layer 2 (`agentic-swe` web only) | Scoped strictly to React/Next.js repositories |
| `vercel-composition-patterns` | **OPTIONAL** (`PROPOSED` opt-in) | Layer 2 (`agentic-swe` web only) | Opt-in for large component libraries only |
| `frontend-design` / `design-taste-frontend` | **MUTUALLY EXCLUSIVE** (`VERIFIED` guard) | Layer 2 (`agentic-swe` web only) | Enforced XOR conflict group in `agent_env.py` (exit `2` on co-install) |
| `web-design-guidelines` | **OPTIONAL** (`PROPOSED` opt-in) | Layer 2 (`agentic-swe` web only) | UI accessibility checklist scoped to web projects |
| `kunchenguid/no-mistakes` (`v1.111.0`) | **REJECTED / ROLLED BACK** (`VERIFIED`) | None | Breached `<= +30%` guardrail (`+289%` wall time, `+408%` input / `+447%` output tokens vs `codex exec -s read-only`) |
| `vercel-labs/skills` (`find-skills`) | **REJECTED** (`VERIFIED`) | None | Violates audit-before-install security boundary (slop-squatting / supply-chain risk) |
| `caveman-compress` | **REJECTED** (`VERIFIED`) | None | Negative ROI on `31`-line static cached prefix (`home/AGENTS.md`); degrades technical precision |
| `graphifylabs/graphify` | **REJECTED GLOBALLY** (`VERIFIED`) | None | RAM/token overhead & stale-graph risk vs CLI-first `rg`/`fd` (`-99.64%` static token reduction in `H3`) |

---

## Appendix G — Known Limitations and Unverified Claims

Every gap below is explicitly classified so readers never mistake proposals or assumptions for verified guarantees:

| Item | Classification | Operational Meaning and Mitigation |
|---|---|---|
| **Longitudinal 10-Task A/B Skill Ablation** | `PROPOSED` | No multi-week A/B trial comparing `5` global skills vs `0` skills on production acceptance rate has run yet. Collect real task outcomes via `agentsview report usage` across 10+ tasks and prune any skill with negative ROI. |
| **Host Commands Executed Outside `run-bwrap.sh`** | `PARTIALLY VERIFIED` | Commands invoked directly in an unconstrained user terminal bypass `run-bwrap.sh` OS isolation and rely on `PreToolUse` / Codex `sandbox_mode`. Always execute untrusted checks via `verify_gate.py --sandbox` or `run-bwrap.sh`. |
| **Docker Tier-2 Rootless Container Execution (`run-container.sh`)** | `UNVALIDATED` | `run-container.sh` passes `bash -n` syntax checks, but Docker daemon is inactive/unprivileged on the target workstation and was explicitly excluded by the owner. |
| **Cloud Warehouse / S3 Compute Shutdown** | `PROPOSED` | `ComputeBudgetGuard` enforces local wall-clock, row, memory, and estimated-cost cutoffs; cloud S3/warehouse hard billing stops require external cloud IAM/budget policies. |
| **Codex Account Quota Availability During `W6`** | `PARTIALLY VERIFIED` | Live Codex `PreToolUse`, `Stop`, and `codex exec -s read-only` reviews were verified live, but continuous multi-turn reviews hit Codex account quota limits (`Dec 29, 2026`). Human diff review substitutes cleanly when Codex quota is exhausted. |
| **Unclean Power-Loss SQLite Recovery** | `UNVALIDATED` | `telemetry.sqlite3` and `retries.json` are tested for normal writes and corrupt-JSON reset, not host power-loss mid-transaction. |
| **Interactive GUI `lavish-axi` Browser Annotation Loop** | `PARTIALLY VERIFIED` | Layer 2 shim resolution, `AGENT_VISUAL_EDITOR=lavish-axi`, `lavish-axi --help`, HTML rendering, and DS exit-2 blocking are `VERIFIED`; full human browser click-through annotation was not automated headlessly. |
