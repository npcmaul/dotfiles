# 20-Task Empirical Effort Sweep Protocol

Measure **Cost-per-Accepted-Task** = `total_cost_usd / accepted_tasks` across 20 representative tasks comparing `medium` (default) vs. `high` (escalation) reasoning effort on a single model session.

## 1. Experimental Rules

1. **Single-Model Integrity:** Hold model fixed across the sweep to avoid cold cache writes.
2. **Static Prefix Parity:** Keep `home/AGENTS.md` and project `AGENTS.md` static and append-only.
3. **Binary Acceptance Oracle:** A task is `accepted=1` only if its deterministic `verify_gate.py` suite exits `0` without anti-cheating violations (`anti_cheat_hook.py` exit `0`) within `MAX_RETRIES=3`.
4. **Escalation Rule to Validate:** Run `medium` first; compare against (a) pure `high` and (b) `medium -> high` on gate failure.

## 2. Task Distribution (20 Tasks Total)

- **8 Agentic SWE Tasks** (`swe-01`..`swe-08`): bug fixes, refactors, CLI tests, schema migrations.
- **6 AI Agent Architecture Tasks** (`agt-01`..`agt-06`): SQLite fact store queries, retrieval routing, tool contract evals.
- **6 CRISP-DM Data Science Tasks** (`ds-01`..`ds-06`): DuckDB/Polars lazy aggregations, lineage card updates, anti-leakage checks.

## 3. Logging & Reporting via `agent_ops_db.py`

```bash
# Log one completed task run (all 5 token metrics)
~/.config/agent-workflow/ops/agent_ops_db.py log \
  --project thesis-companion --domain ai-agent-arch --task-id agt-01 \
  --harness agy --role builder --effort medium \
  --uncached-in 4200 --cached-in 48000 --cache-write 1200 \
  --visible-out 900 --reasoning-out 1800 \
  --retries 0 --gate-failures 0 --accepted 1

# Generate Cost-per-Accepted-Task & cache-hit report
~/.config/agent-workflow/ops/agent_ops_db.py report
```

## 4. Decision Criterion

Promote `medium` as default for a domain when:
- `cost_per_accepted_task_usd(medium) < cost_per_accepted_task_usd(high)`, AND
- `acceptance_rate(medium) >= 0.85` (or `medium -> high` escalation achieves `>= 0.95` at lower net cost than always-`high`).
