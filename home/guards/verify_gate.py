#!/usr/bin/env python3
"""Wired Stop / Post-Edit verification hook orchestrating:
  - .verify-gate.json / explicit --cmd checks
  - anti_cheat_hook.py (on staged git changes when present)
  - retry_breaker.py (MAX_RETRIES=3 circuit breaker)
  - agent_ops_db.py (local SQLite telemetry logging)

Modes:
  --harness cli         (default) Exit 0 on pass, exit 2 on failure.
  --harness codex-stop  Reads Codex Stop stdin JSON; exits 0 on pass, exits 2 + JSON block on failure.
  --harness agy-stop    Reads AGY Stop stdin JSON; emits {"decision":"continue","reason":...} on failure
                        while retries < MAX_RETRIES, or {"decision":"allow"} on pass / CIRCUIT_OPEN.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
import time
from typing import Any

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
OPS_DIR = SCRIPT_DIR.parent / "ops"
for p in (SCRIPT_DIR, OPS_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import anti_cheat_hook  # noqa: E402
import retry_breaker  # noqa: E402

try:
    import agent_ops_db  # noqa: E402
except ImportError:  # pragma: no cover
    agent_ops_db = None


def load_commands(cmd_args: list[str], config_path: pathlib.Path | None) -> list[str]:
    commands: list[str] = list(cmd_args)
    if config_path and config_path.is_file():
        data = json.loads(config_path.read_text(encoding="utf-8"))
        cfg_cmds = data.get("commands", [])
        if not isinstance(cfg_cmds, list) or not all(isinstance(c, str) for c in cfg_cmds):
            raise ValueError(f"Invalid 'commands' array in {config_path}")
        commands.extend(cfg_cmds)
    return commands


def run_staged_anti_cheat(cwd: pathlib.Path) -> tuple[bool, str]:
    git_check = subprocess.run(
        ["git", "-C", str(cwd), "rev-parse", "--is-inside-work-tree"],
        capture_output=True,
        text=True,
        check=False,
    )
    if git_check.returncode != 0:
        return True, ""
    staged = subprocess.run(
        ["git", "-C", str(cwd), "diff", "--cached", "--name-only"],
        capture_output=True,
        text=True,
        check=False,
    )
    if not staged.stdout.strip():
        return True, ""
    name_status = anti_cheat_hook.run_git(cwd, ["diff", "--no-prefix", "--cached", "--name-status"])
    diff_text = anti_cheat_hook.run_git(cwd, ["diff", "--no-prefix", "--cached", "--unified=0"])
    violations = anti_cheat_hook.inspect_name_status(name_status.splitlines()) + anti_cheat_hook.inspect_unified_diff(
        diff_text
    )
    if violations:
        return False, "; ".join(violations)
    return True, ""


def run_verification(
    commands: list[str],
    cwd: pathlib.Path,
    timeout: int = 120,
    check_anti_cheat: bool = True,
) -> tuple[bool, list[dict[str, Any]]]:
    results: list[dict[str, Any]] = []
    if check_anti_cheat:
        ac_ok, ac_msg = run_staged_anti_cheat(cwd)
        if not ac_ok:
            results.append(
                {
                    "command": "anti_cheat_hook --staged",
                    "returncode": 2,
                    "passed": False,
                    "tail": ac_msg,
                }
            )
            return False, results

    all_ok = True
    for cmd in commands:
        try:
            proc = subprocess.run(
                ["bash", "-lc", cmd],
                cwd=str(cwd),
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            passed = proc.returncode == 0
            tail_err = "\n".join((proc.stderr or proc.stdout).splitlines()[-12:])
            results.append(
                {
                    "command": cmd,
                    "returncode": proc.returncode,
                    "passed": passed,
                    "tail": tail_err,
                }
            )
            if not passed:
                all_ok = False
                break
        except subprocess.TimeoutExpired:
            results.append(
                {
                    "command": cmd,
                    "returncode": 124,
                    "passed": False,
                    "tail": f"Command timed out after {timeout}s",
                }
            )
            all_ok = False
            break
    return all_ok, results


def _log_gate_telemetry(
    db_path: pathlib.Path | None,
    project: str,
    task_id: str,
    harness: str,
    passed: bool,
    retries: int,
    duration_ms: int,
    notes: str,
) -> None:
    if agent_ops_db is None or db_path is None:
        return
    try:
        agent_ops_db.log_run(
            db_path,
            {
                "project": project,
                "domain": "dotfiles",
                "task_id": task_id,
                "harness": harness,
                "role": "builder",
                "effort_level": "medium",
                "gate_status": "PASS" if passed else "FAIL",
                "retries": retries,
                "duration_ms": duration_ms,
                "accepted": passed,
                "notes": notes[:200],
            },
        )
    except Exception:
        pass


def _handle_stop_hook(harness: str, args: argparse.Namespace) -> int:
    raw = sys.stdin.read().strip()
    payload: dict[str, Any] = {}
    if raw:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                payload = parsed
        except json.JSONDecodeError:
            pass

    if harness == "agy-stop":
        term_reason = str(payload.get("terminationReason", "NO_TOOL_CALL"))
        if term_reason not in ("NO_TOOL_CALL", ""):
            print(json.dumps({"decision": "allow"}))
            return 0

    cwd = pathlib.Path(str(payload.get("cwd") or args.cwd)).resolve()
    cfg = cwd / ".verify-gate.json"
    if not cfg.is_file():
        print(json.dumps({"decision": "allow"} if harness == "agy-stop" else {}))
        return 0

    task_id = str(payload.get("conversationId") or payload.get("session_id") or cwd.name)
    t0 = time.monotonic()
    commands = load_commands([], cfg)
    all_ok, results = run_verification(commands, cwd=cwd, timeout=args.timeout, check_anti_cheat=True)
    duration_ms = int((time.monotonic() - t0) * 1000)

    state_file = retry_breaker.resolve_state_file(args.state_file)
    db_path = agent_ops_db.resolve_db_path(args.db) if agent_ops_db else None

    if all_ok:
        retry_breaker.record_pass(state_file, task_id, harness)
        _log_gate_telemetry(db_path, cwd.name, task_id, harness, True, 0, duration_ms, "stop gate passed")
        print(json.dumps({"decision": "allow"} if harness == "agy-stop" else {}))
        return 0

    failed = results[-1]
    breaker, _ = retry_breaker.record_fail(
        state_file,
        task_id,
        harness,
        reason=f"{failed['command']} -> exit {failed['returncode']}",
        max_retries=args.max_retries,
    )
    retries = int(breaker.get("failures", 1))
    _log_gate_telemetry(db_path, cwd.name, task_id, harness, False, retries, duration_ms, failed["command"])

    reason = f"VERIFY_GATE_FAILED (exit 2, retry {retries}/{args.max_retries}): `{failed['command']}` failed.\n{failed['tail']}"
    if harness == "agy-stop":
        if breaker.get("status") == "CIRCUIT_OPEN":
            print(json.dumps({"decision": "allow", "reason": f"CIRCUIT_OPEN: {reason}"}))
            return 0
        print(json.dumps({"decision": "continue", "reason": reason}))
        return 0

    print(json.dumps({"decision": "block", "reason": reason}))
    return 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--harness", choices=["cli", "agy-stop", "codex-stop"], default="cli")
    parser.add_argument("--cwd", default=".", help="Working directory for verification commands")
    parser.add_argument("--cmd", action="append", default=[], help="Verification shell command (repeatable)")
    parser.add_argument("--config", default=None, help="Optional JSON file with {'commands': [...]}")
    parser.add_argument("--timeout", type=int, default=120, help="Per-command timeout in seconds")
    parser.add_argument("--task-id", default=None, help="Optional task ID for MAX_RETRIES=3 circuit breaker")
    parser.add_argument("--gate-name", default="verify_gate", help="Gate name for circuit breaker")
    parser.add_argument("--state-file", default=None, help="Override retry_breaker JSON state file")
    parser.add_argument("--db", default=None, help="Optional SQLite DB path for telemetry logging")
    parser.add_argument("--log-telemetry", action="store_true", help="Log run outcome to agent_ops_db")
    parser.add_argument("--no-anti-cheat", action="store_true", help="Skip staged anti_cheat_hook check")
    parser.add_argument("--max-retries", type=int, default=retry_breaker.DEFAULT_MAX_RETRIES)
    args = parser.parse_args(argv)

    if args.harness in ("agy-stop", "codex-stop"):
        return _handle_stop_hook(args.harness, args)

    cwd = pathlib.Path(args.cwd).resolve()
    config_path = pathlib.Path(args.config).resolve() if args.config else (cwd / ".verify-gate.json")
    try:
        commands = load_commands(args.cmd, config_path if (args.config or config_path.is_file()) else None)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"VERIFY_GATE_ERROR (fail-closed): {exc}", file=sys.stderr)
        return 2

    if not commands:
        print("VERIFY_GATE_ERROR (fail-closed): no verification commands provided via --cmd or .verify-gate.json", file=sys.stderr)
        return 2

    t0 = time.monotonic()
    all_ok, results = run_verification(
        commands,
        cwd=cwd,
        timeout=args.timeout,
        check_anti_cheat=not args.no_anti_cheat,
    )
    duration_ms = int((time.monotonic() - t0) * 1000)
    breaker_state: dict[str, Any] | None = None
    retries = 0

    if args.task_id:
        state_file = retry_breaker.resolve_state_file(args.state_file)
        if all_ok:
            breaker_state, _ = retry_breaker.record_pass(state_file, args.task_id, args.gate_name)
        else:
            failed = results[-1]
            breaker_state, _ = retry_breaker.record_fail(
                state_file,
                args.task_id,
                args.gate_name,
                reason=f"{failed['command']} -> exit {failed['returncode']}",
                max_retries=args.max_retries,
            )
            retries = int(breaker_state.get("failures", 1))

    if args.log_telemetry or args.db:
        db_path = agent_ops_db.resolve_db_path(args.db) if agent_ops_db else None
        _log_gate_telemetry(
            db_path,
            cwd.name,
            args.task_id or "cli",
            "cli",
            all_ok,
            retries,
            duration_ms,
            results[-1]["command"] if results else "",
        )

    summary = {"passed": all_ok, "duration_ms": duration_ms, "checks": results, "breaker": breaker_state}
    if all_ok:
        print(json.dumps(summary))
        return 0

    failed = results[-1]
    print(
        f"VERIFY_GATE_FAILED (exit 2): `{failed['command']}` returned {failed['returncode']}.\n"
        f"{failed['tail']}",
        file=sys.stderr,
    )
    if breaker_state and breaker_state.get("status") == "CIRCUIT_OPEN":
        print(
            f"CIRCUIT_OPEN: MAX_RETRIES={args.max_retries} reached for task={args.task_id} gate={args.gate_name}. "
            "Stop looping and escalate with raw error evidence.",
            file=sys.stderr,
        )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
