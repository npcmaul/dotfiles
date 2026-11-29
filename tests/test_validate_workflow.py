#!/usr/bin/env python3
"""Unit tests for two-layer repository validator, live hook wiring, and Codex execpolicy rules."""

from __future__ import annotations

import json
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
        self.assertEqual(errors, [], f"Unexpected validator errors: {errors}")
        self.assertEqual(stats["skills"], 16)
        self.assertLessEqual(stats["agents_lines"], 60)

    def test_validator_rejects_personal_home_path_leak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "repo"
            shutil.copytree(
                REPO_ROOT,
                root,
                ignore=shutil.ignore_patterns(".git", "__pycache__", "graphify-out", ".agent-audit", ".greenslate-audit", "ter"),
            )
            bad = root / "home" / "AGENTS.md"
            bad.write_text(bad.read_text(encoding="utf-8") + "\n/home/someuser/secret\n", encoding="utf-8")
            errors, _ = validate_workflow.validate_repo(root)
            self.assertTrue(any("Potential personal absolute /home path" in e for e in errors))

    def test_validator_detects_unwired_stop_hook_and_global_lavish_pollution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "repo"
            shutil.copytree(
                REPO_ROOT,
                root,
                ignore=shutil.ignore_patterns(".git", "__pycache__", "graphify-out", ".agent-audit", ".greenslate-audit", "ter"),
            )
            agy_hooks = root / "home" / "harnesses" / "antigravity" / "hooks.json"
            data = json.loads(agy_hooks.read_text(encoding="utf-8"))
            del data["dotfiles-policy-guard"]["Stop"]
            agy_hooks.write_text(json.dumps(data), encoding="utf-8")

            hn = root / "home.nix"
            hn.write_text(hn.read_text(encoding="utf-8") + "\n# lavish leak\n", encoding="utf-8")

            errors, _ = validate_workflow.validate_repo(root)
            self.assertTrue(any("missing Stop verify_gate.py wiring" in e for e in errors))
            self.assertTrue(any("Global pollution" in e for e in errors))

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
