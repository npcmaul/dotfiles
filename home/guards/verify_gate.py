#!/usr/bin/env python3
"""Deterministic Stop / Post-Edit verification hook returning exit code 2 on failure.

Usage:
  verify_gate.py --cmd "python3 -m unittest" [--cmd "git diff --check"]
  verify_gate.py --config .verify-gate.json

Exit codes:
  0 -> all verification commands passed
  2 -> one or more verification commands failed (blocking hook feedback on stderr)
"""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
from typing import Any

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import retry_breaker  # noqa: E402


def load_commands(cmd_args: list[str], config_path: pathlib.Path | None) -> list[str]:
    commands: list[str] = list(cmd_args)
    if config_path and config_path.is_file():
        data = json.loads(config_path.read_text(encoding="utf-8"))
        cfg_cmds = data.get("commands", [])
        if not isinstance(cfg_cmds, list) or not all(isinstance(c, str) for c in cfg_cmds):
            raise ValueError(f"Invalid 'commands' array in {config_path}")
        commands.extend(cfg_cmds)
    return commands


def run_verification(
    commands: list[str],
    cwd: pathlib.Path,
    timeout: int = 120,
) -> tuple[bool, list[dict[str, Any]]]:
    results: list[dict[str, Any]] = []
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cwd", default=".", help="Working directory for verification commands")
    parser.add_argument("--cmd", action="append", default=[], help="Verification shell command (repeatable)")
    parser.add_argument("--config", default=None, help="Optional JSON file with {'commands': [...]}")
    parser.add_argument("--timeout", type=int, default=120, help="Per-command timeout in seconds")
    parser.add_argument("--task-id", default=None, help="Optional task ID for MAX_RETRIES=3 circuit breaker")
    parser.add_argument("--gate-name", default="verify_gate", help="Gate name for circuit breaker")
    parser.add_argument("--state-file", default=None, help="Override retry_breaker JSON state file")
    parser.add_argument("--max-retries", type=int, default=retry_breaker.DEFAULT_MAX_RETRIES)
    args = parser.parse_args(argv)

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

    all_ok, results = run_verification(commands, cwd=cwd, timeout=args.timeout)
    breaker_state: dict[str, Any] | None = None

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

    summary = {"passed": all_ok, "checks": results, "breaker": breaker_state}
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
