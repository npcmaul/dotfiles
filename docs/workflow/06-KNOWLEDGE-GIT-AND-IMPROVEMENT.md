# 06 — Knowledge, Git Isolation, and Continuous Improvement

- **Purpose:** Govern durable project memory, Git repository/worktree isolation, and disciplined workflow evolution without speculative complexity.
- **Scope:** Knowledge Domains H (Knowledge & Memory), I (Git & Project Isolation), and J (Continuous Improvement), plus Architecture Layers 6 and 9.
- **Status:** Accepted
- **Version:** `1.1.0`
- **Source / Provenance:** [`docs/WORKTREE.md`](../WORKTREE.md), [`home/AGENTS.md`](../../home/AGENTS.md), `agent-workspace` artifact provenance principles, and verified Graphify `0.9.122` integration (D-009).
- **Related Documents:** [`00-INDEX.md`](00-INDEX.md), [`03-EXECUTION-AND-COLLABORATION.md`](03-EXECUTION-AND-COLLABORATION.md), [`04-AUTHORITY-AND-SECURITY.md`](04-AUTHORITY-AND-SECURITY.md), [`HARNESS_COMPATIBILITY_MATRIX.md`](../compatibility/HARNESS_COMPATIBILITY_MATRIX.md), [`docs/decisions/DECISION_LOG.md`](../decisions/DECISION_LOG.md).
- **Maintenance:** Review after major workflow retrospectives or repository reorganizations.

---

## PART I — Knowledge and Memory (Domain H)

### 1. Durable Context vs. Ephemeral Chat
Chat transcripts are ephemeral and truncate over long tasks. Anything future sessions need to recover **must live in versioned Markdown files inside the repository**:
- **Architectural choices:** `docs/decisions/DECISION_LOG.md` (ADRs with context, alternatives, consequences, provenance).
- **Task progress & verification evidence:** Project `docs/TASK_LEDGER.md`.
- **Cross-session handoffs:** Structured handoffs using [`docs/templates/HANDOFF.md`](../templates/HANDOFF.md).

### 2. Retrieval & Avoiding Stale or Contradictory Docs
- **Single Source of Truth:** Never copy the same policy across three files; reference the canonical document with relative links.
- **Explicit Lifecycle Metadata:** Every durable doc must carry `Status` (`Proposed`, `Accepted`, `Validated`, `Deprecated`, `Historical`).
- **Superseding Decisions:** Never delete historical decisions silently. Keep the old record marked `SUPERSEDED by D-0XX` and align summary tables with detail sections.

### 3. Graphify (`graphifyy 0.9.122`) Local Knowledge & Shared Memory Model
Graphify provides a **derived, local-first project knowledge graph and experiential memory overlay** shared across Antigravity, Codex CLI, OpenCode, and GitHub Copilot CLI. Source files, approved specifications, ADRs, and Git history remain authoritative; Graphify never replaces Git, task orchestration, or primary evidence.

- **Installed Runtime & Storage:** User-level `graphify` and `graphify-mcp` (`uv tool install "graphifyy[mcp,watch,pdf,leiden]"`) store derived artifacts per worktree in `<worktree>/graphify-out/` (`graph.json`, `GRAPH_REPORT.md`, `graph.html`, `cache/`, `memory/`, `reflections/LESSONS.md`, `.graphify_learning.json`), excluded from Git via `.git/info/exclude` (or `.gitignore`).
- **Local-First Indexing & Refresh (`0` LLM calls):**
  - Build code AST graph + report without external API calls: `graphify extract . --code-only [--exclude <dir>]` followed by `graphify cluster-only . --no-label`.
  - Refresh incrementally after code edits: `graphify update .`.
  - Inspect locally: `graphify god-nodes`, `graphify query "<question>"`, `graphify explain "<symbol>"`, `graphify path "<A>" "<B>"`, `graphify affected "<target>"`.
- **MCP Interface (`graphify-mcp`):** Exposes **12 read-only tools** (`query_graph`, `affected`, `get_node`, `get_section`, `get_neighbors`, `get_community`, `god_nodes`, `graph_stats`, `shortest_path`, `list_prs`, `get_pr_impact`, `triage_prs`) and **6 read-only `graphify://*` resources**, routing across indexed repos via `project_path`. There are **no** `remember`/`recall` MCP write tools in `0.9.122`.
- **Shared Memory Operations (CLI Write, MCP/CLI Read):**
  - Record durable findings: `graphify save-result --question "..." --answer "..." --nodes <node...> --outcome useful|dead_end|corrected [--correction "..."]` (writes UUID-stamped Markdown to `graphify-out/memory/`).
  - Aggregate deterministically: `graphify reflect --graph graphify-out/graph.json` (updates `graphify-out/reflections/LESSONS.md` and `graphify-out/.graphify_learning.json`, classifying `Preferred`, `Tentative`, `Contested`, `Known dead ends`, and `Corrections` while preserving contradictory signals).
  - **Memory Hygiene:** Never save secrets, credentials, raw chat transcripts, or unapproved proposals; include node associations and outcomes; verify `graphify-out/` memories against primary files before citing.
