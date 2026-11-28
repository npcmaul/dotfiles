"""Unit tests for deterministic workflow validation, OpenCode JS plugin, and repo hygiene."""

from __future__ import annotations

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

        # 1. Verify direct evaluateToolCall and OpenCode 2 setup("execute.before") hook
        script = f"""
import plugin, {{ evaluateToolCall }} from {plugin_path.as_uri()!r};
let denied = 0;
try {{
  evaluateToolCall("bash", {{ command: "git push --force origin master" }}, {str(guard_path)!r});
}} catch (e) {{
  if (String(e.message).includes("Blocked")) denied++;
}}
try {{
  evaluateToolCall("read", {{ path: ".env" }}, {str(guard_path)!r});
}} catch (e) {{
  if (String(e.message).includes("Blocked")) denied++;
}}
evaluateToolCall("bash", {{ command: "git status -sb" }}, {str(guard_path)!r});

let registeredEvent = "";
let v2Handler = null;
await plugin.setup({{
  tool: {{
    hook(name, fn) {{
      registeredEvent = name;
      v2Handler = fn;
    }},
  }},
}});
if (registeredEvent !== "execute.before" || typeof v2Handler !== "function") process.exit(2);
let v2Blocked = false;
try {{
  await v2Handler({{ tool: "shell", input: {{ command: "git push --mirror origin" }} }});
}} catch (e) {{
  if (String(e.message).includes("Blocked")) v2Blocked = true;
}}
if (denied !== 2 || !v2Blocked) process.exit(1);
"""
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_codex_execpolicy_rules_validate_with_real_binary(self) -> None:
        if shutil.which("codex") is None:
            self.skipTest("codex binary unavailable")
        rules = REPO_ROOT / "home" / "harnesses" / "codex" / "default.rules"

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
