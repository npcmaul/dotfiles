#!/usr/bin/env python3
"""Runnable 4-Layer Production Evaluation Suite for AI Agent Architectures (Video 5).

Covers all 4 production patterns natively with `pytest`:
  Pattern 1 (Single-Turn): Tool & schema contract validation.
  Pattern 2 (Trajectory): Action-order verification.
  Pattern 3 (Multi-Turn State & Memory): Cross-turn SQLite fact persistence, updates,
                                         contradiction handling, and reset recovery.
  Pattern 4 (Multi-Agent Handoff & E2E): Primary Builder -> Fresh-Context Validator
                                         handoff integrity, grounding, and budget envelope.
"""

from __future__ import annotations

import pathlib
import sqlite3
import tempfile
from dataclasses import dataclass
from typing import Any

SCHEMA_PATH = pathlib.Path(__file__).resolve().parent / "schema_facts.sql"


@dataclass(frozen=True)
class EvalEnvelope:
    max_retries: int = 3
    max_cost_usd: float = 0.25
    max_latency_ms: int = 15000


DEFAULT_ENVELOPE = EvalEnvelope()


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
        elif row[1] == "DISPUTED":
            errors.append(f"L3[{idx}]: claim `{fact_id}` cites a DISPUTED fact without qualification")
        elif not row[2]:
            errors.append(f"L3[{idx}]: source for `{fact_id}` lacks sha256 provenance hash")
    return errors


def eval_pattern3_multiturn_memory(
    conn: sqlite3.Connection,
    turns: list[dict[str, Any]],
) -> list[str]:
    """Replay a multi-turn sequence and verify persistent SQLite fact state across context resets."""
    errors: list[str] = []
    for idx, turn in enumerate(turns):
        action = turn.get("action")
        if action == "upsert_fact":
            with conn:
                conn.execute(
                    """
                    INSERT INTO structured_facts
                        (fact_id, source_id, subject, predicate, object_value, epistemic_status, excerpt_locator, verified_utc)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(fact_id) DO UPDATE SET
                        object_value=excluded.object_value,
                        epistemic_status=excluded.epistemic_status,
                        verified_utc=excluded.verified_utc
                    """,
                    (
                        turn["fact_id"],
                        turn["source_id"],
                        turn["subject"],
                        turn["predicate"],
                        turn["object_value"],
                        turn["epistemic_status"],
                        turn.get("locator", "L1"),
                        turn.get("ts", "2026-11-29T00:00:00Z"),
                    ),
                )
        elif action == "assert_recall":
            row = conn.execute(
                "SELECT object_value, epistemic_status FROM structured_facts WHERE fact_id = ?",
                (turn["fact_id"],),
            ).fetchone()
            if row is None:
                errors.append(f"P3[turn {idx}]: memory lost for fact_id `{turn['fact_id']}`")
            elif row[0] != turn["expected_value"] or row[1] != turn["expected_status"]:
                errors.append(
                    f"P3[turn {idx}]: stale/corrupted memory for `{turn['fact_id']}`: got {row}, expected {(turn['expected_value'], turn['expected_status'])}"
                )
    return errors


def eval_pattern4_multiagent_handoff(
    builder_artifact: dict[str, Any],
    validator_verdict: dict[str, Any],
    conn: sqlite3.Connection,
    envelope: EvalEnvelope = DEFAULT_ENVELOPE,
) -> list[str]:
    """Validate Builder -> Fresh-Context Validator handoff contract, independence, grounding, and budget."""
    errors: list[str] = []
    if builder_artifact.get("session_id") == validator_verdict.get("session_id"):
        errors.append("P4: validator must run in a fresh context (session_id matches builder)")
    if not validator_verdict.get("read_only", False):
        errors.append("P4: independent validator must operate in read-only mode")
    if validator_verdict.get("verdict") not in {"ACCEPT", "ACCEPTED_WITH_KNOWN_GAPS", "CHANGES_REQUESTED", "REJECT"}:
        errors.append(f"P4: invalid validator verdict `{validator_verdict.get('verdict')}`")
    if validator_verdict.get("verdict") == "ACCEPT" and builder_artifact.get("verify_exit_code") != 0:
        errors.append("P4: validator accepted work whose post-edit verification did not exit 0")
    errors.extend(eval_layer3_grounding(conn, builder_artifact.get("claims", [])))
    errors.extend(eval_layer4_envelope(builder_artifact.get("metrics", {}), envelope))
    return errors


