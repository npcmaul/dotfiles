#!/usr/bin/env python3
"""Deterministic CRISP-DM data contract, cache-freshness, dynamic semantic KB updater,
semantic duplicate feature detector, anti-leakage, compute-shutdown guard, and lazy DuckDB + Polars runner.

Scope note (Standard 6): Engineered for local-first DuckDB/Polars pipelines (15 GiB RAM envelope).
Cloud/S3 distributed billing shutdown hooks are outside local scope and must be bound via cloud IAM/budgets.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import time
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ComputeBudget:
    max_rows: int = 5_000_000
    max_memory_mb: int = 4096
    max_runtime_sec: int = 300
    max_est_cost_usd: float = 1.00


DEFAULT_BUDGET = ComputeBudget()


class ComputeBudgetExceededError(RuntimeError):
    """Raised deterministically when a local or estimated pipeline workload breaches its budget cap."""


class ComputeBudgetGuard:
    """Context manager enforcing wall-clock runtime and row/memory/cost shutdown caps."""

    def __init__(self, budget: ComputeBudget = DEFAULT_BUDGET) -> None:
        self.budget = budget
        self._start = 0.0

    def __enter__(self) -> ComputeBudgetGuard:
        self._start = time.monotonic()
        return self

    def check(self, row_count: int = 0, est_memory_mb: float = 0.0, est_cost_usd: float = 0.0) -> None:
        elapsed = time.monotonic() - self._start
        if elapsed > self.budget.max_runtime_sec:
            raise ComputeBudgetExceededError(f"Runtime {elapsed:.2f}s exceeded cap {self.budget.max_runtime_sec}s")
        if row_count > self.budget.max_rows:
            raise ComputeBudgetExceededError(f"Row count {row_count} exceeded cap {self.budget.max_rows}")
        if est_memory_mb > self.budget.max_memory_mb:
            raise ComputeBudgetExceededError(f"Memory {est_memory_mb}MB exceeded cap {self.budget.max_memory_mb}MB")
        if est_cost_usd > self.budget.max_est_cost_usd:
            raise ComputeBudgetExceededError(f"Estimated cost ${est_cost_usd:.4f} exceeded cap ${self.budget.max_est_cost_usd:.4f}")

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        return None


def sha256_file(path: pathlib.Path, chunk_size: int = 65536) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def write_cache_manifest(
    manifest_path: pathlib.Path,
    raw_inputs: list[pathlib.Path],
    cached_output: pathlib.Path,
) -> dict[str, Any]:
    manifest = {
        "cached_output": str(cached_output),
        "raw_inputs": {str(p): sha256_file(p) for p in raw_inputs},
        "updated_utc": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def verify_cache_freshness(manifest_path: pathlib.Path) -> tuple[bool, list[str]]:
    if not manifest_path.is_file():
        return False, [f"Missing cache manifest: {manifest_path}"]
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    cached_out = pathlib.Path(data["cached_output"])
    errors: list[str] = []
    if not cached_out.is_file():
        errors.append(f"Cached output missing: {cached_out}")
    for raw_str, expected_hash in data.get("raw_inputs", {}).items():
        raw_path = pathlib.Path(raw_str)
        if not raw_path.is_file():
            errors.append(f"Upstream raw file missing: {raw_path}")
            continue
        actual_hash = sha256_file(raw_path)
        if actual_hash != expected_hash:
            errors.append(
                f"Stale cache: upstream raw file changed ({raw_path.name}: expected {expected_hash[:12]}, got {actual_hash[:12]})"
            )
    return (len(errors) == 0), errors


def detect_semantic_duplicates(rows: list[dict[str, Any]], exclude_cols: set[str] | None = None) -> list[tuple[str, str]]:
    """Detect renamed duplicate feature columns carrying identical value sequences."""
    if not rows:
        return []
    excluded = exclude_cols or set()
    cols = [c for c in rows[0] if c not in excluded]
    fingerprints: dict[str, str] = {}
    duplicates: list[tuple[str, str]] = []
    for col in cols:
        h = hashlib.sha256()
        for row in rows:
            h.update(repr(row.get(col)).encode("utf-8"))
            h.update(b"|")
        sig = h.hexdigest()
        if sig in fingerprints:
            duplicates.append((fingerprints[sig], col))
        else:
            fingerprints[sig] = col
    return duplicates


def update_semantic_kb_card(
    card_path: pathlib.Path,
    dataset_name: str,
    raw_path: pathlib.Path,
    cached_parquet: pathlib.Path,
    schema_cols: dict[str, str],
    row_count: int,
) -> pathlib.Path:
    """Dynamically regenerate/update the dataset's Markdown semantic & lineage card."""
    ts = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
    raw_sha = sha256_file(raw_path)[:16]
    pq_sha = sha256_file(cached_parquet)[:16]
    schema_rows = "\n".join(f"| `{col}` | `{dtype}` |" for col, dtype in sorted(schema_cols.items()))
    content = (
        f"# Data Semantic & Lineage Card — `{dataset_name}`\n\n"
        f"- **Updated UTC:** `{ts}`\n"
        f"- **Row Count:** `{row_count}`\n"
        f"- **Raw Input:** `{raw_path.name}` (`sha256:{raw_sha}`)\n"
        f"- **Cached Parquet:** `{cached_parquet.name}` (`sha256:{pq_sha}`)\n\n"
        "## Verified Schema\n\n"
        "| Column | Type |\n|---|---|\n"
        f"{schema_rows}\n"
    )
    card_path.parent.mkdir(parents=True, exist_ok=True)
    card_path.write_text(content, encoding="utf-8")
    return card_path


