---
name: axi-tool-design
description: Design agent-ergonomic CLI tools and tool contracts following the 10 AXI (Agent eXperience Interface) principles to minimize token overhead and error loops. Use when designing, building, or refactoring CLI tools, agent tool schemas, or research harness commands.
license: MIT
---

# AXI Tool & CLI Design Standard

Apply the 10 AXI (Agent eXperience Interface, inspired by `kunchenguid/axi`) principles whenever building agent-facing CLI tools or tool wrappers in `agent` (or opt-in `swe`) projects.

## 1. The 10 AXI Principles

1. **Token-efficient output:** Keep agent-facing `stdout` compact (for example TOON or compact structured text) instead of verbose raw JSON dumps.
2. **Minimal default schemas:** Return 3-4 essential fields per list item by default (such as id, title, status) instead of dumping 10+ unused fields.
3. **Content truncation with escape hatch:** Truncate long text fields by default, print the total size, and provide an explicit `--full` flag to retrieve complete content.
4. **Pre-computed aggregates:** Include summary counts and pagination totals (for example `showing 20 of 847`) so the agent avoids extra round trips.
5. **Definitive empty states:** Print an explicit empty-state message such as `0 results` instead of ambiguous blank output.
6. **Structured errors and safe mutations:** Return structured errors with deterministic non-zero exit codes, never block on interactive prompts, fail loud on unknown flags, and default destructive or state-changing mutations to `--dry-run` or idempotent checks.
7. **Ambient context:** Keep session integrations lightweight and opt-in, pairing them with on-demand skills rather than dumping static manuals into global prompts.
8. **Content first:** Running a read-only tool with no arguments should show live status or primary data rather than a wall of help text.
9. **Contextual disclosure:** End outputs with concise, exact next-step command suggestions when follow-up actions exist.
10. **Consistent help:** Provide concise per-subcommand `--help` reference output on demand.

## 2. Dotfiles Contract Boundary

Keep strict, versioned JSON schemas for machine-to-machine APIs, inter-subrepo data contracts (`software` <-> `agent`), and deterministic verification gates (`verify_gate.py`, `agent_env.py`).
Apply compact or TOON formatting strictly to agent-facing CLI `stdout`, never breaking programmatic JSON parsers or schema tests.
