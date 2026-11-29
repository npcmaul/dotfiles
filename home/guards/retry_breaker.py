#!/usr/bin/env python3
"""Deterministic MAX_RETRIES=3 circuit breaker for verification gates.

Tracks consecutive failures per (task, gate) key in a local JSON state file.
Exit codes:
  0 -> healthy / reset / below threshold on status
  2 -> failure recorded, retries remaining
  3 -> CIRCUIT_OPEN (failures >= max_retries; stop looping and escalate)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import sys
from typing import Any

DEFAULT_MAX_RETRIES = 3
DEFAULT_STATE_FILE = pathlib.Path.home() / ".local" / "share" / "agent-ops" / "retries.json"


def resolve_state_file(raw: str | None) -> pathlib.Path:
    if raw:
        return pathlib.Path(raw).expanduser()
    env_path = os.environ.get("AGENT_OPS_RETRY_FILE")
    if env_path:
        return pathlib.Path(env_path).expanduser()
    return DEFAULT_STATE_FILE


def load_state(path: pathlib.Path) -> dict[str, Any]:
    if not path.is_file():
        return {"entries": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("entries"), dict):
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return {"entries": {}}


def save_state(path: pathlib.Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def make_key(task: str, gate: str) -> str:
    return f"{task}::{gate}"


def record_fail(
    state_file: pathlib.Path,
    task: str,
    gate: str,
    reason: str = "",
    max_retries: int = DEFAULT_MAX_RETRIES,
) -> tuple[dict[str, Any], int]:
    state = load_state(state_file)
    key = make_key(task, gate)
    prev = state["entries"].get(key, {})
    failures = int(prev.get("failures", 0)) + 1
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    circuit_open = failures >= max_retries
    entry = {
        "task": task,
        "gate": gate,
        "failures": failures,
        "max_retries": max_retries,
        "status": "CIRCUIT_OPEN" if circuit_open else "RETRY_ALLOWED",
        "last_reason": reason[:300],
        "updated_utc": now,
    }
    state["entries"][key] = entry
    save_state(state_file, state)
    return entry, (3 if circuit_open else 2)


def record_pass(state_file: pathlib.Path, task: str, gate: str) -> tuple[dict[str, Any], int]:
    state = load_state(state_file)
    key = make_key(task, gate)
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    entry = {
        "task": task,
        "gate": gate,
        "failures": 0,
        "status": "PASS",
        "updated_utc": now,
    }
    state["entries"][key] = entry
    save_state(state_file, state)
    return entry, 0


def get_status(
    state_file: pathlib.Path,
    task: str,
    gate: str,
    max_retries: int = DEFAULT_MAX_RETRIES,
) -> tuple[dict[str, Any], int]:
    state = load_state(state_file)
    key = make_key(task, gate)
    entry = state["entries"].get(
        key,
        {"task": task, "gate": gate, "failures": 0, "max_retries": max_retries, "status": "HEALTHY"},
    )
    failures = int(entry.get("failures", 0))
    limit = int(entry.get("max_retries", max_retries))
    return entry, (3 if failures >= limit else 0)


def reset_entries(state_file: pathlib.Path, task: str, gate: str | None = None) -> tuple[dict[str, Any], int]:
    state = load_state(state_file)
    entries = state["entries"]
    removed = 0
    if gate:
        if make_key(task, gate) in entries:
            del entries[make_key(task, gate)]
            removed = 1
    else:
        prefix = f"{task}::"
        for k in [k for k in entries if k.startswith(prefix)]:
            del entries[k]
            removed += 1
    save_state(state_file, state)
    return {"task": task, "gate": gate, "removed": removed, "status": "RESET"}, 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-file", default=None, help="Override JSON retry state path")
    sub = parser.add_subparsers(dest="command", required=True)

    p_fail = sub.add_parser("record-fail")
    p_fail.add_argument("--task", required=True)
    p_fail.add_argument("--gate", required=True)
    p_fail.add_argument("--reason", default="")
    p_fail.add_argument("--max-retries", type=int, default=DEFAULT_MAX_RETRIES)

    p_pass = sub.add_parser("record-pass")
    p_pass.add_argument("--task", required=True)
    p_pass.add_argument("--gate", required=True)

    p_status = sub.add_parser("status")
    p_status.add_argument("--task", required=True)
    p_status.add_argument("--gate", required=True)
    p_status.add_argument("--max-retries", type=int, default=DEFAULT_MAX_RETRIES)

    p_reset = sub.add_parser("reset")
    p_reset.add_argument("--task", required=True)
    p_reset.add_argument("--gate", default=None)

    args = parser.parse_args(argv)
    state_file = resolve_state_file(args.state_file)

    if args.command == "record-fail":
        payload, code = record_fail(state_file, args.task, args.gate, args.reason, args.max_retries)
    elif args.command == "record-pass":
        payload, code = record_pass(state_file, args.task, args.gate)
    elif args.command == "status":
        payload, code = get_status(state_file, args.task, args.gate, args.max_retries)
    else:
        payload, code = reset_entries(state_file, args.task, args.gate)

    print(json.dumps(payload))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
