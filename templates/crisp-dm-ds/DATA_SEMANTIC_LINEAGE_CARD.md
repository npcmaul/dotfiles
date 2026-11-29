# Data Semantic & Lineage Card

- **Dataset / Feature Table:** `<dataset_name>`
- **CRISP-DM Phase:** `Data Understanding` | `Data Preparation` | `Modeling` | `Evaluation`
- **Owner / Repo:** `<owner>/<repo>`
- **Grain (Primary Key):** `<entity_id, event_ts>`
- **Target Variable:** `<target_col>` (measurement window: `<window>`)

## 1. Upstream Lineage & Cache Freshness

| Artifact | Path / URI | SHA256 | Updated UTC |
|---|---|---|---|
| Raw Input | `data/raw/<file>.parquet` | `<sha256>` | `<YYYY-MM-DDTHH:MM:SSZ>` |
| Cached Features | `data/processed/<features>.parquet` | `<sha256>` | `<YYYY-MM-DDTHH:MM:SSZ>` |
| Transform Script | `src/features/build_features.py` | `<git-sha>` | `<YYYY-MM-DDTHH:MM:SSZ>` |

- **Cache Policy:** Run `verify_cache_freshness()` before trusting any cached output; rebuild on raw SHA256 mismatch.

## 2. Schema & Data Contract

| Column | Type | Nullable | Domain / Constraint | Leakage Hazard |
|---|---|---|---|---|
| `entity_id` | `VARCHAR` | `NO` | Group split key | Must not cross train/test |
| `event_ts` | `TIMESTAMP` | `NO` | UTC monotonic | Strict temporal cutoff |
| `target` | `DOUBLE` | `NO` | `[0, 1]` | Exclude post-outcome features |

## 3. Compute & Budget Caps (15 GiB Host Envelope)

- **DuckDB Limits:** `SET memory_limit = '4GB'; SET threads = 4;`
- **Polars Mode:** `scan_parquet(...).collect(streaming=True)` (lazy only)
- **Max Runtime Budget:** `300s` per pipeline run; **Max Retries:** `3`
