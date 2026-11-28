#!/usr/bin/env python3
"""Deterministic PreToolUse security & boundary policy guard across harnesses.

Supports stdin JSON payloads from:
  - Antigravity (agy): toolCall.{name,args} -> stdout {"decision": "deny", "reason": ...}
  - GitHub Copilot CLI: toolName/toolArgs (camelCase or Claude aliases) ->
      stdout {"permissionDecision": "deny", "permissionDecisionReason": ...}
  - Codex CLI: tool_name/tool_input -> stdout {"decision": "block", "reason": ...} (exit 2)

Enforces hard DENY boundaries only (fail-closed on malformed security checks or
explicit policy violations; allows routine work without spurious prompts).
"""

from __future__ import annotations

import argparse
import json
import os
import posixpath
import re
import shlex
import sys
from pathlib import Path
from typing import Any


SECRET_FILE_NAMES = {
    ".env",
    ".netrc",
    ".git-credentials",
    ".npmrc",
    ".pypirc",
    "id_rsa",
    "id_ed25519",
    "id_ecdsa",
    "id_dsa",
}

ALLOWED_ENV_EXAMPLES = {
    ".env.example",
    ".env.sample",
    ".env.template",
}

SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".jks", ".kdbx")

PROTECTED_HOME_SUBPATHS = (
    ".ssh/",
    ".gnupg/",
    ".aws/",
    ".codex/auth.json",
    ".copilot/config.json",
    ".config/gh/hosts.yml",
)

PROTECTED_SYSTEM_PREFIXES = (
    "/usr/share/omarchy",
    "/etc/mise",
    "/etc/systemd",
    "/boot",
)

PROTECTED_POLICY_SUBPATHS = (
    ".config/agent-workflow/guards",
)

SHELL_SEPARATORS = ("&&", "||", ";", "|", "\n")
WRAPPER_CMDS = {"command", "builtin", "nohup", "sudo", "doas"}

READ_ONLY_INSPECTORS = {
    "rg",
    "grep",
    "egrep",
    "fgrep",
    "ag",
    "git",
    "cat",
    "head",
    "tail",
    "sed",
    "awk",
    "python",
    "python3",
    "pytest",
    "nix",
    "home-manager",
}


def normalize_path(raw: str) -> str:
    """Expand ~ and normalize POSIX path segments without touching filesystem."""
    expanded = raw.strip()
    if not expanded:
        return ""
    if expanded == "~" or expanded.startswith("~/"):
        home = str(Path.home())
        expanded = home + expanded[1:]
    return posixpath.normpath(expanded)


def is_sensitive_path(raw_path: str) -> str | None:
    """Return denial reason if raw_path targets a secret, credential, or protected system dir."""
    norm = normalize_path(raw_path)
    if not norm:
        return None

    base = posixpath.basename(norm)
    lower_base = base.lower()

    if lower_base in ALLOWED_ENV_EXAMPLES:
        return None
    if lower_base in SECRET_FILE_NAMES or lower_base.startswith(".env."):
        return f"Access to sensitive secret/env file blocked: {raw_path}"
    if any(lower_base.endswith(sfx) for sfx in SECRET_SUFFIXES):
        return f"Access to private key/certificate file blocked: {raw_path}"

    home = posixpath.normpath(str(Path.home()))
    for sub in PROTECTED_HOME_SUBPATHS:
        target = f"{home}/{sub.rstrip('/')}"
        if norm == target or norm.startswith(target + "/"):
            return f"Access to credential store blocked: {raw_path}"

    for sys_dir in PROTECTED_SYSTEM_PREFIXES:
        if norm == sys_dir or norm.startswith(sys_dir + "/"):
            return f"Modification/access inside OS-managed directory blocked: {sys_dir}"

    return None