- **Verified Constraints & Limitations (`0.9.122`):**
  - **AST-only scope:** `--code-only` skips Markdown/document semantic extraction (`29` docs in `dotfiles`, `14` in `thesis-companion-kick-01`) unless an external LLM backend is explicitly authorized; Nix files (`.nix`, `flake.lock`) have no extractor and are skipped.
  - **Provenance tags:** Distinguish `EXTRACTED` (AST-verified) from `INFERRED` (heuristic resolution) and `AMBIGUOUS` edges.
  - **Cache & staleness:** Check `built_at_commit` against `HEAD`. `graphify-mcp` keys its context cache on `graph.json`'s `(st_mtime_ns, st_size)` and loads `.graphify_learning.json` inside `_read_graph()` (`serve.py`); therefore, updating only `.graphify_learning.json` via `graphify reflect` without modifying `graph.json` is not verified to invalidate an already-cached server process (Phase 1 verified cross-harness memory retrieval on newly started sessions).
  - **Query log:** Query metadata (not full subgraphs) is logged locally to `~/.cache/graphify-queries.log` unless `GRAPHIFY_QUERY_LOG_DISABLE=1` is set.

---

## PART II — Shared Workspace, Worktree & Knowledge Model (Domain I)

### 1. Repository Boundaries
| Repository | Role | Boundary Rule |
|---|---|---|
| `~/Projects/github/npcmaul/dotfiles` | Nix Home Manager config + personal agent workflow system | Never store product code, project databases, or secrets here |
| Product repositories (e.g., application projects) | Domain software implementation, tests, project docs | Do not edit unrelated sibling repos or `main` worktree during feature tasks |
| Reference archives (e.g., `agent-workspace`) | Read-only historical reference | Do not modify or publish when designated read-only |

### 2. Shared Checkout vs. Linked Git Worktree Isolation
(See [`docs/WORKTREE.md`](../WORKTREE.md) for commands).
- **Shared Workspace vs. Parallel Writers:** Use a **shared checkout** for sequential work; use **separate sibling Git worktrees** for independent parallel writers. The **filesystem** holds shared project artifacts, **Git** integrates branches, and **Graphify** provides derived knowledge—keep shared durable knowledge distinct from branch-specific execution state.
- **Uncommitted Changes Visibility:** Uncommitted edits in one worktree are **not** automatically visible in another worktree; commit or explicitly merge via Git before expecting another worktree or session to see them.
- **Worktree-Specific Graph State:** Each worktree owns its own `<worktree>/graphify-out/` directory (`GRAPHIFY_OUT` default). Never assume a graph built in `main` represents a feature worktree (or vice versa), avoid concurrent `graphify extract`/`update` writers in the same worktree, and do not install Git hooks that silently mutate unrelated repositories.
- **Security limitation:** A worktree is **Git isolation only, not OS security isolation**. Never remove a worktree with uncommitted changes without explicit approval.

### 3. Baseline Verification, Commits, Pushes, and Recovery
1. **Before editing:** Check `pwd`, `git branch --show-current`, `git rev-parse HEAD`, and `git status`. Preserve all pre-existing user modifications (`never git reset --hard` or `git clean`).
2. **Before committing (only when explicitly authorized):**
   - Run `git diff --check` and full relevant verification suite.
   - Stage only explicitly intended files (`git add <paths>`, avoid blind `git add -A` when untracked local files exist).
   - Write scoped, honest commit messages; do not add generated co-author attributions unless requested.
3. **Push & Merge:** Require explicit authorization. Never force-push or rewrite shared history without separate risk audit and approval.
4. **Rollback:** Prefer `git revert <sha>` on pushed history over destructive resets.

---

## PART III — Continuous Improvement (Domain J)

### 1. Learning From Execution, Not Speculative Complexity (Correction Up The Stack)
Do **not** add new layers, schemas, daemons, or skills unless real execution reveals a recurring failure mode:
- **Upward Fix Rule:** When correcting a recurring agent mistake, place the fix at the strongest practical layer of the Trust Stack ([`01-FOUNDATIONS.md`](01-FOUNDATIONS.md#15-the-5-layer-trust-stack--correction-up-the-stack)): code boundary or deterministic validator (`scripts/validate_workflow.py` / unit tests) first, skill procedure second, concise `AGENTS.md` rule last.
- **Trigger to add a Skill or Rule:** An error or ambiguity occurred repeatedly across $\ge 2$ sessions, OR a high-risk boundary requires deterministic checklists.
- **Trigger to simplify/remove:** A document or skill duplicates another, never triggers, or causes agents to stall unnecessarily.

### 2. Measuring Workflow & Skill Effectiveness
Evaluate periodically against concrete indicators:
- **Context efficiency:** Is startup context (`home/AGENTS.md` + skill metadata) staying lean?
- **Verification fidelity:** Did every completed task cite observable post-edit command outputs?
- **Review catch rate:** Did sequential independent review catch genuine defects before human handoff?
- **Zero-incident safety:** Zero leaked secrets, zero overwritten user changes, zero unauthorized pushes.

### 3. Versioning & Change Proposals
- Major workflow architecture shifts require a new ADR in [`DECISION_LOG.md`](../decisions/DECISION_LOG.md) and a traceability check against existing skills and Home Manager symlinks before approval.
