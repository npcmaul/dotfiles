# Agentic CRISP-DM Data Science Pipeline Template (Local-First)

Built for local-first analytical workflows on a 15 GiB RAM workstation using **DuckDB** (declaratively provisioned via `home.nix`) and **Polars lazy execution** (`scan_parquet` / `scan_csv`).

## 1. Core Pipeline Guardrails

1. **Lazy & Memory-Bounded Execution:**
   - Never eagerly load large tables with Pandas when DuckDB SQL or Polars `LazyFrame` suffices.
   - Enforce DuckDB memory limits (`SET memory_limit = '4GB'; SET threads = 4;`) so ZRAM/SSD swap thrashing never occurs.
2. **Markdown Semantic & Lineage Cards (`DATA_SEMANTIC_LINEAGE_CARD.md`):**
   - Every dataset or feature table carries a versioned Markdown card specifying grain, schema, upstream raw file SHA256, transformation script, leakage hazards, and cache-freshness rules.
3. **Deterministic Pre-Model Gates (`data_contract_and_gates.py`):**
   - **Cache Freshness Gate:** Hash raw upstream files before reading cached Parquet/feature outputs; fail closed if upstream raw data changed after cache generation.
   - **Anti-Data-Leakage Gate:** Assert zero entity ID overlap between train/val/test splits AND strict temporal ordering (`max(train.ts) < min(test.ts)`) for time-series splits.
   - **Compute & Budget Cap Gate:** Enforce explicit row/memory/runtime limits before launching training or hyperparameter sweeps.
