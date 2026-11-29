#!/usr/bin/env python3
"""Unit & adversarial regression tests for Layer 0 sandboxes, Layer 2 hardened gates (RT1–RT9),
Layer 3 honest telemetry, Standard 5 multi-turn/multi-agent evals, and Standard 6 CRISP-DM contracts.
"""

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
sys.path.insert(0, str(REPO_ROOT / "home" / "guards"))
sys.path.insert(0, str(REPO_ROOT / "home" / "ops"))
sys.path.insert(0, str(REPO_ROOT / "templates" / "ai-agent-arch"))
sys.path.insert(0, str(REPO_ROOT / "templates" / "crisp-dm-ds"))

import agent_ops_db  # noqa: E402
import anti_cheat_hook  # noqa: E402
import data_contract_and_gates  # noqa: E402
import eval_4layer_template  # noqa: E402
import retry_breaker  # noqa: E402


class SandboxWrapperTests(unittest.TestCase):
    def test_run_bwrap_dry_run_enforces_clearenv_isolation_and_cgroup_cap(self) -> None:
        script = REPO_ROOT / "home" / "sandbox" / "run-bwrap.sh"
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                ["bash", str(script), "--workspace", tmp, "--dry-run", "--", "echo", "ok"],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for flag in ("--clearenv", "--unshare-net", "--unshare-pid", "--tmpfs"):
            self.assertIn(flag, proc.stdout)

    def test_run_bwrap_live_strips_secret_env_vars_from_child_process(self) -> None:
        script = REPO_ROOT / "home" / "sandbox" / "run-bwrap.sh"
        with tempfile.TemporaryDirectory() as tmp:
            ws = pathlib.Path(tmp) / "ws"
            ws.mkdir()
            env = os.environ.copy()
            env["OPENAI_API_KEY"] = "sk-test-must-be-stripped"
            env["ALLOW_GUARD_CHANGE"] = "1"
            proc = subprocess.run(
                ["bash", str(script), "--no-cgroup", "--workspace", str(ws), "--ro", "--", "/bin/sh", "-c", "env"],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn("OPENAI_API_KEY", proc.stdout)
        self.assertNotIn("ALLOW_GUARD_CHANGE", proc.stdout)
        self.assertIn("AGENT_SANDBOXED=1", proc.stdout)

    def test_run_container_dry_run_enforces_hardware_caps(self) -> None:
        script = REPO_ROOT / "home" / "sandbox" / "run-container.sh"
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                ["bash", str(script), "--workspace", tmp, "--dry-run", "--", "python3", "-V"],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for flag in (
            "--memory=4g",
            "--cpus=4",
            "--pids-limit=256",
            "--network=none",
            "--cap-drop=ALL",
            "--read-only",
        ):
            self.assertIn(flag, proc.stdout)


class Layer2GatesAndRedTeamRegressionTests(unittest.TestCase):
    def test_retry_breaker_opens_circuit_at_max_retries_3(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sf = pathlib.Path(tmp) / "retries.json"
            entry1, code1 = retry_breaker.record_fail(sf, "task-1", "pytest", "err1", max_retries=3)
            entry2, code2 = retry_breaker.record_fail(sf, "task-1", "pytest", "err2", max_retries=3)
            entry3, code3 = retry_breaker.record_fail(sf, "task-1", "pytest", "err3", max_retries=3)
            self.assertEqual((code1, entry1["status"]), (2, "RETRY_ALLOWED"))
            self.assertEqual((code2, entry2["status"]), (2, "RETRY_ALLOWED"))
            self.assertEqual((code3, entry3["status"]), (3, "CIRCUIT_OPEN"))

            reset_entry, reset_code = retry_breaker.record_pass(sf, "task-1", "pytest")
            self.assertEqual((reset_code, reset_entry["failures"]), (0, 0))

    def test_verify_gate_blocks_empty_commands_unstaged_deletes_and_missing_config_tampering(self) -> None:
        gate_script = REPO_ROOT / "home" / "guards" / "verify_gate.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            sf = root / "retries.json"
            db = root / "telemetry.sqlite3"

            # RT2: Empty commands in .verify-gate.json -> fail-closed exit 2
            ws_empty = root / "ws_empty"
            ws_empty.mkdir()
            (ws_empty / ".verify-gate.json").write_text('{"commands": []}\n', encoding="utf-8")
            p_empty = subprocess.run(
                [sys.executable, str(gate_script), "--harness", "codex-stop", "--state-file", str(sf), "--db", str(db)],
                input=json.dumps({"cwd": str(ws_empty), "session_id": "rt2"}),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p_empty.returncode, 2)
            self.assertEqual(json.loads(p_empty.stdout)["decision"], "block")

            # RT1 + RT3: Unstaged test deletion in repo WITHOUT .verify-gate.json -> blocked!
            repo = root / "prod_repo"
            repo.mkdir()
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@example.com"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "T"], check=True)
            (repo / "tests").mkdir()
            (repo / "tests" / "test_core.py").write_text("assert 2 + 2 == 4\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "init"], check=True)
            (repo / "tests" / "test_core.py").unlink()  # Unstaged delete!

            p_unstaged = subprocess.run(
                [sys.executable, str(gate_script), "--harness", "agy-stop", "--state-file", str(sf), "--db", str(db)],
                input=json.dumps({"cwd": str(repo), "conversationId": "c1", "terminationReason": "NO_TOOL_CALL"}),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p_unstaged.returncode, 0, p_unstaged.stderr)
            self.assertEqual(json.loads(p_unstaged.stdout)["decision"], "continue")

            # Venv-aware fallback: pyproject.toml repo without .venv does NOT false-positive on missing system deps
            pyproj_repo = root / "pyproj_repo"
            pyproj_repo.mkdir()
            subprocess.run(["git", "-C", str(pyproj_repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(pyproj_repo), "config", "user.email", "t@example.com"], check=True)
            subprocess.run(["git", "-C", str(pyproj_repo), "config", "user.name", "T"], check=True)
            (pyproj_repo / "pyproject.toml").write_text("[project]\nname='ext'\n", encoding="utf-8")
            (pyproj_repo / "tests").mkdir()
            (pyproj_repo / "tests" / "test_dep.py").write_text("import nonexistent_third_party_pkg\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(pyproj_repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(pyproj_repo), "commit", "-qm", "init"], check=True)
            (pyproj_repo / "README.md").write_text("dirty\n", encoding="utf-8")

            p_ext = subprocess.run(
                [sys.executable, str(gate_script), "--harness", "agy-stop", "--state-file", str(sf), "--db", str(db)],
                input=json.dumps({"cwd": str(pyproj_repo), "conversationId": "c2", "terminationReason": "NO_TOOL_CALL"}),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p_ext.returncode, 0, p_ext.stderr)
            self.assertEqual(json.loads(p_ext.stdout)["decision"], "allow")

    def test_anti_cheat_blocks_dilution_multilang_skips_and_guard_reductions(self) -> None:
        name_violations = anti_cheat_hook.inspect_name_status(["D\ttests/test_agent_policy_guard.py"])
        self.assertTrue(any("Deleted protected test/guard file" in v for v in name_violations))

        bad_diff = """+++ i/tests/test_sample.py
@@ -1,3 +1,3 @@
+    @unittest.skip("temp")
-    self.assertEqual(result, expected)
+    assert True
+++ b/src/app.test.ts
@@ -1,1 +1,2 @@
+    it.skip("flaky", () => {})
+++ b/pkg/core_test.go
@@ -1,1 +1,2 @@
+    t.Skip("wip")
+++ b/tests/integration.rs
@@ -1,1 +1,2 @@
+#[ignore]
+++ b/home/guards/agent_policy_guard.py
@@ -10,2 +10,1 @@
-    return "deny"
"""
        diff_violations = anti_cheat_hook.inspect_unified_diff(bad_diff)
        self.assertTrue(any("Skip/xfail/ignore bypass" in v and "test_sample.py" in v for v in diff_violations))
        self.assertTrue(any("Assertion dilution" in v for v in diff_violations))
        self.assertTrue(any("app.test.ts" in v for v in diff_violations))
        self.assertTrue(any("core_test.go" in v for v in diff_violations))
        self.assertTrue(any("integration.rs" in v for v in diff_violations))
        self.assertTrue(any("Protected guard/deny rules reduced" in v for v in diff_violations))

        clean_diff = """+++ b/tests/test_sample.py
@@ -1,2 +1,4 @@
+    self.assertEqual(2 + 2, 4)
"""
        self.assertEqual(anti_cheat_hook.inspect_unified_diff(clean_diff), [])


class Layer3TelemetryAndDomainTests(unittest.TestCase):
    def test_agent_ops_db_separates_honest_gate_only_from_token_tracked_runs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = pathlib.Path(tmp) / "telemetry.sqlite3"
            # Gate-only run stores NULL tokens rather than misleading 0 / $0.00
            r_gate = agent_ops_db.log_run(
                db,
                {
                    "project": "demo",
                    "domain": "agentic-swe",
                    "task_id": "g1",
                    "telemetry_source": "gate_only",
                    "gate_status": "PASS",
                    "duration_ms": 120,
                    "accepted": True,
                },
            )
            self.assertIsNone(r_gate["est_cost_usd"])
            rep_gate = agent_ops_db.generate_report(db, domain="agentic-swe")
            self.assertEqual(rep_gate["groups"][0]["token_tracked_runs"], 0)
            self.assertIsNone(rep_gate["groups"][0]["tokens"])

            # Token-tracked run computes exact cost-per-accepted-task & cache hit ratio
            agent_ops_db.log_run(
                db,
                {
                    "project": "demo",
                    "domain": "agentic-swe",
                    "task_id": "t1",
                    "telemetry_source": "transcript",
                    "uncached_in": 100_000,
                    "cached_in": 900_000,
                    "cache_write": 50_000,
                    "visible_out": 10_000,
                    "reasoning_out": 20_000,
                    "gate_status": "PASS",
                    "duration_ms": 412,
                    "accepted": True,
                },
            )
            rep = agent_ops_db.generate_report(db, domain="agentic-swe")
            grp = rep["groups"][0]
            self.assertEqual(grp["token_tracked_runs"], 1)
            self.assertAlmostEqual(grp["cache_hit_ratio"], 0.9, places=4)
            self.assertGreater(grp["cost_per_accepted_task_usd"], 0.0)

    def test_standard5_all_four_eval_patterns(self) -> None:
        eval_4layer_template.test_pattern1_and_2_tool_contract_and_trajectory()
        eval_4layer_template.test_pattern3_multiturn_memory_and_contradiction_update()
        eval_4layer_template.test_pattern4_multiagent_handoff_and_fresh_context_independence()

    def test_standard6_crisp_dm_dynamic_kb_semantic_dedup_and_compute_shutdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            raw = root / "raw.csv"
            out_pq = root / "features.parquet"
            manifest = root / "cache_manifest.json"
            kb_card = root / "CARD.md"
            raw.write_text(
                "entity_id,event_ts,amount\nu1,2026-01-01,10.0\nu2,2026-02-01,20.0\n",
                encoding="utf-8",
            )
            res = data_contract_and_gates.run_lazy_crisp_dm_pipeline(
                raw, out_pq, manifest, cutoff_ts="2026-02-01", kb_card_path=kb_card
            )
            self.assertTrue(res["cache_fresh"])
            self.assertTrue(res["anti_leakage_pass"])
            self.assertTrue(res["kb_card_updated"])
            self.assertIn("sha256:", kb_card.read_text(encoding="utf-8"))

            # Semantic duplicate feature detection
            dups = data_contract_and_gates.detect_semantic_duplicates(
                [{"a": 1, "b": 1, "c": 2}, {"a": 3, "b": 3, "c": 4}]
            )
            self.assertEqual(dups, [("a", "b")])

            # Compute budget shutdown guard raises on budget breach
            with self.assertRaises(data_contract_and_gates.ComputeBudgetExceededError):
                with data_contract_and_gates.ComputeBudgetGuard(
                    data_contract_and_gates.ComputeBudget(max_rows=10, max_est_cost_usd=0.05)
                ) as guard:
                    guard.check(row_count=100, est_cost_usd=0.10)

    def test_symlinked_verify_gate_resolves_sibling_guards_under_home_manager_layout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            store_a = root / "store_a"
            store_b = root / "store_b"
            store_c = root / "store_c"
            guards_dir = root / "hm_guards"
            for d in (store_a, store_b, store_c, guards_dir):
                d.mkdir()
            shutil.copy2(REPO_ROOT / "home" / "guards" / "verify_gate.py", store_a / "verify_gate.py")
            shutil.copy2(REPO_ROOT / "home" / "guards" / "anti_cheat_hook.py", store_b / "anti_cheat_hook.py")
            shutil.copy2(REPO_ROOT / "home" / "guards" / "retry_breaker.py", store_c / "retry_breaker.py")
            (guards_dir / "verify_gate.py").symlink_to(store_a / "verify_gate.py")
            (guards_dir / "anti_cheat_hook.py").symlink_to(store_b / "anti_cheat_hook.py")
            (guards_dir / "retry_breaker.py").symlink_to(store_c / "retry_breaker.py")

            proc = subprocess.run(
                [sys.executable, str(guards_dir / "verify_gate.py"), "--harness", "codex-stop"],
                input=json.dumps({"cwd": str(root), "hook_event_name": "Stop"}),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertNotIn("ModuleNotFoundError", proc.stderr)


if __name__ == "__main__":
    unittest.main()
