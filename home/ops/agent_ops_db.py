#!/usr/bin/env python3
"""Local SQLite trace index and 5-metric token telemetry ledger (stdlib-only).

Stores lightweight local operational telemetry in ~/.local/share/agent-ops/telemetry.sqlite3
with zero background daemons. Tracks the 5 canonical token metrics plus gate diagnostics:
  uncached_in, cached_in, cache_write, visible_out, reasoning_out,
  gate_status, retries, duration_ms
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import json
import os
import pathlib
import sqlite3
from typing import Any

DEFAULT_DB = pathlib.Path.home() / ".local" / "share" / "agent-ops" / "telemetry.sqlite3"

# Default USD per 1M tokens (Gemini 4 Neon reference: 95% cached discount, 5x output vs fresh input)
DEFAULT_RATES_PER_M = {
    "uncached_in": 3.00,
    "cached_in": 0.15,
    "cache_write": 3.75,
    "visible_out": 15.00,
    "reasoning_out": 15.00,
}

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS telemetry_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_utc TEXT NOT NULL,
    project TEXT NOT NULL,
    domain TEXT NOT NULL,
    task_id TEXT NOT NULL,
    harness TEXT NOT NULL,
    role TEXT NOT NULL,
    effort_level TEXT NOT NULL CHECK (effort_level IN ('low', 'medium', 'high')),
    uncached_in INTEGER NOT NULL DEFAULT 0,
    cached_in INTEGER NOT NULL DEFAULT 0,
    cache_write INTEGER NOT NULL DEFAULT 0,
    visible_out INTEGER NOT NULL DEFAULT 0,
    reasoning_out INTEGER NOT NULL DEFAULT 0,
    gate_status TEXT NOT NULL DEFAULT 'PASS',
    retries INTEGER NOT NULL DEFAULT 0,
    duration_ms INTEGER NOT NULL DEFAULT 0,
    accepted INTEGER NOT NULL CHECK (accepted IN (0, 1)),
    est_cost_usd REAL NOT NULL DEFAULT 0.0,
    notes TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS trace_index (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_utc TEXT NOT NULL,
    workspace TEXT NOT NULL,
    task_id TEXT NOT NULL,
    artifact_path TEXT NOT NULL,
    commit_sha TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL,
    summary TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_runs_domain_effort ON telemetry_runs(domain, effort_level);
CREATE INDEX IF NOT EXISTS idx_traces_task ON trace_index(task_id, workspace);
"""


def resolve_db_path(raw: str | None) -> pathlib.Path:
    if raw:
        return pathlib.Path(raw).expanduser()
    env_db = os.environ.get("AGENT_OPS_DB")
    if env_db:
        return pathlib.Path(env_db).expanduser()
    return DEFAULT_DB


def _ensure_migrations(conn: sqlite3.Connection) -> None:
    cols = {row[1] for row in conn.execute("PRAGMA table_info(telemetry_runs)").fetchall()}
    if "gate_status" not in cols:
        conn.execute("ALTER TABLE telemetry_runs ADD COLUMN gate_status TEXT NOT NULL DEFAULT 'PASS'")
    if "retries" not in cols:
        conn.execute("ALTER TABLE telemetry_runs ADD COLUMN retries INTEGER NOT NULL DEFAULT 0")
    if "duration_ms" not in cols:
        conn.execute("ALTER TABLE telemetry_runs ADD COLUMN duration_ms INTEGER NOT NULL DEFAULT 0")


