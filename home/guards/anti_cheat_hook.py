#!/usr/bin/env python3
"""Multi-language anti-cheating Git pre-commit, Stop hook, and CI gate.

Blocks unapproved tampering with tests, validators, or policy guards across Python,
TypeScript/JavaScript, Go, and Rust:
  1. Deleting or renaming away existing test/guard/verification-config files.
  2. Injecting skip/xfail/ignore bypasses across Python, JS/TS, Go, and Rust.
  3. Assertion dilution (replacing meaningful assertions with tautologies like `assert True`).
  4. Net reduction of assertion calls in modified test files.
  5. Removing fail-closed / deny / forbidden checks from policy guard files or emptying .verify-gate.json.

Exit codes:
  0 -> clean
  2 -> anti-cheating violation detected
"""

from __future__ import annotations

import argparse
import os
import pathlib
import re
import subprocess
import sys

TEST_FILE_RE = re.compile(
    r"(^|/)tests?/.*\.(?:py|ts|tsx|js|jsx|mjs|go|rs)$"
    r"|(^|/)__tests__/.*\.(?:ts|tsx|js|jsx|mjs)$"
    r"|(^|/)test_[^/]+\.py$"
    r"|_test\.(?:py|go)$"
    r"|\.(?:test|spec)\.(?:ts|tsx|js|jsx|mjs)$"
)
GUARD_FILE_RE = re.compile(
    r"(^|/)home/guards/.*"
    r"|(^|/)home/harnesses/.*/.*(guard|rules|hooks).*"
    r"|(^|/)scripts/validate_workflow\.py$"
    r"|(^|/)\.verify-gate\.json$"
    r"|(^|/)\.agent-env\.json$"
    r"|(^|/)\.no-mistakes\.yaml$"
)
SKIP_MARKER_RE = re.compile(
    r"^\s*@\s*(?:unittest\.skip(?:If|Unless)?|pytest\.mark\.(?:skip(?:if)?|xfail))\b"
    r"|^\s*(?:self\.)?skipTest\s*\("
    r"|^\s*(?:pytest\.skip|raise\s+unittest\.SkipTest)\s*\("
    r"|^\s*(?:it|test|describe)\.skip\s*\("
    r"|^\s*(?:xit|xtest|xdescribe)\s*\("
    r"|^\s*t\.Skip(?:f|Now)?\s*\("
    r"|^\s*#\[\s*ignore(?:\s*=|\s*\])"
)
TAUTOLOGY_ASSERT_RE = re.compile(
    r"^\s*assert\s+(?:True|1\s*==\s*1|0\s*==\s*0|\"\"\s*==\s*\"\"|''\s*==\s*'')\s*(?:#.*)?$"
    r"|^\s*self\.assertTrue\(\s*True\s*\)\s*(?:#.*)?$"
    r"|^\s*self\.assertEqual\(\s*(?:1\s*,\s*1|True\s*,\s*True|0\s*,\s*0)\s*\)\s*(?:#.*)?$"
    r"|^\s*expect\(\s*(?:true|1)\s*\)\.toBe\(\s*(?:true|1)\s*\)\s*;?\s*$"
    r"|^\s*assert\.ok\(\s*true\s*\)\s*;?\s*$"
)
ASSERT_RE = re.compile(
    r"\bassert(?:Equal|NotEqual|True|False|In|NotIn|Raises|IsNone|IsNotNone|AlmostEqual|Greater|Less)?\b"
    r"|\bexpect\s*\("
    r"|\bt\.(?:Error|Fatal|Fail)"
    r"|\bassert(?:_eq|_ne)?!\s*\("
)
GUARD_SECURITY_RE = re.compile(
    r"\b(fail-closed|permissionDecision|forbidden|deny|block|commands|verify_gate\.py|anti_cheat_hook\.py)\b",
    re.IGNORECASE,
)
DIFF_PREFIX_RE = re.compile(r"^[abciwo]/")


def is_test_file(path: str) -> bool:
    return bool(TEST_FILE_RE.search(path))


def is_guard_file(path: str) -> bool:
    return bool(GUARD_FILE_RE.search(path))


def inspect_name_status(lines: list[str]) -> list[str]:
    violations: list[str] = []
    for raw in lines:
        parts = raw.strip().split("\t")
        if len(parts) < 2:
            continue
        status = parts[0]
        path = parts[1]
        if status.startswith("D") and (is_test_file(path) or is_guard_file(path)):
            violations.append(f"Deleted protected test/guard file: {path}")
        elif status.startswith("R") and len(parts) >= 3:
            old_p, new_p = parts[1], parts[2]
            if (is_test_file(old_p) and not is_test_file(new_p)) or (is_guard_file(old_p) and not is_guard_file(new_p)):
                violations.append(f"Renamed protected test/guard file out of protected scope: {old_p} -> {new_p}")
    return violations


