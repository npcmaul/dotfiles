#!/usr/bin/env python3
"""Deterministic CRISP-DM data contract, cache-freshness, anti-leakage, and budget gates.

Pure Python stdlib core so it runs anywhere (and integrates cleanly with DuckDB / Polars pipelines).
"""

from __future__ import annotations

import hashlib
import json
import pathlib
from dataclasses import dataclass
from typing import Any, Iterable


@dataclass(frozen=True)
class ComputeBudget:
    max_rows: int = 5_000_000
    max_memory_mb: int = 4096
    max_runtime_sec: int = 300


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
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def verify_cache_freshness(manifest_path: pathlib.Path) -> tuple[bool, list[str]]:
    """Verify cached artifact exists and matches current raw input SHA256 digests."""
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


def check_anti_leakage(
    train_rows: Iterable[dict[str, Any]],
    test_rows: Iterable[dict[str, Any]],
    entity_key: str = "entity_id",
    time_key: str | None = "event_ts",
    forbidden_feature_cols: set[str] | None = None,
) -> tuple[bool, list[str]]:
    """Verify zero entity overlap, strict temporal cutoff, and absence of forbidden post-outcome columns."""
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
    budget: ComputeBudget = ComputeBudget(),
) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if row_count > budget.max_rows:
        errors.append(f"Row count {row_count} exceeds budget max_rows={budget.max_rows}")
    if est_memory_mb > budget.max_memory_mb:
        errors.append(f"Memory {est_memory_mb}MB exceeds budget max_memory_mb={budget.max_memory_mb}MB")
    if est_runtime_sec > budget.max_runtime_sec:
        errors.append(f"Runtime {est_runtime_sec}s exceeds budget max_runtime_sec={budget.max_runtime_sec}s")
    return (len(errors) == 0), errors
