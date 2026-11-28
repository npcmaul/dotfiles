# Traceability Matrix, Validation, and Adversarial Audit

- **Purpose:** Connect every mandate requirement and knowledge domain (A–J) to concrete artifacts, record validation evidence, and document adversarial review & privacy sanitization results.
- **Scope:** `npcmaul/dotfiles` Workflow System v1.1 (`PUBLIC` repository; 6 canonical skills, Option B Grill-Light & Checkpoint, Trust Stack).
- **Status:** Validated (Pending user manual `home-manager switch` activation)
- **Version:** `1.2.0`
- **Source / Provenance:** Phase 3 deterministic checks, non-activating Nix pure/impure builds, and independent Codex read-only review (`2026-11-28`).
- **Related Documents:** [`docs/workflow/00-INDEX.md`](../workflow/00-INDEX.md), [`docs/decisions/DECISION_LOG.md`](../decisions/DECISION_LOG.md), [`skills/publication-gate/SKILL.md`](../../skills/publication-gate/SKILL.md).
- **Maintenance:** Update whenever new requirements, skills, or audit cycles occur.

---

## 1. Requirements & Domain Traceability Matrix

| Requirement / Domain | Documented In | Operationalized By (Skill / Config / Template) |
|---|---|---|
| **Layer 1: Global Instructions** | [`home/AGENTS.md`](../../home/AGENTS.md) | [`home.nix`](../../home.nix), [`HARNESS_COMPATIBILITY_MATRIX.md`](../compatibility/HARNESS_COMPATIBILITY_MATRIX.md) |
| **Domain A: Foundations** | [`01-FOUNDATIONS.md`](../workflow/01-FOUNDATIONS.md) | [`home/AGENTS.md`](../../home/AGENTS.md) Section 9 |
| **Domain B: Intent & Planning** | [`02-INTENT-AND-PLANNING.md`](../workflow/02-INTENT-AND-PLANNING.md) | [`intent-and-contract`](../../skills/intent-and-contract/SKILL.md), [`INTENT_BRIEF.md`](../templates/INTENT_BRIEF.md) |
| **Domain C: Execution** | [`03-EXECUTION-AND-COLLABORATION.md`](../workflow/03-EXECUTION-AND-COLLABORATION.md) | [`repo-plan-and-execute`](../../skills/repo-plan-and-execute/SKILL.md), [`checkpoint-and-handoff`](../../skills/checkpoint-and-handoff/SKILL.md), [`EXECUTION_CONTRACT.md`](../templates/EXECUTION_CONTRACT.md), [`EXECUTOR_PLAN.md`](../templates/EXECUTOR_PLAN.md), [`CHECKPOINT.md`](../templates/CHECKPOINT.md), [`HANDOFF.md`](../templates/HANDOFF.md) |
| **Domain D: Collaboration** | [`03-EXECUTION-AND-COLLABORATION.md`](../workflow/03-EXECUTION-AND-COLLABORATION.md) | [`independent-review`](../../skills/independent-review/SKILL.md), [`INDEPENDENT_REVIEW.md`](../templates/INDEPENDENT_REVIEW.md) |
| **Domain E: Authority & Security** | [`04-AUTHORITY-AND-SECURITY.md`](../workflow/04-AUTHORITY-AND-SECURITY.md) | [`publication-gate`](../../skills/publication-gate/SKILL.md), [`audit_repo_hygiene.sh`](../../skills/publication-gate/scripts/audit_repo_hygiene.sh) |
| **Domain F: Engineering Quality** | [`05-ENGINEERING-AND-SKILLS.md`](../workflow/05-ENGINEERING-AND-SKILLS.md) | [`evidence-verification`](../../skills/evidence-verification/SKILL.md), [`scripts/validate_workflow.py`](../../scripts/validate_workflow.py) |
| **Domain G: Skill System** | [`05-ENGINEERING-AND-SKILLS.md`](../workflow/05-ENGINEERING-AND-SKILLS.md) | [`skills/`](../../skills/) (6 canonical skills + `home.nix` symlinks) |
| **Domain H: Knowledge & Memory** | [`06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md`](../workflow/06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md) | [`DECISION_LOG.md`](../decisions/DECISION_LOG.md), [`DECISION_RECORD.md`](../templates/DECISION_RECORD.md) |
| **Domain I: Git & Project Isolation** | [`06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md`](../workflow/06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md), [`WORKTREE.md`](../WORKTREE.md) | [`publication-gate`](../../skills/publication-gate/SKILL.md) |
| **Domain J: Continuous Improvement** | [`06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md`](../workflow/06-KNOWLEDGE-GIT-AND-IMPROVEMENT.md) | [`PROGRESS.md`](../PROGRESS.md), [`DECISION_LOG.md`](../decisions/DECISION_LOG.md) |
| **Contemporary Research Ledger** | [`CONTEMPORARY_WORKFLOW_RESEARCH.md`](../research/CONTEMPORARY_WORKFLOW_RESEARCH.md) | Cited across `01`–`06` and `HARNESS_COMPATIBILITY_MATRIX.md` |

---

