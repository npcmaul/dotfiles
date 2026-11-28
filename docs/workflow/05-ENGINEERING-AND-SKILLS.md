# 05 — Engineering Quality and the Agent Skill System

- **Purpose:** Define mandatory engineering verification disciplines and the lifecycle governance for authoring, pinning, auditing, and maintaining Agent Skills.
- **Scope:** Knowledge Domains F (Engineering Quality) and G (Skill System), plus Architecture Layers 3 and 7.
- **Status:** Accepted
- **Version:** `1.0.0`
- **Source / Provenance:** [Agent Skills Specification](https://agentskills.io/specification), [Agent Skills Best Practices](https://agentskills.io/skill-creation/best-practices), Anthropic (*Equipping agents with Agent Skills*), and verified engineering practice.
- **Related Documents:** [`01-FOUNDATIONS.md`](01-FOUNDATIONS.md), [`HARNESS_COMPATIBILITY_MATRIX.md`](../compatibility/HARNESS_COMPATIBILITY_MATRIX.md), [`skills/evidence-verification/SKILL.md`](../../skills/evidence-verification/SKILL.md).
- **Maintenance:** Update when `agentskills.io` schema constraints or host skill discovery directories change.

---

## PART I — Engineering Quality (Domain F)

### 1. Test-Driven Development (TDD)
**When to use:** New product features, bug fixes, parsers/normalizers, state transitions.

**When NOT strictly required:** Pure documentation updates, exploratory prototypes explicitly labeled throwaway, or read-only audits.
- **Workflow:** Write failing test against documented spec/acceptance criteria $\rightarrow$ verify red failure $\rightarrow$ write minimal clean code $\rightarrow$ verify green pass $\rightarrow$ refactor without changing behavior.
- **Deterministic Fixtures:** External API clients and network-dependent workflows must support pluggable transports or offline fixtures so tests run deterministically offline.

### 2. Systematic Debugging
Never guess-and-patch blindly on failing tests or runtime errors:
1. Reproduce the failure with the smallest deterministic command.
2. Read the full traceback, logs, and exact line context.
3. Isolate root cause (assumption mismatch, environment/sandbox boundary, data edge case).
4. Write or tighten a regression test before fixing.

### 3. Verification Before Completion (The Evidence Rule)
> **Rule:** Never claim tests, builds, linters, or security scans passed unless you ran them *after your final edit* and directly observed their full output and exit code.

- **Distinguish Results Honestly:**
  - **PASS:** Executed after final edit, zero failures, zero relaxed assertions.
  - **FAIL:** Executed and failed; fix root cause or report blocker honestly.
  - **INCONCLUSIVE / BLOCKED:** Tool unavailable or network/sandbox gated (e.g. `osv-scanner` failing DNS in offline sandbox). Never convert a blocked check into a `PASS`.
- **Trust Stack Honesty (`K4-23`):** Deterministic checks (`scripts/validate_workflow.py`, `pytest`, `gitleaks`, `nix build`) certify only what they directly execute (e.g., prompt/document structure or unit behavior)—never claim prose checklists enforce runtime security or semantic validity.

### 4. Independent Review & Regression Prevention
- Have a separate read-only agent or clean session perform sequential adversarial review against contracts using concrete evidence (`file:line` + counter-evidence before drops, keeping uncertain security/policy issues `UNRESOLVED`).
- Run `git diff --check`, `python3 scripts/validate_workflow.py` (inside `dotfiles`), and `gitleaks` before finishing.
- **Fix Corrections Up the Stack:** When a recurring defect appears, move the guard up the Trust Stack (code boundary or deterministic validator test before adding prose to `AGENTS.md`).

---

## PART II — The Skill System (Domain G)

### 1. Skill Anatomy (`agentskills.io` Specification)

```text
<skill-name>/
├── SKILL.md          # Required: YAML frontmatter + Markdown workflow (< 500 lines target)
├── scripts/          # Optional: Deterministic CLI checks/validators
├── references/       # Optional: Deep policies, schemas, checklists loaded on demand
└── assets/           # Optional: Templates, static configuration files
```

#### Frontmatter Contract
| Field | Required | Exact Constraints |
|---|---|---|
| `name` | **Yes** | Max 64 chars; lowercase `a-z`, `0-9`, hyphens `-` only; no leading/trailing hyphen; match directory name |
| `description` | **Yes** | Max 1024 chars; non-empty; imperative trigger criteria (*what* it does + *when to use / not use*) |
| `license` | No | SPDX identifier (`MIT`, `Apache-2.0`) or bundled `LICENSE` path |
| `compatibility` | No | Max 500 chars; prerequisites (OS, tools, network requirements) |
| `metadata` | No | String key-value map (e.g., `github-repo`, `github-pinned`, `author`, `version`) |
| `allowed-tools` | No *(Experimental)* | Space-separated pre-approved tools; **do not assume universal harness enforcement** |

### 2. Progressive Disclosure & Context Budgeting
- Keep `SKILL.md` concise (< 500 lines) and action-oriented. Move exhaustive policies or schema definitions to `references/`.
- Remember Codex's documented budget: initial skill summaries consume up to ~2% of the context window (~8,000 chars fallback). Write crisp, high-signal descriptions without fluff.

### 3. Skill Discovery & Selection Across Harnesses
- **Global interoperable path:** `~/.agents/skills/<name>/SKILL.md` (natively discovered globally by Codex CLI, OpenCode, and GitHub Copilot CLI; bridged for Antigravity via `~/.gemini/config/skills.json`).
- **Project interoperable path:** `.agents/skills/<name>/SKILL.md` (checked into version control for project-specific workflows).
- **Selection policy:** Reuse vetted local/public skills before authoring custom skills. Only create a new skill when a workflow is repeated across tasks, spans >3 non-trivial steps, or prevents recurring agent failure modes.

### 4. Skill Testing & Evaluation
Treat `SKILL.md` edits like code changes:
1. **Structural validation:** Verify YAML frontmatter (`name` matches folder, valid chars, `description` within 1024 chars, relative links resolve).
2. **Trigger testing:** Verify the `description` matches realistic target prompts without falsely triggering on unrelated tasks.
3. **Behavioral / dry-run testing:** Execute any bundled `scripts/` directly and review exit codes; audit for unintended side effects.

### 5. Third-Party Skill Security, Provenance, and Licensing

> [!CAUTION]
> Third-party skills are **executable supply-chain dependencies**, not harmless prompts. Bundled `scripts/` run with user privileges, and `SKILL.md` prose enters trusted instruction context.

Before adopting any third-party skill:
1. **Pin Exact Commit Provenance:** Record `github-repo`, `github-pinned` (full 40-char commit SHA), `github-path`, and `github-tree-sha` in `metadata`. Never auto-pull mutable `main` branches without review.
2. **Audit Everything:** Read every line of `SKILL.md`, `references/`, and especially `scripts/` for data exfiltration (`curl`, env var reading), credential access, or permission-bypass instructions.
3. **Verify License & Attribution:** Confirm a compatible open-source license (`MIT`, `Apache-2.0`, etc.) and retain copyright/license notices. Never copy unlicensed or proprietary skills into a public repository.

### 6. Skill Maintenance & Deprecation
- Periodically prune unused or overlapping skills to protect the discovery token budget.
- Mark retired skills `Deprecated` with a pointer to their replacement before deleting them from Home Manager symlinks so active sessions fail gracefully.
