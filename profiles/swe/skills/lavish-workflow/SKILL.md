---
name: lavish-workflow
description: Enforce the deterministic Layer 2 Lavish Editor operating protocol - mandatory playbook input controls, single-session in-place revisions with data-lavish-revisions, poll vs reply feedback delivery, offline sandbox execution, and publication safety. Use whenever creating, revising, serving, or polling any Lavish HTML artifact.
license: MIT
---

# Lavish Editor Operating Protocol (Layer 2)

This companion contract supplements the upstream `lavish` skill (`lavish-axi@0.1.99`) for `swe` and `agent` repositories.

## 1. Playbook Gate Rule (Before Writing HTML)

Run `lavish-axi design` and every matching `lavish-axi playbook <id>` before authoring an artifact.
Whenever an artifact involves option selection, architecture decisions, plan approval, scope confirmation, triage tables, or multi-section review, you MUST open `lavish-axi playbook input` in addition to `plan`, `comparison`, `diagram`, or `table`.
Build every decision/plan artifact with:
- Leading `<!doctype html>` and zero root-prefixed (`/`) local asset paths.
- `data-lavish-annotate="off"` on `<html>` for decision/form pages (leave `"on"` for visual/UI layout reviews).
- Each decision wrapped in `<form data-lavish-question="<stable-id>">` using native controls (`radio`, `checkbox`, `select`, `textarea`) that update local state only, paired with one submit button calling `window.lavish.queuePrompt(...)`.
- A compact native `<button type="button">` ("Queue: Elaborate this section") on each major section calling `window.lavish.queuePrompt("Elaborate section <id> (<title>): ...", { tag: "elaborate", queueKey: "elab-<id>", text: "Elaborate: <title>", element: this.closest("section") })`.

## 2. Pre-Serve Contract Lint

Before opening or reloading any artifact in the browser, run the offline contract linter:
- First draft (`r1`): `lavish-lint --mode decision --require-elaborate .lavish/<artifact>.html` (or `--mode visual` for pure non-decision mockups).
- Revisions (`r2+`): `lavish-lint --mode decision --revision .lavish/<artifact>.html`.
Fix every exit-2 violation before invoking `lavish-axi <html-file>`.

## 3. Single-Session Lifecycle and Revision Policy

Maintain **1 living HTML artifact per workflow stage** under `.lavish/` (for example `.lavish/w2-design-review.html` or `.lavish/w3-architecture-plan.html`).
When applying reviewer feedback within the same stage, update that exact HTML file in-place so the session URL, `sessionStorage` state, and scroll position remain preserved.
On `r2+` revisions, embed `<script type="application/json" data-lavish-revisions>` (array of `{ id, label, timestamp, summary }`, max 6 entries) and mark edited or added blocks with `data-lavish-revision="<id>"`.
Create a separate HTML file only when starting an independent workflow stage or after the user explicitly ended the previous session via **Send & End**.
Keep `.lavish/` in `.gitignore` and use `lavish-axi export` when persisting a standalone copy into `docs/`.

## 4. Feedback Delivery Contract (`poll` vs `reply`)

Never leave reviewer queues stranded in the Lavish server:
- **Awaiting input (default):** Immediately after `lavish-axi <html-file>`, run `lavish-axi poll <html-file> --owner "<harness>-<session>"`.
- **After applying feedback and revising the HTML:** Run `lavish-axi poll <html-file> --owner "<harness>-<session>" --agent-reply "<concise summary>"` so the reply is posted and waiting resumes atomically.
- **Harness transport:** In Antigravity (`agy`), run `poll` via `run_command` with `BypassSandbox: true` and `WaitMsBeforeAsync: 500` (completion-aware background task; never use `nohup`, shell `&`, or `disown`). In Codex (`codex`), run `poll` attached in the foreground.
- **Terminal hand-back only:** Use `lavish-axi reply <html-file> --agent-reply "..."` ONLY when handing back a final non-interactive result without waiting for further browser feedback, followed by `lavish-axi end <html-file>` when concluding the review.
- **Session etiquette:** On `browser_disconnected`, ask the user whether to reopen or end and do neither uninvited. On `Send & End`, process the final feedback batch once, stop polling, and never pass `--reopen` uninvited.

## 5. Sandbox and Security Discipline

Read-only subcommands (`--help`, `design`, `playbook <id>`, `export`, `lavish-lint`) run offline inside the sandbox via `.agent-env/bin/lavish-axi` backed by `.agent-env/pkg/`.
Use `BypassSandbox: true` strictly for single localhost server commands (`lavish-axi <file>`, `poll`, `reply`, `end`, `stop`).
Keep `LAVISH_AXI_HOST=127.0.0.1` by default and never execute `lavish-axi share` without explicit user approval.