@contextlib.contextmanager
def connect_db(db_path: pathlib.Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(SCHEMA_SQL)
        _ensure_migrations(conn)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def estimate_cost_usd(
    uncached_in: int,
    cached_in: int,
    cache_write: int,
    visible_out: int,
    reasoning_out: int,
) -> float:
    r = DEFAULT_RATES_PER_M
    total = (
        uncached_in * r["uncached_in"]
        + cached_in * r["cached_in"]
        + cache_write * r["cache_write"]
        + visible_out * r["visible_out"]
        + reasoning_out * r["reasoning_out"]
    ) / 1_000_000.0
    return round(total, 6)


def log_run(db_path: pathlib.Path, record: dict[str, Any]) -> dict[str, Any]:
    ts = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    uncached_in = int(record.get("uncached_in", 0))
    cached_in = int(record.get("cached_in", 0))
    cache_write = int(record.get("cache_write", 0))
    visible_out = int(record.get("visible_out", 0))
    reasoning_out = int(record.get("reasoning_out", 0))
    retries = int(record.get("retries", record.get("retry_count", 0)))
    duration_ms = int(record.get("duration_ms", 0))
    gate_status = str(record.get("gate_status", "PASS" if record.get("accepted") else "FAIL"))
    cost = record.get("est_cost_usd")
    if cost is None:
        cost = estimate_cost_usd(uncached_in, cached_in, cache_write, visible_out, reasoning_out)

    with connect_db(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO telemetry_runs (
                ts_utc, project, domain, task_id, harness, role, effort_level,
                uncached_in, cached_in, cache_write, visible_out, reasoning_out,
                gate_status, retries, duration_ms, accepted, est_cost_usd, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ts,
                record["project"],
                record["domain"],
                record["task_id"],
                record.get("harness", "agy"),
                record.get("role", "builder"),
                record.get("effort_level", "medium"),
                uncached_in,
                cached_in,
                cache_write,
                visible_out,
                reasoning_out,
                gate_status,
                retries,
                duration_ms,
                1 if record.get("accepted") else 0,
                float(cost),
                record.get("notes", ""),
            ),
        )
        run_id = cur.lastrowid
    return {
        "id": run_id,
        "ts_utc": ts,
        "gate_status": gate_status,
        "retries": retries,
        "duration_ms": duration_ms,
        "est_cost_usd": float(cost),
        "status": "LOGGED",
    }


def generate_report(db_path: pathlib.Path, domain: str | None = None) -> dict[str, Any]:
    where = "WHERE domain = ?" if domain else ""
    params = (domain,) if domain else ()
    with connect_db(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT
                domain,
                effort_level,
                COUNT(*) AS total_runs,
                SUM(accepted) AS accepted_runs,
                SUM(uncached_in) AS sum_uncached_in,
                SUM(cached_in) AS sum_cached_in,
                SUM(cache_write) AS sum_cache_write,
                SUM(visible_out) AS sum_visible_out,
                SUM(reasoning_out) AS sum_reasoning_out,
                SUM(retries) AS sum_retries,
                SUM(CASE WHEN gate_status != 'PASS' THEN 1 ELSE 0 END) AS gate_failures,
                ROUND(AVG(duration_ms), 2) AS avg_duration_ms,
                SUM(est_cost_usd) AS total_cost_usd
            FROM telemetry_runs
            {where}
            GROUP BY domain, effort_level
            ORDER BY domain, effort_level
            """,
            params,
        ).fetchall()

    groups: list[dict[str, Any]] = []
    for row in rows:
        total_runs = int(row["total_runs"])
        accepted = int(row["accepted_runs"] or 0)
        uncached = int(row["sum_uncached_in"] or 0)
        cached = int(row["sum_cached_in"] or 0)
        total_in = uncached + cached
        total_cost = round(float(row["total_cost_usd"] or 0.0), 6)
        acceptance_rate = round(accepted / total_runs, 4) if total_runs else 0.0
        cache_hit_ratio = round(cached / total_in, 4) if total_in else 0.0
        cost_per_accepted = round(total_cost / accepted, 6) if accepted else None
        groups.append(
            {
                "domain": row["domain"],
                "effort_level": row["effort_level"],
                "total_runs": total_runs,
                "accepted_runs": accepted,
                "acceptance_rate": acceptance_rate,
                "cache_hit_ratio": cache_hit_ratio,
                "tokens": {
                    "uncached_in": uncached,
                    "cached_in": cached,
                    "cache_write": int(row["sum_cache_write"] or 0),
                    "visible_out": int(row["sum_visible_out"] or 0),
                    "reasoning_out": int(row["sum_reasoning_out"] or 0),
                },
                "retries": int(row["sum_retries"] or 0),
                "gate_failures": int(row["gate_failures"] or 0),
                "avg_duration_ms": float(row["avg_duration_ms"] or 0.0),
                "total_cost_usd": total_cost,
                "cost_per_accepted_task_usd": cost_per_accepted,
            }
        )
    return {"db": str(db_path), "groups": groups}


def index_trace(
    db_path: pathlib.Path,
    workspace: str,
    task_id: str,
    artifact_path: str,
    status: str,
    summary: str,
    commit_sha: str = "",
) -> dict[str, Any]:
    ts = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    with connect_db(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO trace_index (ts_utc, workspace, task_id, artifact_path, commit_sha, status, summary)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (ts, workspace, task_id, artifact_path, commit_sha, status, summary[:400]),
        )
        trace_id = cur.lastrowid
    return {"id": trace_id, "ts_utc": ts, "status": "INDEXED"}


def query_traces(db_path: pathlib.Path, query: str = "", limit: int = 20) -> list[dict[str, Any]]:
    like = f"%{query}%"
    with connect_db(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, ts_utc, workspace, task_id, artifact_path, commit_sha, status, summary
            FROM trace_index
            WHERE task_id LIKE ? OR summary LIKE ? OR workspace LIKE ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (like, like, like, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=None, help="Override SQLite DB path")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init")

    p_log = sub.add_parser("log")
    p_log.add_argument("--project", required=True)
    p_log.add_argument("--domain", choices=["agentic-swe", "ai-agent-arch", "crisp-dm-ds", "dotfiles"], required=True)
    p_log.add_argument("--task-id", required=True)
    p_log.add_argument("--harness", default="agy")
    p_log.add_argument("--role", choices=["builder", "validator"], default="builder")
    p_log.add_argument("--effort", choices=["low", "medium", "high"], default="medium")
    p_log.add_argument("--uncached-in", type=int, default=0)
    p_log.add_argument("--cached-in", type=int, default=0)
    p_log.add_argument("--cache-write", type=int, default=0)
    p_log.add_argument("--visible-out", type=int, default=0)
    p_log.add_argument("--reasoning-out", type=int, default=0)
    p_log.add_argument("--gate-status", default="PASS")
    p_log.add_argument("--retries", type=int, default=0)
    p_log.add_argument("--duration-ms", type=int, default=0)
    p_log.add_argument("--accepted", type=int, choices=[0, 1], required=True)
    p_log.add_argument("--cost-usd", type=float, default=None)
    p_log.add_argument("--notes", default="")

    p_rep = sub.add_parser("report")
    p_rep.add_argument("--domain", default=None)

    p_idx = sub.add_parser("index-trace")
    p_idx.add_argument("--workspace", required=True)
    p_idx.add_argument("--task-id", required=True)
    p_idx.add_argument("--artifact", required=True)
    p_idx.add_argument("--status", required=True)
    p_idx.add_argument("--summary", required=True)
    p_idx.add_argument("--commit", default="")

    p_q = sub.add_parser("query-traces")
    p_q.add_argument("--query", default="")
    p_q.add_argument("--limit", type=int, default=20)

    args = parser.parse_args(argv)
    db_path = resolve_db_path(args.db)

    if args.command == "init":
        with connect_db(db_path):
            pass
        print(json.dumps({"db": str(db_path), "status": "INITIALIZED"}))
        return 0
    if args.command == "log":
        res = log_run(
            db_path,
            {
                "project": args.project,
                "domain": args.domain,
                "task_id": args.task_id,
                "harness": args.harness,
                "role": args.role,
                "effort_level": args.effort,
                "uncached_in": args.uncached_in,
                "cached_in": args.cached_in,
                "cache_write": args.cache_write,
                "visible_out": args.visible_out,
                "reasoning_out": args.reasoning_out,
                "gate_status": args.gate_status,
                "retries": args.retries,
                "duration_ms": args.duration_ms,
                "accepted": bool(args.accepted),
                "est_cost_usd": args.cost_usd,
                "notes": args.notes,
            },
        )
        print(json.dumps(res))
        return 0
    if args.command == "report":
        print(json.dumps(generate_report(db_path, domain=args.domain), indent=2))
        return 0
    if args.command == "index-trace":
        res = index_trace(db_path, args.workspace, args.task_id, args.artifact, args.status, args.summary, args.commit)
        print(json.dumps(res))
        return 0

    print(json.dumps(query_traces(db_path, query=args.query, limit=args.limit), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
