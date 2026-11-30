---
name: lavish-workflow
description: Enforce the deterministic Layer 2 Grilling-on-Lavish operating protocol across swe, agent, and ds - outcome-first selectable options pinned at the bottom (#grilling-frontier), in-place refinement (never sequential append bloat), mandatory playbook input controls, data-lavish-revisions, poll vs reply feedback delivery, and offline sandbox execution. Use whenever running W2/W3 grilling, planning, or creating/revising any Lavish HTML artifact.
license: MIT
---

# Grilling-on-Lavish Operating Protocol (Layer 2: `swe`, `agent`, `ds`)

This companion contract unifies Matt Pocock's Design-Tree Frontier (`grilling` backend) with Kun Chen's Lavish Editor (`lavish-axi@0.1.99` frontend) so the user operates seamlessly in the browser after a single initial terminal prompt.

## 1. Playbook Gate and Visual Standard Lock

Before writing or revising HTML, run `lavish-axi design` and every matching `lavish-axi playbook <id>`.
For every grilling, planning, comparison, triage, or pipeline-design artifact, you MUST open `lavish-axi playbook input` alongside `plan`, `comparison`, `diagram`, or `table`.
Preserve Lavish visual quality on every round:
- Leading `<!doctype html>`, `<html data-theme="luxury" data-lavish-annotate="off">` (leave annotate `"on"` only on visual/UI layout mockups), Tailwind v4 + DaisyUI v5 CDN fallback (or subject project design system), and `layout_safety_snippet` (`min-width: 0`, `overflow-wrap: anywhere`).
- Show, do not tell: render system architecture, decision trees, or CRISP-DM pipelines as clean inline SVG figures paired with compact cards and tables.
- Zero root-prefixed (`/`) local asset paths.

## 2. Canonical 3-Zone Layout and Outcome-First Options

Every Grilling-on-Lavish artifact under `.lavish/` (for example `.lavish/w2-grilling.html`) uses this exact 3-zone structure:
1. **Top Zone (Intent Brief & Live Design Tree):** Concise problem brief, round progress (`Round N | Settled: X | Open Frontier: Y`), and visual inline SVG showing settled vs open branches.
2. **Middle Zone (Living Architecture / Plan / Pipeline):** The synthesized, authoritative proposal translating the user's settled outcomes into concrete system/pipeline design.
Every major `<section>` in the Middle Zone MUST carry a compact native `<button type="button">` ("Queue: Elaborate this section") invoking `window.lavish.queuePrompt("Elaborate section <id> (<title>): ...", { tag: "elaborate", queueKey: "elab-<id>", text: "Elaborate: <title>", element: this.closest("section") })`.
3. **Bottom Zone (`<section id="grilling-frontier">`, ALWAYS last before `</main>`):** Presents ONLY the currently unblocked frontier questions as selectable native option cards (`<form data-lavish-question="<stable-id>">` with `radio`/`checkbox` choices, 1 clearly marked **Recommended** option, optional short note textarea) plus a single 1-click **"Queue All Frontier Answers"** button calling `window.lavish.queuePrompt(...)` once with the full selected batch.

**Outcome-First Question Rule:**
Ask questions strictly in terms of **outcomes, target users, urgency, acceptable trade-offs, risk tolerance, and success criteria** - NEVER ask raw implementation/component questions (database engines, frameworks, libraries) before intent is settled.
Translate settled user outcomes into technical architecture in the Middle Zone so the user validates visually rather than designing components from scratch.

## 3. Refinement, Never Sequential Addition (Anti-Bloat Contract)

Maintain **1 living HTML file per workflow stage** under `.lavish/`.
On every feedback round (`r2+`), **refine the existing artifact in-place**:
- Integrate settled answers directly into the relevant Middle Zone sections and inline SVG diagrams with sharper specificity.
- **Remove** every resolved question from `#grilling-frontier` (never leave answered questions or append "Round 2 Notes" / sequential changelog walls).
- Append one entry to `<script type="application/json" data-lavish-revisions>` (`{ id, label, timestamp, summary }`, max 6 entries) and mark only edited/added DOM blocks with `data-lavish-revision="<id>"`.
- When Open Frontier reaches `0`, replace `#grilling-frontier` choices with an **Approval Gate** ("All Decisions Settled - Approve Plan & Start Build") so the user clicks **Send & End**.

## 4. Pre-Serve Lint and Feedback Delivery (`poll` vs `reply`)

Before opening or reloading any artifact, run the offline contract linter:
- First draft (`r1`): `lavish-lint --mode grilling .lavish/<artifact>.html`.
- Revisions (`r2+`): `lavish-lint --mode grilling --revision .lavish/<artifact>.html`.
Fix every exit-2 violation before calling `lavish-axi <html-file>`.

Never leave browser queues stranded:
- **Awaiting input (default):** Immediately after `lavish-axi <html-file>`, run `lavish-axi poll <html-file> --owner "<harness>-<session>"`.
- **After revising the artifact:** Run `lavish-axi poll <html-file> --owner "<harness>-<session>" --agent-reply "<concise summary of refined sections and remaining frontier count>"`.
- **Harness transport:** In Antigravity (`agy`), run `poll` via `run_command` with `BypassSandbox: true` and `WaitMsBeforeAsync: 500` (tracked completion-aware background task; never `nohup`, shell `&`, or `disown`). In Codex (`codex`), run `poll` attached in the foreground.
- **Terminal hand-back only:** Use `lavish-axi reply` ONLY when returning a final non-interactive reply without further polling, followed by `lavish-axi end <html-file>`.
- On `browser_disconnected`, ask the user whether to reopen or end. On `Send & End`, consume the final batch once, stop polling, and never reopen uninvited.

## 5. Project-Layer Ownership, Sandbox, and Hygiene Discipline

`lavish-axi` is strictly isolated per Layer 2 project subrepo (never executed as a general profile-layer grilling loop):
- Only the Project-Layer agent running inside the owning subrepo's directory and dedicated tmux session (such as `tc-software` or `tc-agent`) may open, revise, or poll `.lavish/*.html`.
- Profile/coordinator agents outside a Layer 2 subrepo are blocked deterministically by `PreToolUse` (`agent_policy_guard.py`) and by the `.agent-env/bin/lavish-axi` CWD lock (`exit 2`), and cross-subrepo artifact paths (`../<sibling>/.lavish/...`) are denied.
- When `lavish-axi poll` is called without `--owner`, the shim automatically tags the listener with the active tmux session name (or project directory basename).
- Run read-only commands (`--help`, `design`, `playbook <id>`, `export`, `lavish-lint`) offline inside the sandbox via `.agent-env/bin/lavish-axi`.
- Reserve `BypassSandbox: true` strictly for localhost server commands (`lavish-axi <file>`, `poll`, `reply`, `end`, `stop`).
- Keep `.lavish/` in `.gitignore`, keep `LAVISH_AXI_HOST=127.0.0.1` by default, and never run `lavish-axi share` without explicit user approval.
