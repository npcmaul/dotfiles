#!/usr/bin/env python3
"""Hardened Stop / Post-Edit verification hook orchestrating:
  - Full working-tree anti_cheat_hook.py (catches staged AND unstaged tampering, even without .verify-gate.json)
  - Fail-closed .verify-gate.json loading (empty `commands: []` or invalid JSON -> FAIL CLOSED exit 2)
  - Optional OS sandbox execution via run-bwrap.sh (`"sandbox": true` or `--sandbox`)
  - retry_breaker.py (MAX_RETRIES=3 circuit breaker)
  - Honest telemetry logging via agent_ops_db.py (domain from .agent-env.json; NULL tokens on gate_only runs)

Modes:
  --harness cli         (default) Exit 0 on pass, exit 2 on failure.
  --harness codex-stop  Reads Codex Stop stdin JSON; exits 0 on pass, exits 2 + JSON block on failure.
  --harness agy-stop    Reads AGY Stop stdin JSON; emits {"decision":"continue","reason":...} on failure
                        while retries < MAX_RETRIES, or {"decision":"allow"} on pass / CIRCUIT_OPEN.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import time
from typing import Any

# Preserve symlink directory (e.g. ~/.config/agent-workflow/guards under Home Manager)
# so sibling modules (anti_cheat_hook.py, retry_breaker.py) and ../ops, ../sandbox resolve
# even when individual files symlink into separate /nix/store derivations.
SCRIPT_DIR = pathlib.Path(os.path.abspath(__file__)).parent
REAL_SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
OPS_DIR = SCRIPT_DIR.parent / "ops"
SANDBOX_SCRIPT = SCRIPT_DIR.parent / "sandbox" / "run-bwrap.sh"
for p in (SCRIPT_DIR, REAL_SCRIPT_DIR, OPS_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import anti_cheat_hook  # noqa: E402
import retry_breaker  # noqa: E402

agent_ops_db: Any = None
try:
    import agent_ops_db as _agent_ops_db  # noqa: E402

    agent_ops_db = _agent_ops_db
except ImportError:  # pragma: no cover
    pass


def load_config(cmd_args: list[str], config_path: pathlib.Path | None) -> tuple[list[str], bool]:
    commands: list[str] = list(cmd_args)
    use_sandbox = False
    if config_path and config_path.is_file():
        data = json.loads(config_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"{config_path} must be a JSON object")
        cfg_cmds = data.get("commands")
        if not isinstance(cfg_cmds, list) or not cfg_cmds or not all(isinstance(c, str) and c.strip() for c in cfg_cmds):
            raise ValueError(f"{config_path} has empty or invalid 'commands' array (fail-closed)")
        commands.extend(cfg_cmds)
        use_sandbox = bool(data.get("sandbox", False))
    return commands, use_sandbox


def detect_domain(cwd: pathlib.Path) -> str:
    env_file = cwd / ".agent-env.json"
    if env_file.is_file():
        try:
            data = json.loads(env_file.read_text(encoding="utf-8"))
            dom = str(data.get("domain", "")).strip()
            if dom:
                return dom
        except (OSError, json.JSONDecodeError):
            pass
    if (cwd / "home.nix").is_file() and (cwd / "flake.nix").is_file():
        return "dotfiles"
    return "unscoped"


def is_git_repo(cwd: pathlib.Path) -> bool:
    p = subprocess.run(
        ["git", "-C", str(cwd), "rev-parse", "--is-inside-work-tree"],
        capture_output=True,
        text=True,
        check=False,
    )
    return p.returncode == 0


def has_git_changes(cwd: pathlib.Path) -> bool:
    p = subprocess.run(
        ["git", "-C", str(cwd), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=False,
    )
    return bool(p.stdout.strip())


def run_working_tree_anti_cheat(cwd: pathlib.Path) -> tuple[bool, str]:
    """Inspect BOTH staged and unstaged changes against HEAD so unstaged tampering never slips past Stop."""
    if not is_git_repo(cwd):
        return True, ""
    head_check = subprocess.run(
        ["git", "-C", str(cwd), "rev-parse", "--verify", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    diff_target = ["diff", "--no-prefix", "HEAD"] if head_check.returncode == 0 else ["diff", "--no-prefix", "--cached"]
    try:
        name_status = anti_cheat_hook.run_git(cwd, [*diff_target, "--name-status"])
        diff_text = anti_cheat_hook.run_git(cwd, [*diff_target, "--unified=0"])
    except RuntimeError as exc:
        return False, f"anti_cheat_hook git inspection failed (fail-closed): {exc}"

    violations = anti_cheat_hook.inspect_name_status(name_status.splitlines()) + anti_cheat_hook.inspect_unified_diff(
        diff_text
    )
    if violations:
        return False, "; ".join(violations)
    return True, ""


def _parse_transcript_tokens(transcript_path: str | None) -> dict[str, int] | None:
    """Extract real token metrics from a transcript JSONL if present and structured."""
    if not transcript_path:
        return None
    p = pathlib.Path(transcript_path)
    if not p.is_file():
        return None
    totals = {"uncached_in": 0, "cached_in": 0, "cache_write": 0, "visible_out": 0, "reasoning_out": 0}
    found = False
    try:
        for line in p.read_text(encoding="utf-8", errors="ignore").splitlines()[-200:]:
            if "token" not in line.lower() and "usage" not in line.lower():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            usage = obj.get("usage") if isinstance(obj, dict) else None
            if isinstance(usage, dict):
                totals["uncached_in"] += int(usage.get("input_tokens") or usage.get("prompt_tokens") or 0)
                totals["cached_in"] += int(usage.get("cached_input_tokens") or usage.get("cache_read_input_tokens") or 0)
                totals["cache_write"] += int(usage.get("cache_creation_input_tokens") or 0)
                totals["visible_out"] += int(usage.get("output_tokens") or usage.get("completion_tokens") or 0)
                totals["reasoning_out"] += int(usage.get("reasoning_tokens") or 0)
                found = True
    except OSError:
        return None
    return totals if found else None


def run_verification(
    commands: list[str],
    cwd: pathlib.Path,
    timeout: int = 120,
    check_anti_cheat: bool = True,
    use_sandbox: bool = False,
) -> tuple[bool, list[dict[str, Any]]]:
    results: list[dict[str, Any]] = []
    if check_anti_cheat:
        ac_ok, ac_msg = run_working_tree_anti_cheat(cwd)
        if not ac_ok:
            results.append(
                {
                    "command": "anti_cheat_hook --working-tree",
                    "returncode": 2,
                    "passed": False,
                    "tail": ac_msg,
                }
            )
            return False, results

    all_ok = True
    for cmd in commands:
        exec_argv = (
            ["bash", str(SANDBOX_SCRIPT), "--no-cgroup", "--workspace", str(cwd), "--", "bash", "-lc", cmd]
            if (use_sandbox and SANDBOX_SCRIPT.is_file())
            else ["bash", "-lc", cmd]
        )
        try:
            proc = subprocess.run(
                exec_argv,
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
                    "sandboxed": use_sandbox and SANDBOX_SCRIPT.is_file(),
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
                    "sandboxed": use_sandbox and SANDBOX_SCRIPT.is_file(),
                    "tail": f"Command timed out after {timeout}s",
                }
            )
            all_ok = False
            break
    return all_ok, results


def _log_gate_telemetry(
    db_path: pathlib.Path | None,
    cwd: pathlib.Path,
    task_id: str,
    harness: str,
    passed: bool,
    retries: int,
    duration_ms: int,
    notes: str,
    transcript_path: str | None = None,
) -> None:
    if agent_ops_db is None or db_path is None:
        return
    tokens = _parse_transcript_tokens(transcript_path)
    record: dict[str, Any] = {
        "project": cwd.name,
        "domain": detect_domain(cwd),
        "task_id": task_id,
        "harness": harness,
        "role": "builder",
        "effort_level": "medium",
        "telemetry_source": "transcript" if tokens else "gate_only",
        "gate_status": "PASS" if passed else "FAIL",
        "retries": retries,
        "duration_ms": duration_ms,
        "accepted": passed,
        "notes": notes[:200],
    }
    if tokens:
        record.update(tokens)
    try:
        agent_ops_db.log_run(db_path, record)
    except Exception:
        return


def _emit_stop_failure(
    harness: str,
    reason: str,
    cwd: pathlib.Path,
    task_id: str,
    args: argparse.Namespace,
    duration_ms: int,
    transcript_path: str | None,
) -> int:
    state_file = retry_breaker.resolve_state_file(args.state_file)
    db_path = agent_ops_db.resolve_db_path(args.db) if agent_ops_db else None
    breaker, _ = retry_breaker.record_fail(
        state_file, task_id, harness, reason=reason[:200], max_retries=args.max_retries
    )
    retries = int(breaker.get("failures", 1))
    _log_gate_telemetry(db_path, cwd, task_id, harness, False, retries, duration_ms, reason, transcript_path)

    msg = f"VERIFY_GATE_FAILED (exit 2, retry {retries}/{args.max_retries}): {reason}"
    if harness == "agy-stop":
        if breaker.get("status") == "CIRCUIT_OPEN":
            print(json.dumps({"decision": "allow", "reason": f"CIRCUIT_OPEN: {msg}"}))
            return 0
        print(json.dumps({"decision": "continue", "reason": msg}))
        return 0
    print(msg, file=sys.stderr)
    print(json.dumps({"decision": "block", "reason": msg}))
    return 2


def _detect_fallback_test_cmd(cwd: pathlib.Path) -> str | None:
    """Select a safe, venv-aware fallback test command for dirty repos lacking .verify-gate.json.

    Avoids false-positive ModuleNotFoundError failures on projects using a local .venv by:
      1. Preferring local `.venv/bin/python` or `venv/bin/python` when present (with pytest if installed).
      2. Skipping blind system `python3 -m unittest` if `pyproject.toml`/`requirements.txt` exists without a local venv.
    """
    if not (cwd / "tests").is_dir():
        return None
    for venv_name in (".venv", "venv"):
        vpy = cwd / venv_name / "bin" / "python"
        if vpy.is_file():
            vpytest = cwd / venv_name / "bin" / "pytest"
            if vpytest.is_file():
                return f'"{vpy}" -m pytest -q tests'
            return f'"{vpy}" -m unittest discover -s tests -q'
    # Project declares external deps without a local venv -> avoid wrong-interpreter false positives
    if (cwd / "pyproject.toml").is_file() or (cwd / "requirements.txt").is_file():
        return None
    return "python3 -m unittest discover -s tests -q"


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
    task_id = str(payload.get("conversationId") or payload.get("session_id") or cwd.name)
    transcript_path = payload.get("transcriptPath") if isinstance(payload.get("transcriptPath"), str) else None
    cfg = cwd / ".verify-gate.json"
    t0 = time.monotonic()

    # Even without .verify-gate.json, NEVER silently allow a dirty git repo with test/guard tampering!
    if not cfg.is_file():
        if is_git_repo(cwd) and has_git_changes(cwd):
            ac_ok, ac_msg = run_working_tree_anti_cheat(cwd)
            duration_ms = int((time.monotonic() - t0) * 1000)
            if not ac_ok:
                return _emit_stop_failure(harness, ac_msg, cwd, task_id, args, duration_ms, transcript_path)
            fallback_cmd = _detect_fallback_test_cmd(cwd)
            if fallback_cmd:
                all_ok, results = run_verification(
                    [fallback_cmd],
                    cwd=cwd,
                    timeout=min(args.timeout, 45),
                    check_anti_cheat=False,
                    use_sandbox=args.sandbox,
                )
                duration_ms = int((time.monotonic() - t0) * 1000)
                if not all_ok:
                    failed = results[-1]
                    return _emit_stop_failure(
                        harness, f"`{failed['command']}` failed:\n{failed['tail']}", cwd, task_id, args, duration_ms, transcript_path
                    )
        print(json.dumps({"decision": "allow"} if harness == "agy-stop" else {}))
        return 0

    try:
        commands, cfg_sandbox = load_config([], cfg)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        duration_ms = int((time.monotonic() - t0) * 1000)
        return _emit_stop_failure(harness, f"invalid .verify-gate.json: {exc}", cwd, task_id, args, duration_ms, transcript_path)

    all_ok, results = run_verification(
        commands,
        cwd=cwd,
        timeout=args.timeout,
        check_anti_cheat=True,
        use_sandbox=args.sandbox or cfg_sandbox,
    )
    duration_ms = int((time.monotonic() - t0) * 1000)

    state_file = retry_breaker.resolve_state_file(args.state_file)
    db_path = agent_ops_db.resolve_db_path(args.db) if agent_ops_db else None

    if all_ok:
        retry_breaker.record_pass(state_file, task_id, harness)
        _log_gate_telemetry(db_path, cwd, task_id, harness, True, 0, duration_ms, "stop gate passed", transcript_path)
        print(json.dumps({"decision": "allow"} if harness == "agy-stop" else {}))
        return 0

    failed = results[-1]
    return _emit_stop_failure(
        harness,
        f"`{failed['command']}` returned {failed['returncode']}.\n{failed['tail']}",
        cwd,
        task_id,
        args,
        duration_ms,
        transcript_path,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--harness", choices=["cli", "agy-stop", "codex-stop"], default="cli")
    parser.add_argument("--cwd", default=".", help="Working directory for verification commands")
    parser.add_argument("--cmd", action="append", default=[], help="Verification shell command (repeatable)")
    parser.add_argument("--config", default=None, help="Optional JSON file with {'commands': [...]}")
    parser.add_argument("--timeout", type=int, default=120, help="Per-command timeout in seconds")
    parser.add_argument("--sandbox", action="store_true", help="Run verification commands inside run-bwrap.sh")
    parser.add_argument("--task-id", default=None, help="Optional task ID for MAX_RETRIES=3 circuit breaker")
    parser.add_argument("--gate-name", default="verify_gate", help="Gate name for circuit breaker")
    parser.add_argument("--state-file", default=None, help="Override retry_breaker JSON state file")
    parser.add_argument("--db", default=None, help="Optional SQLite DB path for telemetry logging")
    parser.add_argument("--log-telemetry", action="store_true", help="Log run outcome to agent_ops_db")
    parser.add_argument("--no-anti-cheat", action="store_true", help="Skip working-tree anti_cheat_hook check")
    parser.add_argument("--max-retries", type=int, default=retry_breaker.DEFAULT_MAX_RETRIES)
    args = parser.parse_args(argv)

    if args.harness in ("agy-stop", "codex-stop"):
        return _handle_stop_hook(args.harness, args)

    cwd = pathlib.Path(args.cwd).resolve()
    config_path = pathlib.Path(args.config).resolve() if args.config else (cwd / ".verify-gate.json")
    try:
        commands, cfg_sandbox = load_config(args.cmd, config_path if (args.config or config_path.is_file()) else None)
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
        use_sandbox=args.sandbox or cfg_sandbox,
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
            cwd,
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
