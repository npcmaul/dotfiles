#!/usr/bin/env python3
"""4-Layer Deterministic Evaluation Scaffold for AI Agent Architectures.

Compatible with both `python3 -m unittest` and `pytest`.
Layers:
  1. Tool/Schema contract validation
  2. Trajectory & action-order verification
  3. Grounding/provenance check against authoritative SQLite structured facts
  4. Budget, retry (MAX_RETRIES=3), and latency envelope enforcement
"""

from __future__ import annotations

import pathlib
import sqlite3
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class EvalEnvelope:
    max_retries: int = 3
    max_cost_usd: float = 0.25
    max_latency_ms: int = 15000


def eval_layer1_tool_contract(tool_calls: list[dict[str, Any]], allowed_tools: set[str]) -> list[str]:
    errors: list[str] = []
    for idx, call in enumerate(tool_calls):
        name = call.get("tool")
        args = call.get("args")
        if name not in allowed_tools:
            errors.append(f"L1[{idx}]: disallowed tool `{name}`")
        if not isinstance(args, dict):
            errors.append(f"L1[{idx}]: tool `{name}` args must be dict")
    return errors


def eval_layer2_trajectory(tool_calls: list[dict[str, Any]], required_order: list[str]) -> list[str]:
    seen = [c.get("tool") for c in tool_calls]
    cursor = 0
    for req in required_order:
        try:
            pos = seen.index(req, cursor)
        except ValueError:
            return [f"L2: required tool `{req}` missing or out of order in {seen}"]
        cursor = pos + 1
    return []


def eval_layer3_grounding(conn: sqlite3.Connection, claims: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    for idx, claim in enumerate(claims):
        fact_id = claim.get("fact_id")
        row = conn.execute(
            """
            SELECT f.fact_id, f.epistemic_status, s.sha256
            FROM structured_facts f
            JOIN sources s ON s.source_id = f.source_id
            WHERE f.fact_id = ?
            """,
            (fact_id,),
        ).fetchone()
        if row is None:
            errors.append(f"L3[{idx}]: ungrounded claim referencing missing fact_id `{fact_id}`")
        elif not row[2]:
            errors.append(f"L3[{idx}]: source for `{fact_id}` lacks sha256 provenance hash")
    return errors


def eval_layer4_envelope(metrics: dict[str, Any], envelope: EvalEnvelope = EvalEnvelope()) -> list[str]:
    errors: list[str] = []
    if int(metrics.get("retries", 0)) > envelope.max_retries:
        errors.append(f"L4: retries {metrics.get('retries')} exceeds max_retries={envelope.max_retries}")
    if float(metrics.get("cost_usd", 0.0)) > envelope.max_cost_usd:
        errors.append(f"L4: cost_usd {metrics.get('cost_usd')} exceeds cap {envelope.max_cost_usd}")
    if int(metrics.get("latency_ms", 0)) > envelope.max_latency_ms:
        errors.append(f"L4: latency_ms {metrics.get('latency_ms')} exceeds cap {envelope.max_latency_ms}")
    return errors


def init_facts_db(db_path: pathlib.Path, schema_path: pathlib.Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.executescript(schema_path.read_text(encoding="utf-8"))
    return conn
