#!/usr/bin/env python3
"""Unit tests for Layer 0 sandboxes, Layer 2 wired Stop/Anti-Cheat/Breaker gates,
Layer 3 SQLite 5-metric telemetry, and runnable domain templates.
"""

from __future__ import annotations

import json
import pathlib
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
    def test_run_bwrap_dry_run_enforces_isolation_and_cgroup_cap(self) -> None:
        script = REPO_ROOT / "home" / "sandbox" / "run-bwrap.sh"
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                ["bash", str(script), "--workspace", tmp, "--dry-run", "--", "echo", "ok"],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--unshare-net", proc.stdout)
        self.assertIn("--unshare-pid", proc.stdout)
        self.assertIn("--tmpfs", proc.stdout)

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


class Layer2GatesTests(unittest.TestCase):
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

    def test_verify_gate_cli_and_wired_stop_hooks(self) -> None:
        gate_script = REPO_ROOT / "home" / "guards" / "verify_gate.py"
        with tempfile.TemporaryDirectory() as tmp:
            ws = pathlib.Path(tmp) / "ws"
            ws.mkdir()
            sf = pathlib.Path(tmp) / "retries.json"
            db = pathlib.Path(tmp) / "telemetry.sqlite3"

            # 1. CLI pass -> exit 0, CLI fail -> exit 2
            ok_proc = subprocess.run(
                [sys.executable, str(gate_script), "--cwd", str(ws), "--cmd", "true", "--task-id", "t1", "--state-file", str(sf), "--db", str(db)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ok_proc.returncode, 0, ok_proc.stderr)

            fail_proc = subprocess.run(
                [sys.executable, str(gate_script), "--cwd", str(ws), "--cmd", "false", "--task-id", "t1", "--state-file", str(sf), "--db", str(db)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(fail_proc.returncode, 2)
            self.assertIn("VERIFY_GATE_FAILED", fail_proc.stderr)

            # 2. Wired codex-stop with failing .verify-gate.json -> exit 2 + JSON block
            (ws / ".verify-gate.json").write_text(json.dumps({"commands": ["false"]}), encoding="utf-8")
            codex_stop = subprocess.run(
                [sys.executable, str(gate_script), "--harness", "codex-stop", "--state-file", str(sf), "--db", str(db)],
                input=json.dumps({"cwd": str(ws), "session_id": "s1"}),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(codex_stop.returncode, 2)
            self.assertEqual(json.loads(codex_stop.stdout)["decision"], "block")

            # 3. Wired agy-stop with failing .verify-gate.json -> JSON continue
            agy_stop = subprocess.run(
                [sys.executable, str(gate_script), "--harness", "agy-stop", "--state-file", str(sf), "--db", str(db)],
                input=json.dumps({"cwd": str(ws), "conversationId": "c1", "terminationReason": "NO_TOOL_CALL"}),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(agy_stop.returncode, 0, agy_stop.stderr)
            self.assertEqual(json.loads(agy_stop.stdout)["decision"], "continue")

    def test_anti_cheat_hook_blocks_skip_assertion_drop_and_guard_deletion(self) -> None:
        name_violations = anti_cheat_hook.inspect_name_status(["D\ttests/test_agent_policy_guard.py"])
        self.assertTrue(any("Deleted protected test/guard file" in v for v in name_violations))

        bad_diff = """+++ i/tests/test_sample.py
@@ -1,3 +1,3 @@
+    @unittest.skip("temp")
-    self.assertEqual(1, 1)
+++ b/home/guards/agent_policy_guard.py
@@ -10,2 +10,1 @@
-    return "deny"
"""
        diff_violations = anti_cheat_hook.inspect_unified_diff(bad_diff)
        self.assertTrue(any("Skip/xfail bypass" in v for v in diff_violations))
        self.assertTrue(any("Net assertion count decreased" in v for v in diff_violations))
        self.assertTrue(any("Protected guard/deny rules reduced" in v for v in diff_violations))

        clean_diff = """+++ b/tests/test_sample.py
@@ -1,2 +1,4 @@
+    self.assertTrue(True)
+    self.assertEqual(2, 2)
"""
        self.assertEqual(anti_cheat_hook.inspect_unified_diff(clean_diff), [])


class Layer3TelemetryAndTemplatesTests(unittest.TestCase):
    def test_agent_ops_db_5_metric_telemetry_gate_status_and_traces(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = pathlib.Path(tmp) / "telemetry.sqlite3"
            res = agent_ops_db.log_run(
                db,
                {
                    "project": "dotfiles",
                    "domain": "agentic-swe",
                    "task_id": "swe-01",
                    "harness": "agy",
                    "role": "builder",
                    "effort_level": "medium",
                    "uncached_in": 100_000,
                    "cached_in": 900_000,
                    "cache_write": 50_000,
                    "visible_out": 10_000,
                    "reasoning_out": 20_000,
                    "gate_status": "PASS",
                    "retries": 0,
                    "duration_ms": 412,
                    "accepted": True,
                },
            )
            self.assertEqual(res["status"], "LOGGED")
            self.assertEqual(res["duration_ms"], 412)
            report = agent_ops_db.generate_report(db, domain="agentic-swe")
            self.assertEqual(len(report["groups"]), 1)
            grp = report["groups"][0]
            self.assertAlmostEqual(grp["cache_hit_ratio"], 0.9, places=4)
            self.assertEqual(grp["acceptance_rate"], 1.0)
            self.assertAlmostEqual(grp["avg_duration_ms"], 412.0, places=2)
            self.assertGreater(grp["cost_per_accepted_task_usd"], 0.0)

            agent_ops_db.index_trace(db, "/tmp/ws", "swe-01", "PLAN_CONTRACT.md", "PASS", "verified clean", "abc1234")
            traces = agent_ops_db.query_traces(db, query="swe-01")
            self.assertEqual(len(traces), 1)
            self.assertEqual(traces[0]["commit_sha"], "abc1234")

    def test_ai_agent_4layer_eval_and_sqlite_grounding(self) -> None:
        eval_4layer_template.test_layer1_tool_contract_pass_and_reject()
        eval_4layer_template.test_layer2_trajectory_enforces_query_before_verify()
        eval_4layer_template.test_layer3_sqlite_grounding_rejects_ungrounded_claims()
        eval_4layer_template.test_layer4_envelope_enforces_budget_and_retries()

    def test_crisp_dm_cache_freshness_and_anti_leakage(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            raw = root / "raw.csv"
            cached = root / "features.parquet"
            manifest = root / "cache_manifest.json"
            raw.write_text("entity_id,event_ts,amount\nu1,2026-01-01,10.0\nu2,2026-02-01,20.0\n", encoding="utf-8")
            cached.write_text("cached-bytes", encoding="utf-8")

            data_contract_and_gates.write_cache_manifest(manifest, [raw], cached)
            fresh_ok, fresh_errs = data_contract_and_gates.verify_cache_freshness(manifest)
            self.assertTrue(fresh_ok, fresh_errs)

            raw.write_text("entity_id,event_ts,amount\nu1,2026-01-01,99.0\n", encoding="utf-8")
            stale_ok, stale_errs = data_contract_and_gates.verify_cache_freshness(manifest)
            self.assertFalse(stale_ok)
            self.assertTrue(any("Stale cache" in e for e in stale_errs))

            train = [{"entity_id": "u1", "event_ts": "2026-01-01", "x": 1}]
            test = [{"entity_id": "u2", "event_ts": "2026-02-01", "x": 2}]
            ok_split, errs_split = data_contract_and_gates.check_anti_leakage(train, test)
            self.assertTrue(ok_split, errs_split)

            leaky_test = [{"entity_id": "u1", "event_ts": "2025-12-31", "post_outcome": 1}]
            bad_split, bad_errs = data_contract_and_gates.check_anti_leakage(
                train, leaky_test, forbidden_feature_cols={"post_outcome"}
            )
            self.assertFalse(bad_split)
            self.assertEqual(len(bad_errs), 3)


if __name__ == "__main__":
    unittest.main()
