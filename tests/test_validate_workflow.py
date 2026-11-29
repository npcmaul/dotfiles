"""Unit tests for deterministic workflow validation, OpenCode JS plugin, and repo hygiene."""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_workflow  # noqa: E402


class WorkflowValidationTests(unittest.TestCase):
    def test_real_repo_passes_validator(self) -> None:
        errors, stats = validate_workflow.validate_repo(REPO_ROOT)
        self.assertEqual(errors, [], f"Validator errors: {errors}")
        self.assertLessEqual(stats["agents_lines"], validate_workflow.MAX_GLOBAL_AGENTS_LINES)
        self.assertEqual(stats["skills"], len(validate_workflow.EXPECTED_SKILLS))

    def test_validator_rejects_personal_home_path_leak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            shutil.copytree(REPO_ROOT / "home", root / "home")
            shutil.copytree(REPO_ROOT / "skills", root / "skills")
            (root / "docs").mkdir()
            shutil.copy2(REPO_ROOT / "home.nix", root / "home.nix")
            shutil.copy2(REPO_ROOT / "flake.nix", root / "flake.nix")
            bad = root / "home" / "AGENTS.md"
            bad.write_text(bad.read_text(encoding="utf-8") + "\n/home/someuser/secret\n", encoding="utf-8")
            errors, _ = validate_workflow.validate_repo(root)
            self.assertTrue(any("Potential personal absolute /home path" in e for e in errors))

    def test_opencode_plugin_enforces_guard(self) -> None:
        if shutil.which("node") is None:
            self.skipTest("node runtime unavailable")
        plugin_path = REPO_ROOT / "home" / "harnesses" / "opencode" / "dotfiles-policy-guard.js"
        guard_path = REPO_ROOT / "home" / "guards" / "agent_policy_guard.py"

        # Exercise direct calls and the OpenCode v2 pre-execution hook separately.
        # The result is JSON so every required policy condition is diagnostic on
        # CI rather than being hidden behind one combined process exit code.
        script = f"""
import plugin, {{ evaluateToolCall }} from {plugin_path.as_uri()!r};
const result = {{}};
function denied(fn) {{
  try {{ fn(); return false; }} catch (e) {{ return String(e.message).includes("Blocked"); }}
}}
result.direct_force_push_denied = denied(() =>
  evaluateToolCall("bash", {{ command: "git push --force origin master" }}, {str(guard_path)!r}));
result.direct_env_read_denied = denied(() =>
  evaluateToolCall("read", {{ path: ".env" }}, {str(guard_path)!r}));
result.missing_guard_fails_closed = denied(() =>
  evaluateToolCall("bash", {{ command: "git status -sb" }}, "/nonexistent/agent_policy_guard.py"));
try {{
  evaluateToolCall("bash", {{ command: "git status -sb" }}, {str(guard_path)!r});
  result.direct_safe_command_allowed = true;
}} catch (e) {{ result.direct_safe_command_allowed = false; result.safe_error = String(e.message); }}

const registered = [];
await plugin.setup({{ tool: {{ hook(name, fn) {{ registered.push([name, fn]); }} }} }});
result.v2_exactly_one_execute_before = registered.length === 1 && registered[0][0] === "execute.before";
const v2Handler = registered[0]?.[1];
result.v2_handler_is_function = typeof v2Handler === "function";
try {{
  await v2Handler?.({{ tool: "shell", input: {{ command: "git push --mirror origin" }} }});
  result.v2_mirror_push_denied_before_execution = false;
}} catch (e) {{ result.v2_mirror_push_denied_before_execution = String(e.message).includes("Blocked"); }}
try {{
  await v2Handler?.({{ tool: "shell", input: {{ command: "git status -sb" }} }});
  result.v2_safe_event_allowed = true;
}} catch (e) {{ result.v2_safe_event_allowed = false; result.v2_safe_error = String(e.message); }}
console.log(JSON.stringify(result));
"""
        with tempfile.TemporaryDirectory() as tmp:
            isolated_home = pathlib.Path(tmp)
            managed_guard = isolated_home / ".config" / "agent-workflow" / "guards"
            managed_guard.mkdir(parents=True)
            shutil.copy2(guard_path, managed_guard / guard_path.name)
            env = os.environ.copy()
            env["HOME"] = str(isolated_home)
            proc = subprocess.run(
                ["node", "--input-type=module", "-e", script],
                capture_output=True,
                text=True,
                check=False,
                env=env,
            )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        try:
            result = json.loads(proc.stdout)
        except ValueError as exc:
            self.fail(f"OpenCode probe did not return JSON: {exc}; stdout={proc.stdout!r}")
        for condition in (
            "direct_force_push_denied",
            "direct_env_read_denied",
            "missing_guard_fails_closed",
            "direct_safe_command_allowed",
            "v2_exactly_one_execute_before",
            "v2_handler_is_function",
            "v2_mirror_push_denied_before_execution",
            "v2_safe_event_allowed",
        ):
            self.assertTrue(result.get(condition), f"OpenCode policy condition failed: {condition}; result={result}")

    def test_codex_execpolicy_rules_validate_with_real_binary(self) -> None:
        if shutil.which("codex") is None:
            self.skipTest("codex binary unavailable")
        rules = REPO_ROOT / "home" / "harnesses" / "codex" / "rules" / "default.rules"

        for args, expected in (
            (["git", "push", "--force", "origin", "master"], '"decision":"forbidden"'),
            (["git", "push", "--mirror", "origin"], '"decision":"forbidden"'),
            (["git", "push", "--delete", "origin", "main"], '"decision":"forbidden"'),
            (["git", "push", "-d", "origin", "main"], '"decision":"forbidden"'),
            (["git", "push", "origin", ":main"], '"decision":"forbidden"'),
            (["git", "push", "upstream", "+main"], '"decision":"forbidden"'),
            (["git", "reset", "--hard", "HEAD"], '"decision":"forbidden"'),
            (["pacman", "-Rdd", "foo"], '"decision":"forbidden"'),
            (["pacman", "--sync", "--refresh", "foo"], '"decision":"forbidden"'),
            (["git", "push", "origin", "master"], '"decision":"prompt"'),
            (["git", "status", "-sb"], '"decision":"allow"'),
        ):
            proc = subprocess.run(
                ["codex", "execpolicy", "check", "--rules", str(rules), "--", *args],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn(expected, proc.stdout, f"Unexpected decision for {args}: {proc.stdout}")


if __name__ == "__main__":
    unittest.main()
