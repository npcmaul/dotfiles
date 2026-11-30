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
    ".gemini/config/hooks.json",
    ".codex/hooks.json",
    ".codex/rules",
)

PROTECTED_PROJECT_POLICY_NAMES = {
    ".verify-gate.json",
    ".agent-env.json",
    ".no-mistakes.yaml",
}

INLINE_INTERPRETERS = {"python", "python3", "node", "perl", "ruby", "awk", "sed"}
INLINE_SECRET_RE = re.compile(
    r"(?:['\"/\s(]|^)(?:\.env(?!\.(?:example|template|sample)\b)(?:\.[A-Za-z0-9._-]+)?|"
    r"\.ssh(?:/|$)|id_rsa\b|id_ed25519\b|\.gnupg(?:/|$)|\.aws/credentials\b|"
    r"\.codex/auth\.json\b|\.config/gh/hosts\.yml\b)"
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
        base = posixpath.basename(norm)
        if base in PROTECTED_PROJECT_POLICY_NAMES or "/.git/hooks/" in f"{norm}/" or norm.endswith("/.git/hooks"):
            return f"Self-modification of verification/hook policy config blocked: {raw_path}"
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


def _consume_wrapper_options(
    tokens: list[str],
    idx: int,
    value_options: set[str],
) -> int:
    """Skip wrapper options, consuming their values instead of mistaking values for commands."""
    short_value_chars = {opt[1:] for opt in value_options if len(opt) == 2 and opt.startswith("-")}
    while idx < len(tokens):
        arg = tokens[idx]
        if arg == "--":
            return idx + 1
        if not arg.startswith("-") or arg == "-":
            break
        option = arg.split("=", 1)[0]
        if option in value_options:
            idx += 2 if "=" not in arg else 1
        elif arg.startswith("-") and not arg.startswith("--"):
            cluster = arg[1:]
            if cluster.isdigit():
                idx += 1
                continue
            consumed = False
            for c_idx, ch in enumerate(cluster):
                if ch in short_value_chars:
                    # Attached value (-ffoo, -oL, -n10, -uroot) consumes only this token;
                    # trailing value flag (-n 10, -iu root) consumes the next token too.
                    idx += 1 if c_idx + 1 < len(cluster) else 2
                    consumed = True
                    break
            if not consumed:
                idx += 1
        else:
            idx += 1
    return idx


def _unwrap_cmd_tokens(tokens: list[str]) -> list[str]:
    """Strip leading environment assignments and common transparent wrappers."""
    idx = 0
    value_options = {
        "sudo": {"-u", "--user", "-g", "--group", "-h", "--host", "-p", "--prompt",
                 "-C", "--close-from", "-D", "--chdir", "-R", "--chroot", "-T",
                 "--command-timeout", "-r", "--role", "-t", "--type"},
        "doas": {"-u", "--user", "-C"},
        "env": {"-u", "--unset", "-C", "--chdir", "-S", "--split-string"},
        "timeout": {"-k", "--kill-after", "-s", "--signal"},
        "exec": {"-a"},
        "nice": {"-n", "--adjustment"},
        "ionice": {"-c", "--class", "-n", "--classdata", "-p", "--pid", "-P", "--pgid", "-u", "--uid"},
        "stdbuf": {"-i", "--input", "-o", "--output", "-e", "--error"},
        "time": {"-f", "--format", "-o", "--output"},
        "busybox": set(),
        "toybox": set(),
        "command": set(),
        "builtin": set(),
        "nohup": set(),
    }
    while idx < len(tokens):
        tok = tokens[idx]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=.*", tok):
            idx += 1
            continue
        base = posixpath.basename(tok)
        if base in value_options:
            if base == "env":
                # env -S parses its argument as a command plus arguments.
                split_at = next((i for i in range(idx + 1, len(tokens))
                                 if tokens[i] in {"-S", "--split-string"}), None)
                split_equals = next((i for i in range(idx + 1, len(tokens))
                                     if tokens[i].startswith("--split-string=")), None)
                if split_at is not None:
                    if split_at + 1 >= len(tokens):
                        return ["__policy_parse_error__"]
                    try:
                        expanded = shlex.split(tokens[split_at + 1])
                    except ValueError:
                        return ["__policy_parse_error__"]
                    if not expanded:
                        return ["__policy_parse_error__"]
                    tokens = tokens[:idx] + expanded + tokens[split_at + 2:]
                    continue
                if split_equals is not None:
                    try:
                        expanded = shlex.split(tokens[split_equals].split("=", 1)[1])
                    except ValueError:
                        return ["__policy_parse_error__"]
                    if not expanded:
                        return ["__policy_parse_error__"]
                    tokens = tokens[:idx] + expanded + tokens[split_equals + 1:]
                    continue

            idx = _consume_wrapper_options(tokens, idx + 1, value_options[base])
            if base == "timeout" and idx < len(tokens) and re.match(r"^\d+(?:\.\d+)?[smhd]?$", tokens[idx]):
                idx += 1
            if base == "env":
                while idx < len(tokens) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=.*", tokens[idx]):
                    idx += 1
            continue
        break
    return tokens[idx:]


def check_shell_segment(raw_tokens: list[str]) -> str | None:
    """Evaluate a single parsed command segment against hard DENY policies."""
    for raw_tok in raw_tokens:
        if re.search(r"\bALLOW_GUARD_CHANGE\b", raw_tok):
            return "Blocked: ALLOW_GUARD_CHANGE override is forbidden in agent shell commands."

    tokens = _unwrap_cmd_tokens(raw_tokens)
    if tokens and tokens[0] == "__policy_parse_error__":
        return "Blocked: malformed or incomplete command-wrapper arguments."
    if not tokens:
        return None

    exe = posixpath.basename(tokens[0])
    args = tokens[1:]

    # Block inline interpreter child-process secret reads (e.g. python3 -c "open('.env').read()")
    if exe in INLINE_INTERPRETERS:
        for i, token in enumerate(args):
            if token in {"-c", "-e", "--eval"} and i + 1 < len(args):
                snippet = args[i + 1]
                if INLINE_SECRET_RE.search(snippet):
                    return f"Blocked: inline {exe} script accesses protected secret/env path."
            elif exe in {"awk", "sed"} and INLINE_SECRET_RE.search(token):
                return f"Blocked: inline {exe} expression accesses protected secret/env path."

    # Shell interpreters can wrap a second command in -c / --command.
    # Re-evaluate that script rather than treating "bash" or "sh" as harmless.
    if exe in {"sh", "ash", "bash", "dash", "zsh"}:
        for i, arg in enumerate(args):
            if arg == "--command" or arg.startswith("--command="):
                if arg.startswith("--command="):
                    nested = arg.split("=", 1)[1]
                elif i + 1 < len(args):
                    nested = args[i + 1]
                else:
                    return "Blocked: shell wrapper is missing its command string."
                return evaluate_command(nested)
            if arg.startswith("-") and arg != "--" and "c" in arg[1:]:
                if i + 1 >= len(args):
                    return "Blocked: shell wrapper is missing its command string."
                return evaluate_command(args[i + 1])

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
            dangerous_push_options = {
                "--force",
                "--force-with-lease",
                "--mirror",
                "--delete",
                "--prune",
                "-f",
                "-d",
            }
            has_dangerous_option = any(
                token in dangerous_push_options
                or token.startswith("--force-with-lease=")
                or token.startswith("--delete=")
                or (token.startswith("-") and not token.startswith("--") and "f" in token[1:])
                for token in sub_args
            )
            # A leading '+' force-updates a ref; a leading ':' deletes a remote ref.
            has_dangerous_refspec = any(
                not token.startswith("-") and token[:1] in {"+", ":"} and len(token) > 1
                for token in sub_args
            )
            if has_dangerous_option or has_dangerous_refspec:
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


def _find_project_env_policy(cwd: str | None) -> tuple[str, set[str]]:
    """Locate nearest .agent-env.json from cwd up to git root and return (domain, forbidden_tools)."""
    _, domain, forb = _find_project_env_context(cwd)
    return domain, forb


def _find_project_env_context(cwd: str | None) -> tuple[Path | None, str, set[str]]:
    """Locate nearest .agent-env.json from cwd up to git root and return (project_root, domain, forbidden_tools)."""
    start = Path(cwd).expanduser().resolve() if cwd else Path.cwd().resolve()
    for directory in (start, *start.parents):
        env_file = directory / ".agent-env.json"
        if env_file.is_file():
            try:
                data = json.loads(env_file.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    domain = str(data.get("domain", "")).strip()
                    forb = {
                        str(t).strip().lower()
                        for t in data.get("forbidden_tools", [])
                        if isinstance(t, str) and t.strip()
                    }
                    return directory, domain, forb
            except (OSError, json.JSONDecodeError):
                return directory, "", set()
        if (directory / ".git").exists():
            break
    return None, "", set()


def _check_domain_forbidden_tools(tokens: list[str], domain: str, forbidden_tools: set[str]) -> str | None:
    """Block direct or package-runner (npx/pnpx/bunx/pnpm dlx/npm exec) invocations of domain-forbidden tools."""
    if not forbidden_tools or not tokens:
        return None
    exe = posixpath.basename(tokens[0]).lower()
    args = tokens[1:]

    def _matches_forbidden(candidate: str) -> str | None:
        base = candidate.strip().lower().split("@", 1)[0]
        if base in forbidden_tools:
            return f"Blocked: tool `{base}` is strictly forbidden in Layer 2 domain `{domain}` (.agent-env.json)."
        if base == "lavish-lint" and "lavish-axi" in forbidden_tools:
            return f"Blocked: tool `lavish-lint` is strictly forbidden in Layer 2 domain `{domain}` (.agent-env.json)."
        return None

    direct = _matches_forbidden(exe)
    if direct:
        return direct

    # Block direct Node/Bun/Deno execution of bundled forbidden package paths (e.g. node .../lavish-axi/dist/cli.mjs)
    if exe in {"node", "nodejs", "bun", "deno"}:
        for a in args:
            if a.startswith("-"):
                continue
            parts = {p.lower() for p in re.split(r"[/\\]", a) if p}
            for ftool in sorted(forbidden_tools):
                if ftool in parts:
                    return (
                        f"Blocked: direct runtime invocation of `{ftool}` (`{a}`) is strictly forbidden "
                        f"in Layer 2 domain `{domain}` (.agent-env.json)."
                    )
            break

    runner_args: list[str] | None = None
    if exe in {"npx", "pnpx", "bunx", "uvx"}:
        runner_args = args
    elif exe == "pnpm" and args and args[0] == "dlx":
        runner_args = args[1:]
    elif exe == "npm" and args and args[0] == "exec":
        runner_args = args[1:]

    if runner_args is not None:
        skip_next = False
        for a in runner_args:
            if skip_next:
                skip_next = False
                continue
            if a in {"-p", "--package", "-c", "--call", "--prefix"}:
                skip_next = True
                continue
            if a.startswith("--package="):
                hit = _matches_forbidden(a.split("=", 1)[1])
                if hit:
                    return hit
                continue
            if a == "--" or a.startswith("-"):
                continue
            hit = _matches_forbidden(a)
            if hit:
                return hit
            break
    return None


def _check_unauthorized_lavish_share(tokens: list[str]) -> str | None:
    """Block unauthorized third-party publication via `lavish-axi share` (publishes to ht-ml.app)."""
    if not tokens:
        return None
    lowered = [t.strip().lower() for t in tokens if t.strip()]
    is_lavish = False
    lavish_idx = -1
    for i, tok in enumerate(lowered):
        base = posixpath.basename(tok).split("@", 1)[0]
        if base == "lavish-axi" or "/lavish-axi/" in tok or "\\lavish-axi\\" in tok:
            is_lavish = True
            lavish_idx = i
            break
    if not is_lavish:
        return None
    for arg in lowered[lavish_idx + 1 :]:
        if arg == "--" or arg.startswith("-"):
            continue
        if arg == "share":
            return (
                "Blocked: `lavish-axi share` publishes local artifacts to third-party ht-ml.app "
                "(public by default). Require explicit human publication approval."
            )
        break
    return None


LAVISH_READONLY_SUBCMDS = {"--help", "-h", "--version", "-v", "design", "playbook", "libraries", "stop"}


def _check_lavish_project_ownership(tokens: list[str], cwd: str | None, project_root: Path | None) -> str | None:
    """Enforce that lavish-axi session commands run ONLY from inside the owning Layer 2 project subrepo."""
    if not tokens:
        return None
    lavish_idx = -1
    for i, raw in enumerate(tokens):
        tok = raw.strip().lower()
        base = posixpath.basename(tok).split("@", 1)[0]
        if base == "lavish-axi" or "/lavish-axi/" in tok or "\\lavish-axi\\" in tok:
            lavish_idx = i
            break
    if lavish_idx < 0:
        return None

    rest = [t.strip() for t in tokens[lavish_idx + 1 :] if t.strip()]
    if not rest:
        return None
    first_pos = next((a for a in rest if not a.startswith("-")), rest[0])
    if first_pos.lower() in LAVISH_READONLY_SUBCMDS:
        return None

    # Session/artifact command (open <file.html>, poll, reply, end, export)
    if project_root is None:
        return (
            "Blocked: `lavish-axi` session commands may only run inside an initialized Layer 2 project "
            "subrepo (for example inside its dedicated tmux session like `tc-software` or `tc-agent`), "
            "never from a parent or profile-layer workspace."
        )

    cwd_path = Path(cwd).expanduser().resolve() if cwd else Path.cwd().resolve()
    for arg in rest:
        if arg.startswith("-"):
            continue
        if arg.lower() in {"poll", "reply", "end", "export", "open"}:
            continue
        if arg.endswith(".html") or ".lavish" in arg or "/" in arg or "\\" in arg:
            candidate = Path(arg).expanduser()
            resolved = candidate.resolve() if candidate.is_absolute() else (cwd_path / candidate).resolve()
            if not resolved.is_relative_to(project_root):
                return (
                    f"Blocked: cross-subrepo `lavish-axi` hijack (`{arg}` resolves outside active Layer 2 "
                    f"project `{project_root}`). Execute `lavish-axi` inside that subrepo's own tmux session."
                )
    return None


def evaluate_command(command: str, cwd: str | None = None) -> str | None:
    """Evaluate full shell command string across all segments and domain policies."""
    if not command or not command.strip():
        return None
    project_root, domain, forbidden_tools = _find_project_env_context(cwd)

    # Detect command substitution patterns hiding destructive commands or forbidden tools
    for sub_match in re.findall(r"\$\(([^)]+)\)|`([^`]+)`", command):
        inner = sub_match[0] or sub_match[1]
        for seg in _split_shell_segments(inner):
            reason = check_shell_segment(seg)
            if reason:
                return reason
            unwrapped = _unwrap_cmd_tokens(seg)
            share_reason = _check_unauthorized_lavish_share(unwrapped)
            if share_reason:
                return share_reason
            domain_reason = _check_domain_forbidden_tools(unwrapped, domain, forbidden_tools)
            if domain_reason:
                return domain_reason
            owner_reason = _check_lavish_project_ownership(unwrapped, cwd, project_root)
            if owner_reason:
                return owner_reason

    for seg in _split_shell_segments(command):
        reason = check_shell_segment(seg)
        if reason:
            return reason
        unwrapped = _unwrap_cmd_tokens(seg)
        share_reason = _check_unauthorized_lavish_share(unwrapped)
        if share_reason:
            return share_reason
        domain_reason = _check_domain_forbidden_tools(unwrapped, domain, forbidden_tools)
        if domain_reason:
            return domain_reason
        owner_reason = _check_lavish_project_ownership(unwrapped, cwd, project_root)
        if owner_reason:
            return owner_reason
    return None


def extract_tool_action(payload: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
    """Normalize a hook payload; malformed recognized envelopes carry an explicit error."""
    if "toolCall" in payload:
        tc = payload.get("toolCall")
        if not isinstance(tc, dict):
            return "agy", "", {"__policy_error__": "Antigravity toolCall must be an object."}
        name = tc.get("name")
        raw_args = tc.get("args", {})
        if not isinstance(name, str) or not name.strip():
            return "agy", "", {"__policy_error__": "Antigravity payload has no valid tool name."}
        if raw_args is None:
            raw_args = {}
        if not isinstance(raw_args, dict):
            return "agy", name, {"__policy_error__": "Antigravity tool args must be an object."}
        return "agy", name, raw_args

    if "tool_name" in payload or "tool_input" in payload:
        name = payload.get("tool_name")
        raw_input = payload.get("tool_input")
        if not isinstance(name, str) or not name.strip():
            return "codex", "", {"__policy_error__": "Codex hook payload has no valid tool_name."}
        if not isinstance(raw_input, dict):
            return "codex", name, {"__policy_error__": "Codex tool_input must be an object for guarded tool execution."}
        return "codex", name, raw_input

    return "unknown", "", {"__policy_error__": "Unrecognized PreToolUse payload schema; blocked fail-closed."}

def evaluate_payload(payload: dict[str, Any], harness_override: str | None = None) -> tuple[str, str | None]:
    """Evaluate a normalized harness hook payload and return (harness, deny_reason_or_None)."""
    detected_harness, tool_name, args = extract_tool_action(payload)
    harness = harness_override or detected_harness
    if harness == "unknown":
        harness = harness_override or "agy"
    if not isinstance(args, dict):
        return harness, "Hook tool arguments are not an object; blocked fail-closed."
    schema_error = args.get("__policy_error__")
    if schema_error:
        return harness, str(schema_error)
    if not tool_name.strip():
        return harness, "Hook payload is missing a tool name; blocked fail-closed."

    low_tool = tool_name.lower()

    if low_tool in {"run_command", "bash", "shell", "powershell", "exec_command", "exec"}:
        cmd = (
            args.get("CommandLine")
            if "CommandLine" in args
            else args.get("command", args.get("cmd", args.get("script")))
        )
        if not isinstance(cmd, str) or not cmd.strip():
            return harness, f"{tool_name} payload is missing a non-empty string command; blocked fail-closed."
        raw_cwd = payload.get("cwd") or args.get("Cwd") or args.get("cwd")
        cwd_str = raw_cwd if isinstance(raw_cwd, str) and raw_cwd.strip() else None
        return harness, evaluate_command(cmd, cwd=cwd_str)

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
    paths = [args[k] for k in path_keys if k in args and args[k] is not None]
    if any(not isinstance(path, str) or not path.strip() for path in paths):
        return harness, f"{tool_name} payload contains an invalid path argument; blocked fail-closed."

    if low_tool in write_tools:
        if not paths:
            return harness, f"{tool_name} payload has no path to validate; blocked fail-closed."
        for path in paths:
            reason = is_write_protected_path(path, "write")
            if reason:
                return harness, reason
    elif low_tool in read_tools:
        if low_tool != "list_dir" and not paths:
            return harness, f"{tool_name} payload has no path to validate; blocked fail-closed."
        for path in paths:
            reason = is_sensitive_path(path)
            if reason:
                norm = normalize_path(path)
                if not any(norm == s or norm.startswith(s + "/") for s in PROTECTED_SYSTEM_PREFIXES):
                    return harness, reason

    return harness, None

def format_output(harness: str, reason: str | None) -> tuple[str, int]:
    """Format harness-specific stdout JSON and exit code (2 active harnesses: agy + codex)."""
    if harness == "agy":
        if reason is None:
            return json.dumps({"decision": "allow"}), 0
        return json.dumps({"decision": "deny", "reason": reason}), 0
    if reason is None:
        return "{}", 0
    # Codex PreToolUse blocks cleanly with exit code 2 + JSON reason
    return json.dumps({"decision": "block", "reason": reason}), 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--harness", choices=["agy", "codex"], default=None)
    parser.add_argument(
        "--payload",
        help="Hook JSON supplied as an argument when the caller cannot safely stream stdin.",
    )
    args = parser.parse_args(argv)

    default_harness = args.harness or "agy"
    raw = args.payload if args.payload is not None else sys.stdin.read()
    raw = raw.strip()
    if not raw:
        err_reason = "Empty hook payload blocked (fail-closed)."
        out, code = format_output(default_harness, err_reason)
        if default_harness == "codex" and code == 2:
            print(err_reason, file=sys.stderr)
        print(out)
        return code

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        err_reason = f"Malformed hook JSON payload blocked (fail-closed): {exc}"
        out, code = format_output(default_harness, err_reason)
        if default_harness == "codex" and code == 2:
            print(err_reason, file=sys.stderr)
        print(out)
        return code

    if not isinstance(payload, dict):
        err_reason = "Non-object hook JSON payload blocked (fail-closed)."
        out, code = format_output(default_harness, err_reason)
        if default_harness == "codex" and code == 2:
            print(err_reason, file=sys.stderr)
        print(out)
        return code

    harness, reason = evaluate_payload(payload, harness_override=args.harness)
    out, code = format_output(harness, reason)
    if harness == "codex" and code == 2 and reason is not None:
        print(reason, file=sys.stderr)
    print(out)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