## 2. Adversarial Review Checklist (Phase 5)

| Adversarial Question | Assessment & Safeguard | Evidence Location |
|---|---|---|
| Can a future agent misinterpret a proposal as permission? | **No.** All operational rules distinguish `Proposed`/`Historical` from `Accepted`/`User Decision`; `intent-and-contract` enforces epistemic classification. | [`01-FOUNDATIONS.md`](../workflow/01-FOUNDATIONS.md#2-epistemic-classification-vocabulary) |
| Can an agent execute an unauthorized commit or push? | **No.** `home/AGENTS.md` Section 6, `04-AUTHORITY-AND-SECURITY.md` approval matrix, and `publication-gate` require explicit action-specific approval. | [`04-AUTHORITY-AND-SECURITY.md`](../workflow/04-AUTHORITY-AND-SECURITY.md) |
| Can a skill cause unsafe actions? | **Mitigated.** Skills contain read-only hygiene scripts only; `publication-gate` stops on secrets without touching Git history; prose rules defer to OS/harness permissions. | [`skills/publication-gate/scripts/audit_repo_hygiene.sh`](../../skills/publication-gate/scripts/audit_repo_hygiene.sh) |
| Can a future agent recover the correct context? | **Yes.** `home/AGENTS.md` Section 9 points directly to `README.md` and `00-INDEX.md`; `DECISION_LOG.md` preserves ADRs chronologically. | [`home/AGENTS.md`](../../home/AGENTS.md) |
| Can stale documentation override newer decisions? | **No.** Precedence hierarchy places active human decisions and accepted ADRs above historical records; superseded records retain explicit `SUPERSEDED` markers. | [`02-INTENT-AND-PLANNING.md`](../workflow/02-INTENT-AND-PLANNING.md) |
| Are secrets or personal machine details exposed? | **Resolved.** Full Git history and working tree sanitized under Decision D-006 using privacy-preserving GitHub noreply commit metadata and parameterized Home Manager identity. | Section 3 & 4 below |
| Is the system unnecessarily complex? | **No.** Zero daemons, zero custom runtime engines, 6 focused skills, 6 cohesive domain guides, 7 concise templates. | [`DECISION_LOG.md`](../decisions/DECISION_LOG.md) (D-002, D-003, D-007) |
| Does it work without mandatory multi-agent coordination? | **Yes.** Single primary builder executes end-to-end; independent review is optional/sequential rather than requiring a multi-agent runtime. | [`03-EXECUTION-AND-COLLABORATION.md`](../workflow/03-EXECUTION-AND-COLLABORATION.md) |

---

## 3. Observed Validation & Security Gate Evidence (`2026-11-28`)

| Check | Scope | Result | Notes |
|---|---|---|---|
| **Structural Validator (`scripts/validate_workflow.py`)** | 29 Markdown files, 6 expected `SKILL.md` manifests, `home/AGENTS.md` (105 lines <= 120), metadata headers, repo-contained links & anchors, `home.nix` exposure | **PASS** | Enforces per-skill `SKILL.md` presence and repo-root link containment |
| **Hygiene Script** (`audit_repo_hygiene.sh`) | Unstaged/staged `git diff --check`, sensitive file patterns, token regexes, full-history `gitleaks` | **PASS** | 3 commits scanned by Gitleaks, 0 leaks; 0 trailing whitespace errors |
| **Full-History Privacy Audit** | `git log -p --all` regex & manual inspection of commit objects and author/committer metadata | **PASS** | Zero personal emails, local usernames, absolute `/home/<user>` paths, hardware models, or provider quota notes. *Note:* Codex flagged sibling reference name `agent-workspace` (already present in committed `5b2cfe0`) as `UNRESOLVED` for public visibility confirmation; kept intact without history rewrite. |
| **Nix / Home Manager Build (Pure & Impure, 6-Skill `home.nix`)** | Non-activating builds covering all 6 skills in `home.nix`: pure & `--impure` `.#homeConfigurations.default.activationPackage` | **PASS** | Both exited `0`; live `home-manager switch` intentionally deferred to owner |
| **Independent Codex Review (`task-988`)** | Sequential read-only review (`codex exec --sandbox read-only`) of v1.1 diff & untracked artifacts | **REMEDIATED** | Surfaced 2 `scripts/validate_workflow.py` hardening fixes (implemented), stale table timestamps (updated), and 1 `UNRESOLVED` sibling-name note (recorded above) |

---

## 4. Public Repository Privacy Remediation Summary

- **Nix Identity Separation:** `flake.nix` and `home.nix` now parameterize `username` and `homeDirectory` via `lib.mkHome` and `--impure` environment lookup rather than storing local host identity in Git; `.gitignore` ignores `local/` and `local.nix`.
- **Git Metadata Remediation:** Rewrote full commit history (`0` retained personal author/committer emails) using the privacy-preserving GitHub noreply identity (`npcmaul <171532778+npcmaul@users.noreply.github.com>`).
- **Content Remediation:** Sanitized historical milestone logs, removed workstation hardware and provider quota notes, and purged unreachable historical objects via reflog expiration and aggressive GC.
