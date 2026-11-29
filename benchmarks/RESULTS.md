# Empirical Local Benchmark Results (`H1–H4`)

- **Measured At:** `2026-11-29 05:32 UTC`
- **Platform:** `Linux 7.2.11-arch1-1 (x86_64)`
- **Python:** `3.13.17`
- **Generator:** `python3 benchmarks/run_benchmarks.py`

## Summary Matrix

| Hypothesis | Empirical Measurement (Live Host) | Status |
|---|---|---|
| **H1 — Isolation & Safety** | `bwrap` bare median: `9.45 ms`; cgroup `MemoryMax=4G`: `23.89 ms`; shell VmHWM: `4868 KiB`; `~/.ssh` blocked: `True`; `.env` masked: `True` | **PASS** |
| **H2 — Exit-Code-2 & Breaker** | `anti_cheat_hook` exit: `2`; `verify_gate` fail exit: `2`; `retry_breaker` 3-fail sequence: `[2, 2, 3]` | **PASS** |
| **H3 — Token Footprint** | Raw repo (`59771` tok) -> CLI filtered (`871` tok): **`-98.54%`**; Eager context (`6246` tok) -> Progressive (`1470` tok): **`-76.46%`** | **PASS** |
| **H4 — 3-Domain Readiness** | SWE anti-cheat: `True`; AI Agent 4-layer `pytest` exit: `0`; CRISP-DM DuckDB+Polars lazy + stale-cache caught: `True` | **PASS** |

## Raw JSON Measurements

```json
{
  "H1": {
    "bwrap_bare_median_ms": 9.45,
    "bwrap_cgroup_4g_median_ms": 23.89,
    "dotenv_masked": true,
    "id": "H1",
    "sandbox_shell_vmhwm_kib": 4868,
    "ssh_blocked": true,
    "status": "PASS"
  },
  "H2": {
    "anti_cheat_exit": 2,
    "id": "H2",
    "retry_breaker_sequence": [
      2,
      2,
      3
    ],
    "status": "PASS",
    "verify_gate_fail_exit": 2
  },
  "H3": {
    "cli_filtered_tokens": 871,
    "cli_reduction_pct": 98.54,
    "eager_context_tokens": 6246,
    "id": "H3",
    "progressive_context_tokens": 1470,
    "progressive_reduction_pct": 76.46,
    "raw_repo_tokens": 59771,
    "status": "PASS"
  },
  "H4": {
    "ai_agent_4layer_pytest_exit": 0,
    "crisp_dm_detail": {
      "anti_leakage_pass": true,
      "cache_fresh": true,
      "rows_total": 4,
      "stale_cache_caught": true,
      "test_rows": 2,
      "train_rows": 2
    },
    "crisp_dm_duckdb_polars": true,
    "id": "H4",
    "status": "PASS",
    "swe_contract_and_anticheat": true
  }
}
```