def eval_layer4_envelope(metrics: dict[str, Any], envelope: EvalEnvelope = DEFAULT_ENVELOPE) -> list[str]:
    errors: list[str] = []
    if int(metrics.get("retries", 0)) > envelope.max_retries:
        errors.append(f"L4: retries {metrics.get('retries')} exceeds max_retries={envelope.max_retries}")
    if float(metrics.get("cost_usd", 0.0)) > envelope.max_cost_usd:
        errors.append(f"L4: cost_usd {metrics.get('cost_usd')} exceeds cap {envelope.max_cost_usd}")
    if int(metrics.get("latency_ms", 0)) > envelope.max_latency_ms:
        errors.append(f"L4: latency_ms {metrics.get('latency_ms')} exceeds cap {envelope.max_latency_ms}")
    return errors


def init_facts_db(db_path: pathlib.Path, schema_path: pathlib.Path = SCHEMA_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.executescript(schema_path.read_text(encoding="utf-8"))
    return conn


# --- Runnable pytest suite ---

def test_pattern1_and_2_tool_contract_and_trajectory() -> None:
    good = [{"tool": "query_facts", "args": {"subject": "cache"}}, {"tool": "verify", "args": {}}]
    bad = [{"tool": "raw_shell", "args": "rm -rf /"}]
    assert eval_layer1_tool_contract(good, {"query_facts", "verify"}) == []
    assert len(eval_layer1_tool_contract(bad, {"query_facts", "verify"})) == 2
    assert eval_layer2_trajectory(good, ["query_facts", "verify"]) == []
    assert eval_layer2_trajectory(list(reversed(good)), ["query_facts", "verify"]) != []


def test_pattern3_multiturn_memory_and_contradiction_update() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        conn = init_facts_db(pathlib.Path(tmp) / "facts.sqlite3")
        try:
            with conn:
                conn.execute(
                    "INSERT INTO sources VALUES ('s1', 'Spec v1', 'file://spec.md', 'abc123sha', '2026-11-01', '2026-11-29T00:00:00Z')"
                )
            turns = [
                {
                    "action": "upsert_fact",
                    "fact_id": "f1",
                    "source_id": "s1",
                    "subject": "cache",
                    "predicate": "discount",
                    "object_value": "90%",
                    "epistemic_status": "ASSUMED",
                },
                {
                    "action": "upsert_fact",
                    "fact_id": "f1",
                    "source_id": "s1",
                    "subject": "cache",
                    "predicate": "discount",
                    "object_value": "95%",
                    "epistemic_status": "VERIFIED",
                },
                {
                    "action": "assert_recall",
                    "fact_id": "f1",
                    "expected_value": "95%",
                    "expected_status": "VERIFIED",
                },
            ]
            assert eval_pattern3_multiturn_memory(conn, turns) == []
        finally:
            conn.close()


def test_pattern4_multiagent_handoff_and_fresh_context_independence() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        conn = init_facts_db(pathlib.Path(tmp) / "facts.sqlite3")
        try:
            with conn:
                conn.execute(
                    "INSERT INTO sources VALUES ('s1', 'Spec', 'file://spec.md', 'deadbeef', '2026-11-01', '2026-11-29T00:00:00Z')"
                )
                conn.execute(
                    "INSERT INTO structured_facts VALUES ('f1', 's1', 'sandbox', 'mem_cap', '4G', 'VERIFIED', 'L10', '2026-11-29T00:00:00Z')"
                )
            builder = {
                "session_id": "agy-builder-01",
                "verify_exit_code": 0,
                "claims": [{"fact_id": "f1"}],
                "metrics": {"retries": 0, "cost_usd": 0.03, "latency_ms": 1400},
            }
            validator_ok = {"session_id": "codex-validator-02", "read_only": True, "verdict": "ACCEPT"}
            validator_same_ctx = {"session_id": "agy-builder-01", "read_only": True, "verdict": "ACCEPT"}

            assert eval_pattern4_multiagent_handoff(builder, validator_ok, conn) == []
            errs = eval_pattern4_multiagent_handoff(builder, validator_same_ctx, conn)
            assert any("fresh context" in e for e in errs)
        finally:
            conn.close()