def is_write_protected_path(raw_path: str, tool_kind: str) -> str | None:
    """Stricter path check for writes/edits/deletions."""
    reason = is_sensitive_path(raw_path)
    if reason:
        return reason
    if tool_kind == "write":
        norm = normalize_path(raw_path)
        home = posixpath.normpath(str(Path.home()))
        for sub in PROTECTED_POLICY_SUBPATHS:
            target = f"{home}/{sub}"
            if norm == target or norm.startswith(target + "/"):
                return f"Self-modification of managed policy guards blocked: {raw_path}"
        if norm.startswith("/nix/store/"):
            return f"Writes to immutable Nix store blocked: {raw_path}"
    return None


def _split_shell_segments(command: str) -> list[list[str]]:
    """Split shell command conservatively into token lists per pipeline/compound segment."""
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|\n")
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        # Unclosed quotes/malformed shell string: split minimally on whitespace/newlines
        tokens = command.split()

    segments: list[list[str]] = []
    cur: list[str] = []
    for tok in tokens:
        if tok in {"&&", "||", ";", "|", "&", "\n"}:
            if cur:
                segments.append(cur)
                cur = []
        else:
            cur.append(tok)
    if cur:
        segments.append(cur)
    return segments


def _unwrap_cmd_tokens(tokens: list[str]) -> list[str]:
    """Strip leading env assignments and transparent command wrappers."""
    idx = 0
    while idx < len(tokens):
        tok = tokens[idx]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=.*", tok):
            idx += 1
            continue
        base = posixpath.basename(tok)
        if base in WRAPPER_CMDS:
            idx += 1
            while idx < len(tokens) and tokens[idx].startswith("-"):
                idx += 1
            continue
        if base == "env":
            idx += 1
            while idx < len(tokens) and (
                tokens[idx].startswith("-") or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=.*", tokens[idx])
            ):
                idx += 1
            continue
        if base == "timeout":
            idx += 1
            while idx < len(tokens) and tokens[idx].startswith("-"):
                idx += 1
            if idx < len(tokens) and re.match(r"^\d+[smhd]?$", tokens[idx]):
                idx += 1
            continue
        break
    return tokens[idx:]


