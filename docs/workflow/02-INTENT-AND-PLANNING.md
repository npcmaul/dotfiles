# 02 — Intent, Epistemic Hygiene, and Planning

- **Purpose:** Define structured procedures for turning ambiguous requests into verifiable, risk-classified, contradiction-free execution plans.
- **Scope:** Knowledge Domain B (Intent and Planning) and skill [`intent-and-contract`](../../skills/intent-and-contract/SKILL.md).
- **Status:** Accepted
- **Version:** `1.0.0`
- **Source / Provenance:** Synthesized from `home/AGENTS.md`, `agent-workspace` planning discipline, and Anthropic effective agent workflows.
- **Related Documents:** [`01-FOUNDATIONS.md`](01-FOUNDATIONS.md), [`03-EXECUTION-AND-COLLABORATION.md`](03-EXECUTION-AND-COLLABORATION.md), [`docs/templates/INTENT_BRIEF.md`](../templates/INTENT_BRIEF.md).
- **Maintenance:** Update when risk tiers or planning gate templates evolve.

---

## 1. Why Intent & Planning Discipline Matters

Agents fail most expensively not because they write bad syntax, but because they execute the **wrong objective thoroughly**. Jumping straight to implementation on an underspecified prompt embeds silent assumptions into code, alters files outside intended scope, and creates rework.

**When to use formal intent & planning artifacts:** Multi-file features, architectural changes, cross-repository boundaries, security/publication actions, or tasks with ambiguous requirements.

**When NOT to use heavy planning docs:** Read-only one-line questions or trivial isolated fixes where a 1-paragraph confirmation suffices.

---

## 2. Intent Elicitation and the Intent Brief

Before starting non-trivial work, distill the request into an **Intent Brief** (template: [`docs/templates/INTENT_BRIEF.md`](../templates/INTENT_BRIEF.md)):

1. **Primary Objective:** One crisp sentence stating what success achieves.
2. **Scope & Non-Goals:** Explicit inclusions AND explicit exclusions (what will **not** be touched).
3. **Facts vs. Assumptions vs. Preferences vs. Decisions:**
   - **Facts:** Verified repository paths, branches, installed tools, existing contracts.
   - **Preferences:** User style choices (e.g., standard library over new dependencies).
   - **Decisions:** Explicit human authorizations (`D-00X`).
   - **Assumptions:** Premises not yet confirmed; must be listed explicitly.
4. **Blocking Questions:** Ask **at most one focused question** (or a crisp option set) when an unconfirmed assumption would cause irreversible, risky, or wasted work. Never invent user preferences when essential scope is missing.

---

## 3. Contradiction Detection

Agents frequently encounter conflicting instructions across user messages, global `AGENTS.md`, project `AGENTS.md`, `DECISION_LOG.md`, and code comments.

### Precedence Hierarchy
Unless a project explicitly specifies otherwise, resolve conflicts in strict descending order:
1. **Safety / security boundaries** (never leak secrets, never bypass access controls, never run destructive unapproved system commands).
2. **Explicit human decisions in the active conversation.**
3. **Repository-local `AGENTS.md` and accepted project decision logs (`DECISION_LOG.md`).**
4. **Global user rules (`home/AGENTS.md`).**
5. **Reference or proposed documents (`Status: Proposed` / `Historical`).**

### Failure Rule for Irreconcilable Conflicts
- **Never silently overwrite** a conflicting historical decision or project contract.
- **Stop and surface the conflict:** Quote both sources, state which is newer or higher precedence, and ask for or propose an explicit resolution recorded as a Decision Record.

---

## 4. Goal Decomposition, Acceptance Criteria, and Feasibility

### Decomposition Rules
- Break large goals into small, sequentially verifiable increments (each independently testable).
- Separate **read-only investigation (`scout`)** from **write implementation (`ship`)** so discovery assumptions are verified before edits begin.
- Assign clear file ownership to each increment.

### Writing Verifiable Acceptance Criteria
Bad criterion: *"Improve error handling."* (Unverifiable, subjective).

Good criterion: *"HTTP 400 and 404 errors fail immediately without retry; HTTP 429 honors `Retry-After` up to configured max wait; unit tests verify both cases offline."*

Every acceptance criterion must specify:
- **Observable outcome** (exit code, file state, schema property, test count).
- **Verification method** (command, scanner, test target, or manual inspection).

### Feasibility & Resource Assessment
Before committing to a plan, verify:
- Are required tools/binaries present on the machine?
- Does the task fit within RAM/thermal constraints (avoid spawning unneeded parallel agents or broad `/` scans)?
- Are required network/credential boundaries accessible, or will checks be sandbox-gated?

---

## 5. Risk Classification Matrix

Classify every task before execution to calibrate review depth and checkpoint frequency:

| Risk Level | Criteria | Required Safeguards |
|---|---|---|
| **LOW** | Read-only inspection (`scout`), isolated docs/tests, easily reversible local edits | Standard `git diff` + focused checks |
| **MEDIUM** | Multi-file feature code, dependency/lockfile changes, Home Manager user config edits | Intent Brief + Execution Contract + full tests + diff/lint review |
| **HIGH** | Git history inspection/publication, cross-repo boundaries, security-sensitive parsing/auth | Independent sequential review (`independent-review`), secret scan, explicit action-by-action gate |
| **CRITICAL** | Destructive filesystem ops, Git push/visibility change (`PUBLIC`), system packages, history rewrite | Explicit human authorization + pre-flight backup/audit + observable post-verification |

---

## 6. What Can Fail & How to Verify

- **Failure Mode — Speculative Over-Engineering:** Building custom abstractions for hypothetical future needs. *Mitigation:* Enforce explicit Non-Goals and start with the smallest complete change.
- **Failure Mode — Stale Context Blindness:** Planning against remembered paths rather than inspected files. *Mitigation:* Run read-only Phase 0 baseline checks (`git status`, file reads) before finalizing any plan.
- **Verification:** Confirm every assumption in the Intent Brief has either been verified via read-only tools or flagged explicitly for user confirmation prior to `ship` execution.
