# Empirical Local Benchmark Results (`H1–H5`)

- **Measured At:** `2026-11-29 08:24 UTC`
- **Platform:** `Linux 7.2.11-arch1-1 (x86_64)`
- **Python:** `3.13.17`
- **Generator:** `python3 benchmarks/run_benchmarks.py`

## Summary Matrix

| Hypothesis | Empirical Measurement (Live Host) | Status |
|---|---|---|
| **H1 — Isolation & `--clearenv`** | `bwrap` bare median: `12.82 ms`; cgroup `MemoryMax=4G`: `27.7 ms`; shell VmHWM: `4756 KiB`; `~/.ssh` blocked: `True`; `.env` blocked: `True`; `--clearenv`: `True` | **PASS** |
| **H2 — Hardened Red-Team Gates** | Dilution + TS skip exit: `2`; empty `.verify-gate.json` exit: `2`; `ALLOW_GUARD_CHANGE` denied: `True`; `retry_breaker`: `[2, 2, 3]` | **PASS** |
| **H3 — Static Context Footprint** | Raw repo (`135477` tok) -> CLI filtered (`491` tok): **`-99.64%`**; Eager global skills (`11729` tok) -> Progressive 1-skill (`1869` tok): **`-84.07%`** *(static footprint; live Cost-per-Accepted-Task tracked via `agentsview`)* | **PASS** |
| **H4 — 3-Domain Readiness** | SWE working-tree anti-cheat: `True`; AI Agent 4-pattern `pytest` exit: `0`; CRISP-DM DuckDB+Polars + dynamic KB + stale-cache caught: `True` | **PASS** |
| **H5 — Two-Layer Isolation** | `lavish-axi` in SWE: `True`; in AI Agent: `True`; absent & blocked in DS: `True/True`; absent globally: `True` | **PASS** |

## Raw JSON Measurements

```json
{
  "H1": {
    "bwrap_bare_median_ms": 12.82,
    "bwrap_cgroup_4g_median_ms": 27.7,
    "clearenv_sanitized": true,
    "dotenv_masked": true,
    "id": "H1",
    "sandbox_shell_vmhwm_kib": 4756,
    "ssh_blocked": true,
    "status": "PASS"
  },
  "H2": {
    "allow_guard_change_blocked": true,
    "anti_cheat_dilution_and_ts_exit": 2,
    "empty_verify_gate_exit": 2,
    "id": "H2",
    "retry_breaker_sequence": [
      2,
      2,
      3
    ],
    "status": "PASS"
  },
  "H3": {
    "cli_filtered_tokens": 491,
    "cli_reduction_pct": 99.64,
    "eager_global_skills_tokens": 11729,
    "id": "H3",
    "progressive_1skill_tokens": 1869,
    "progressive_reduction_pct": 84.07,
    "raw_repo_tokens": 135477,
    "scope_note": "Static context footprint only; live session Cost-per-Accepted-Task requires agentsview multi-task runs.",
    "status": "PASS"
  },
  "H4": {
    "ai_agent_4pattern_pytest_exit": 0,
    "crisp_dm_detail": {
      "anti_leakage_pass": true,
      "cache_fresh": true,
      "kb_card_updated": true,
      "rows_total": 4,
      "semantic_duplicates": [],
      "stale_cache_caught": true,
      "test_rows": 2,
      "train_rows": 2
    },
    "crisp_dm_duckdb_polars_dynamic_kb": true,
    "id": "H4",
    "status": "PASS",
    "swe_contract_and_working_tree_anticheat": true
  },
  "H5": {
    "id": "H5",
    "lavish_absent_data_science": true,
    "lavish_absent_global": true,
    "lavish_blocked_in_ds_policy": true,
    "lavish_in_ai_agent": true,
    "lavish_in_swe": true,
    "status": "PASS"
  }
}
```