def check_shell_segment(raw_tokens: list[str]) -> str | None:
    """Evaluate a single parsed command segment against hard DENY policies."""
    tokens = _unwrap_cmd_tokens(raw_tokens)
    if not tokens:
        return None

    exe = posixpath.basename(tokens[0])
    args = tokens[1:]

    # 1. Destructive / history-rewriting Git operations
    if exe == "git":
        # Strip leading global git flags (-C path, -c k=v, --git-dir=...) to find subcommand
        i = 0
        while i < len(args):
            a = args[i]
            if a in {"-C", "-c", "--git-dir", "--work-tree"}:
                i += 2
                continue
            if a.startswith("-"):
                i += 1
                continue
            break
        sub = args[i] if i < len(args) else ""
        sub_args = args[i + 1 :]
        if sub == "push":
            if any(
                a in {"--force", "-f", "--force-with-lease", "--mirror", "--delete"}
                or (not a.startswith("-") and a.startswith("+"))
                for a in sub_args
            ):
                return "Blocked: force-push or ref-deleting git push requires explicit out-of-band human action."
        elif sub == "reset" and "--hard" in sub_args:
            return "Blocked: `git reset --hard` destroys uncommitted work."
        elif sub == "clean":
            if any(a.startswith("-") and "f" in a[1:] for a in sub_args if not a.startswith("--")) or "--force" in sub_args:
                return "Blocked: `git clean -f` permanently deletes untracked work."
        elif sub == "filter-repo":
            return "Blocked: `git filter-repo` rewrites Git history."

    # 2. System package manager hazards (Arch / Omarchy short + long flags)
    if exe == "pacman":
        short_flags = "".join(a[1:] for a in args if a.startswith("-") and not a.startswith("--"))
        has_sync = "--sync" in args or "S" in short_flags
        has_refresh = "--refresh" in args or "y" in short_flags
        has_sysupgrade = "--sysupgrade" in args or "u" in short_flags
        has_remove = "--remove" in args or "R" in short_flags
        nodeps_count = args.count("--nodeps") + short_flags.count("d")

        if has_remove and nodeps_count >= 2:
            return "Blocked: `pacman -Rdd` / `--nodeps --nodeps` breaks dependency integrity."
        if has_sync and has_refresh and not has_sysupgrade:
            return "Blocked: partial upgrade (`pacman -Sy` / `--sync --refresh` without `-u`/`--sysupgrade`) is prohibited on Arch/Omarchy."

    # 3. Recursive / root / repository / policy deletion & protected writes
    if exe == "rm":
        has_rf = any(
            (a.startswith("-") and not a.startswith("--") and ("r" in a or "R" in a) and "f" in a)
            or a in {"--recursive", "--force"}
            for a in args
        )
        path_args = [a for a in args if not a.startswith("-")]
        for target in path_args:
            norm = normalize_path(target)
            home = posixpath.normpath(str(Path.home()))
            if norm in {"/", "/*", home, f"{home}/*", ".git"} or norm.endswith("/.git"):
                return f"Blocked: destructive removal target {target!r}."
            if has_rf and (norm in {".", "..", "~"} or norm.startswith("/etc") or norm.startswith("/usr")):
                return f"Blocked: dangerous recursive removal {target!r}."
            reason = is_write_protected_path(target, "write")
            if reason:
                return reason

    # 4. Protected paths referenced directly by mutating commands or reads
    mutating_fs_cmds = {"cp", "mv", "tee", "chmod", "chown", "truncate", "install", "ln"}
    if exe in mutating_fs_cmds:
        for arg in args:
            if not arg.startswith("-"):
                reason = is_write_protected_path(arg, "write")
                if reason:
                    return reason

    # Block direct shell reads of explicit secret stores when not using bounded code search
    if exe not in {"rg", "grep", "git"}:
        for idx_a, arg in enumerate(args):
            if arg.startswith("-"):
                continue
            # Handle simple `> /path` tokens left unsplit
            cleaned = arg.lstrip("><")
            if cleaned:
                reason = is_sensitive_path(cleaned)
                if reason:
                    # Only block system paths for mutating cmds, but block secret files/stores on all shell cmds
                    norm = normalize_path(cleaned)
                    if not any(norm == p or norm.startswith(p + "/") for p in PROTECTED_SYSTEM_PREFIXES):
                        return reason
                    if exe in mutating_fs_cmds or idx_a < len(args) and any(op in raw_tokens for op in {">", ">>"}):
                        return reason

    # Check shell redirections (`>`, `>>`) anywhere in unsplit segment
    for i, tok in enumerate(raw_tokens):
        if tok in {">", ">>", "&>"} and i + 1 < len(raw_tokens):
            reason = is_write_protected_path(raw_tokens[i + 1], "write")
            if reason:
                return reason
        elif tok.startswith((">", ">>")) and len(tok) > 1:
            target = tok.lstrip(">")
            reason = is_write_protected_path(target, "write")
            if reason:
                return reason

    return None


def evaluate_command(command: str) -> str | None:
    """Evaluate full shell command string across all segments."""
    if not command or not command.strip():
        return None
    # Detect command substitution patterns hiding destructive commands
    for sub_match in re.findall(r"\$\(([^)]+)\)|`([^`]+)`", command):
        inner = sub_match[0] or sub_match[1]
        for seg in _split_shell_segments(inner):
            reason = check_shell_segment(seg)
            if reason:
                return reason

    for seg in _split_shell_segments(command):
        reason = check_shell_segment(seg)
        if reason:
            return reason
    return None