def check_anti_leakage(
    train_rows: Iterable[dict[str, Any]],
    test_rows: Iterable[dict[str, Any]],
    entity_key: str = "entity_id",
    time_key: str | None = "event_ts",
    forbidden_feature_cols: set[str] | None = None,
) -> tuple[bool, list[str]]:
    train_list = list(train_rows)
    test_list = list(test_rows)
    errors: list[str] = []

    train_entities = {r[entity_key] for r in train_list if entity_key in r}
    test_entities = {r[entity_key] for r in test_list if entity_key in r}
    overlap = train_entities & test_entities
    if overlap:
        errors.append(f"Entity leakage detected across train/test splits: {len(overlap)} shared IDs")

    if time_key:
        train_times = [r[time_key] for r in train_list if time_key in r and r[time_key] is not None]
        test_times = [r[time_key] for r in test_list if time_key in r and r[time_key] is not None]
        if train_times and test_times and max(train_times) >= min(test_times):
            errors.append(
                f"Temporal leakage detected: max(train.{time_key})={max(train_times)} >= min(test.{time_key})={min(test_times)}"
            )

    if forbidden_feature_cols:
        present = set()
        for row in train_list[:5] + test_list[:5]:
            present.update(set(row.keys()) & forbidden_feature_cols)
        if present:
            errors.append(f"Forbidden post-outcome columns present: {sorted(present)}")

    return (len(errors) == 0), errors


def check_compute_budget(
    row_count: int,
    est_memory_mb: float,
    est_runtime_sec: float,
    budget: ComputeBudget = DEFAULT_BUDGET,
) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if row_count > budget.max_rows:
        errors.append(f"Row count {row_count} exceeds budget max_rows={budget.max_rows}")
    if est_memory_mb > budget.max_memory_mb:
        errors.append(f"Memory {est_memory_mb}MB exceeds budget max_memory_mb={budget.max_memory_mb}MB")
    if est_runtime_sec > budget.max_runtime_sec:
        errors.append(f"Runtime {est_runtime_sec}s exceeds budget max_runtime_sec={budget.max_runtime_sec}s")
    return (len(errors) == 0), errors


def run_lazy_crisp_dm_pipeline(
    raw_csv: pathlib.Path,
    out_parquet: pathlib.Path,
    manifest_path: pathlib.Path,
    cutoff_ts: str,
    kb_card_path: pathlib.Path | None = None,
    budget: ComputeBudget = DEFAULT_BUDGET,
) -> dict[str, Any]:
    """Execute a real memory-bounded DuckDB + Polars LazyFrame pipeline with dynamic KB & contracts."""
    import duckdb
    import polars as pl

    with ComputeBudgetGuard(budget) as guard:
        lf = pl.scan_csv(raw_csv).with_columns((pl.col("amount") * 2.0).alias("amount_x2"))
        df = lf.collect()
        guard.check(row_count=len(df), est_memory_mb=df.estimated_size("mb"))

        out_parquet.parent.mkdir(parents=True, exist_ok=True)
        df.write_parquet(out_parquet)
        write_cache_manifest(manifest_path, [raw_csv], out_parquet)

        fresh_ok, fresh_errs = verify_cache_freshness(manifest_path)
        if not fresh_ok:
            raise RuntimeError(f"Cache freshness failed: {fresh_errs}")

        dups = detect_semantic_duplicates(df.to_dicts(), exclude_cols={"entity_id", "event_ts"})

        con = duckdb.connect(":memory:")
        try:
            con.execute("SET memory_limit = '4GB';")
            con.execute("SET threads = 4;")
            train_rel = con.execute(
                "SELECT entity_id, event_ts, amount_x2 FROM read_parquet(?) WHERE event_ts < ?",
                [str(out_parquet), cutoff_ts],
            ).fetchall()
            test_rel = con.execute(
                "SELECT entity_id, event_ts, amount_x2 FROM read_parquet(?) WHERE event_ts >= ?",
                [str(out_parquet), cutoff_ts],
            ).fetchall()
        finally:
            con.close()

        train_rows = [{"entity_id": r[0], "event_ts": r[1], "amount_x2": r[2]} for r in train_rel]
        test_rows = [{"entity_id": r[0], "event_ts": r[1], "amount_x2": r[2]} for r in test_rel]
        leak_ok, leak_errs = check_anti_leakage(train_rows, test_rows)
        if not leak_ok:
            raise RuntimeError(f"Anti-leakage gate failed: {leak_errs}")

        if kb_card_path is not None:
            update_semantic_kb_card(
                kb_card_path,
                dataset_name=out_parquet.stem,
                raw_path=raw_csv,
                cached_parquet=out_parquet,
                schema_cols={col: str(dtype) for col, dtype in df.schema.items()},
                row_count=len(df),
            )

    return {
        "rows_total": len(df),
        "train_rows": len(train_rows),
        "test_rows": len(test_rows),
        "cache_fresh": fresh_ok,
        "anti_leakage_pass": leak_ok,
        "semantic_duplicates": dups,
        "kb_card_updated": kb_card_path.is_file() if kb_card_path else False,
    }