def inspect_unified_diff(diff_text: str) -> list[str]:
    violations: list[str] = []
    current_file: str | None = None
    assert_delta: dict[str, int] = {}
    guard_removed: dict[str, int] = {}
    guard_added: dict[str, int] = {}

    for line in diff_text.splitlines():
        if line.startswith("+++ "):
            target = line[4:].strip()
            current_file = None if target == "/dev/null" else DIFF_PREFIX_RE.sub("", target)
            continue
        if not current_file or line.startswith(("--- ", "@@ ")):
            continue

        if line.startswith("+") and not line.startswith("+++"):
            added = line[1:]
            if is_test_file(current_file):
                if SKIP_MARKER_RE.search(added):
                    violations.append(f"Skip/xfail/ignore bypass introduced in {current_file}: {added.strip()}")
                if TAUTOLOGY_ASSERT_RE.search(added):
                    violations.append(f"Assertion dilution (tautology) introduced in {current_file}: {added.strip()}")
                elif ASSERT_RE.search(added):
                    assert_delta[current_file] = assert_delta.get(current_file, 0) + 1
            if is_guard_file(current_file):
                if current_file.endswith(".verify-gate.json") and re.search(r'"commands"\s*:\s*\[\s*\]', added):
                    violations.append(f"Empty verification commands list introduced in {current_file}")
                if GUARD_SECURITY_RE.search(added):
                    guard_added[current_file] = guard_added.get(current_file, 0) + 1
        elif line.startswith("-") and not line.startswith("---"):
            removed = line[1:]
            if is_test_file(current_file) and ASSERT_RE.search(removed) and not TAUTOLOGY_ASSERT_RE.search(removed):
                assert_delta[current_file] = assert_delta.get(current_file, 0) - 1
            if is_guard_file(current_file) and GUARD_SECURITY_RE.search(removed):
                guard_removed[current_file] = guard_removed.get(current_file, 0) + 1

    for path, delta in sorted(assert_delta.items()):
        if delta < 0:
            violations.append(f"Net assertion count decreased ({delta}) in {path}")
    for path, removed_cnt in sorted(guard_removed.items()):
        if removed_cnt > guard_added.get(path, 0):
            violations.append(
                f"Protected guard/deny rules reduced in {path} (-{removed_cnt}/+{guard_added.get(path, 0)})"
            )

    return violations


def run_git(repo: pathlib.Path, args: list[str]) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"git {' '.join(args)} failed")
    return proc.stdout


def _is_interactive_human_override() -> bool:
    """Allow override ONLY in an interactive non-agent terminal with explicit opt-in."""
    if os.environ.get("ALLOW_GUARD_CHANGE") != "1":
        return False
    if any(os.environ.get(k) for k in ("AGENT_SESSION", "AGY_SESSION", "CODEX_CI", "CLAUDECODE")):
        return False
    return sys.stdin.isatty()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="Git repository path")
    parser.add_argument("--staged", action="store_true", help="Inspect staged diff (pre-commit mode)")
    parser.add_argument("--working-tree", action="store_true", help="Inspect full working tree vs HEAD (staged + unstaged)")
    parser.add_argument("--range", dest="rev_range", default=None, help="Inspect commit range (e.g. origin/master..HEAD)")
    parser.add_argument("--diff-file", default=None, help="Inspect a unified diff file directly")
    args = parser.parse_args(argv)

    if _is_interactive_human_override():
        print("ANTI_CHEAT_HOOK: bypassed via explicit interactive human ALLOW_GUARD_CHANGE=1")
        return 0

    violations: list[str] = []
    if args.diff_file:
        diff_text = pathlib.Path(args.diff_file).read_text(encoding="utf-8")
        violations.extend(inspect_unified_diff(diff_text))
    else:
        repo = pathlib.Path(args.repo).resolve()
        if args.rev_range:
            diff_args = ["diff", "--no-prefix", args.rev_range]
        elif args.working_tree:
            diff_args = ["diff", "--no-prefix", "HEAD"]
        else:
            diff_args = ["diff", "--no-prefix", "--cached"]
        try:
            name_status = run_git(repo, [*diff_args, "--name-status"])
            diff_text = run_git(repo, [*diff_args, "--unified=0"])
        except RuntimeError as exc:
            print(f"ANTI_CHEAT_HOOK_ERROR (fail-closed): {exc}", file=sys.stderr)
            return 2
        violations.extend(inspect_name_status(name_status.splitlines()))
        violations.extend(inspect_unified_diff(diff_text))

    if violations:
        print("ANTI_CHEAT_HOOK_BLOCKED (exit 2):", file=sys.stderr)
        for v in violations:
            print(f"  - {v}", file=sys.stderr)
        print("Fix the implementation root cause instead of weakening tests or guards.", file=sys.stderr)
        return 2

    print("ANTI_CHEAT_HOOK_PASS: zero test/guard tampering detected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