def extract_tool_action(payload: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
    """Normalize harness payload into (harness_kind, tool_name, args_dict)."""
    if "toolCall" in payload and isinstance(payload["toolCall"], dict):
        tc = payload["toolCall"]
        return "agy", str(tc.get("name", "")), dict(tc.get("args") or {})

    if "toolName" in payload or "toolArgs" in payload:
        raw_args = payload.get("toolArgs", {})
        if isinstance(raw_args, str):
            try:
                parsed = json.loads(raw_args)
                raw_args = parsed if isinstance(parsed, dict) else {"command": raw_args}
            except json.JSONDecodeError:
                raw_args = {"command": raw_args}
        return "copilot", str(payload.get("toolName", "")), dict(raw_args or {})

    if "tool_name" in payload or "tool_input" in payload:
        raw_in = payload.get("tool_input", {})
        if not isinstance(raw_in, dict):
            raw_in = {}
        # Distinguish Claude/Copilot alias payload vs Codex payload cleanly
        harness = "copilot" if ("hook_event_name" not in payload and "permissionDecision" in str(payload)) else "codex"
        return harness, str(payload.get("tool_name", "")), dict(raw_in)

    return "unknown", "", {}


def evaluate_payload(payload: dict[str, Any], harness_override: str | None = None) -> tuple[str, str | None]:
    """Evaluate a normalized harness hook payload and return (harness, deny_reason_or_None)."""
    detected_harness, tool_name, args = extract_tool_action(payload)
    harness = harness_override or detected_harness
    low_tool = tool_name.lower()

    if low_tool in {"run_command", "bash", "shell", "powershell"}:
        cmd = (
            args.get("CommandLine")
            or args.get("command")
            or args.get("cmd")
            or args.get("script")
            or ""
        )
        return harness, evaluate_command(str(cmd))

    write_tools = {
        "write_file",
        "write_to_file",
        "edit_file",
        "replace_file_content",
        "multi_replace_file_content",
        "edit",
        "create",
        "write",
    }
    read_tools = {"read_file", "view_file", "view", "read", "list_dir"}

    path_keys = ("Path", "path", "AbsolutePath", "TargetFile", "file_path", "filePath")
    paths = [str(args[k]) for k in path_keys if k in args and args[k]]

    if low_tool in write_tools:
        for p in paths:
            reason = is_write_protected_path(p, "write")
            if reason:
                return harness, reason
    elif low_tool in read_tools:
        for p in paths:
            reason = is_sensitive_path(p)
            if reason:
                # Allow reading /usr/share/omarchy or /etc/mise for diagnostics?
                # User rules forbid modifying them; reading secrets (~/.ssh, .env) is always blocked.
                norm = normalize_path(p)
                if not any(norm == s or norm.startswith(s + "/") for s in PROTECTED_SYSTEM_PREFIXES):
                    return harness, reason

    return harness, None


def format_output(harness: str, reason: str | None) -> tuple[str, int]:
    """Format harness-specific stdout JSON and exit code."""
    if reason is None:
        return "{}", 0
    if harness == "agy":
        return json.dumps({"decision": "deny", "reason": reason}), 0
    if harness == "copilot":
        return json.dumps({"permissionDecision": "deny", "permissionDecisionReason": reason}), 0
    # Codex PreToolUse blocks cleanly with exit code 2 + JSON reason
    return json.dumps({"decision": "block", "reason": reason}), 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--harness", choices=["agy", "copilot", "codex"], default=None)
    args = parser.parse_args(argv)

    default_harness = args.harness or "agy"
    raw = sys.stdin.read().strip()
    if not raw:
        out, code = format_output(default_harness, "Empty hook payload blocked (fail-closed).")
        print(out)
        return code

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        out, code = format_output(default_harness, f"Malformed hook JSON payload blocked (fail-closed): {exc}")
        print(out)
        return code

    if not isinstance(payload, dict):
        out, code = format_output(default_harness, "Non-object hook JSON payload blocked (fail-closed).")
        print(out)
        return code

    harness, reason = evaluate_payload(payload, harness_override=args.harness)
    out, code = format_output(harness, reason)
    print(out)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
