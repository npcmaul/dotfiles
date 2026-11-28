---
name: intent-and-contract
description: Elicit user intent, separate facts from assumptions and decisions, detect instruction contradictions, classify risk, and define a bounded scout or ship Execution Contract before non-trivial work. Use before starting multi-file features, cross-repo tasks, ambiguous requests, or architecture changes. Do not use for trivial one-line edits or simple factual Q&A.
compatibility: Portable Markdown workflow skill compatible with any Agent Skills harness.
metadata:
  author: npcmaul
  version: "1.0.0"
---

# Intent Elicitation and Execution Contracting

Turn ambiguous or high-stakes requests into explicit, contradiction-free, risk-bounded contracts before making changes.

## Workflow

1. **Establish Epistemic Baseline (Read-Only First)**
   - Inspect target path, branch, `HEAD`, and `git status` before proposing edits.
   - Classify known inputs into:
     - **Verified Facts:** Directly observed paths, files, or command outputs.
     - **User Decisions:** Explicit authorizations granted in this session or `DECISION_LOG.md`.
     - **Assumptions:** Premises not yet confirmed (must be verified or asked).
     - **Proposals:** Draft docs (`Status: Proposed`) that carry **zero execution permission**.

2. **Detect Instruction Contradictions**
   - Check conflicts across user prompt, repository `AGENTS.md`, `DECISION_LOG.md`, and global `home/AGENTS.md`.
   - Apply precedence: Safety boundaries > Active explicit human decisions > Repo `AGENTS.md` / accepted ADRs > Global `home/AGENTS.md` > Proposals.
   - If irreconcilable conflict exists, **stop and surface both conflicting clauses** rather than guessing.

3. **Decompose Scope, Non-Goals, and Risk Tier**
   - Define what is **In Scope** and explicit **Non-Goals** (what must not be touched).
   - Classify risk (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) per `docs/workflow/02-INTENT-AND-PLANNING.md`.
   - Ask **one focused question** (or a tight multiple-choice set) if an unconfirmed assumption would cause wasted or irreversible work.

4. **Bind the Execution Contract**
   - Specify `Task Class`:
     - `scout`: strictly read-only (`write_paths` empty). Never self-escalate to `ship`.
     - `ship`: bounded write (`write_paths` explicitly enumerated; forbidden paths listed).
   - Define verifiable acceptance criteria paired with exact verification commands.
   - Set fail-closed stop conditions and retry limits (max 3 attempts total).

## References & Templates

- Intent Brief template: `~/Projects/github/npcmaul/dotfiles/docs/templates/INTENT_BRIEF.md`
- Execution Contract template: `~/Projects/github/npcmaul/dotfiles/docs/templates/EXECUTION_CONTRACT.md`
- Detailed policy: `~/Projects/github/npcmaul/dotfiles/docs/workflow/02-INTENT-AND-PLANNING.md`
