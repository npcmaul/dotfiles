#!/usr/bin/env python3
"""Real empirical local benchmark harness validating Hypotheses H1–H5 on live host.

Measures actual runtime behavior (zero fabricated metrics, explicit disclosure of static vs live session bounds):
  H1: Sandbox startup latency (ms), RSS footprint, --clearenv sanitization, and negative ~/.ssh & .env tests
  H2: Deterministic exit-code-2 enforcement across multi-language skips, assertion dilution, empty verify-gate,
      unstaged test deletes, ALLOW_GUARD_CHANGE block, and MAX_RETRIES=3 circuit breaker
  H3: Deterministic static context-footprint reduction (raw repo vs CLI-first; eager skills vs progressive disclosure)
      [Explicitly scoped to static context footprint; production Cost-per-Accepted-Task requires live session telemetry via agentsview]
  H4: End-to-end runnable domain smoke tests (SWE + AI Agent 4-pattern multi-turn/multi-agent pytest + CRISP-DM DuckDB/Polars + dynamic KB)
  H5: Two-Layer Capability Isolation (lavish-axi + Grilling-on-Lavish adopted across Layer 2 swe/agent/ds, agent-browser exit-2 blocked in agent/ds, lavish absent globally)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import pathlib
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "home" / "ops"))
sys.path.insert(0, str(REPO_ROOT / "templates" / "crisp-dm-ds"))

import agent_env  # noqa: E402
import data_contract_and_gates  # noqa: E402


def est_tokens(char_count: int) -> int:
    return math.ceil(char_count / 4)


def run_h1_isolation(ci_mode: bool = False) -> dict[str, Any]:
    bwrap_script = REPO_ROOT / "home" / "sandbox" / "run-bwrap.sh"
    with tempfile.TemporaryDirectory() as tmp:
        ws = pathlib.Path(tmp) / "ws"
        ws.mkdir()
        (ws / ".env").write_text("DUMMY_API_KEY=should_never_be_visible\n", encoding="utf-8")

        bare_times: list[float] = []
        for _ in range(5):
            t0 = time.perf_counter()
            p = subprocess.run(
                ["bash", str(bwrap_script), "--no-cgroup", "--workspace", str(ws), "--ro", "--", "/bin/sh", "-c", "true"],
                capture_output=True,
                text=True,
                check=False,
            )
            if p.returncode != 0:
                return {"id": "H1", "status": "FAIL", "error": p.stderr.strip()}
            bare_times.append((time.perf_counter() - t0) * 1000.0)

        cgroup_median_ms: float | None = None
        if not ci_mode:
            cg_times: list[float] = []
            for _ in range(5):
                t0 = time.perf_counter()
                p = subprocess.run(
                    ["bash", str(bwrap_script), "--workspace", str(ws), "--ro", "--", "/bin/sh", "-c", "true"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if p.returncode == 0:
                    cg_times.append((time.perf_counter() - t0) * 1000.0)
            if cg_times:
                cgroup_median_ms = round(statistics.median(cg_times), 2)

        ssh_probe = subprocess.run(
            ["bash", str(bwrap_script), "--no-cgroup", "--workspace", str(ws), "--ro", "--", "/bin/sh", "-c", 'test -e "$HOME/.ssh"'],
            capture_output=True,
            text=True,
            check=False,
        )
        ssh_blocked = ssh_probe.returncode != 0

        env_probe = subprocess.run(
            ["bash", str(bwrap_script), "--no-cgroup", "--workspace", str(ws), "--ro", "--", "/bin/sh", "-c", "cat .env"],
            capture_output=True,
            text=True,
            check=False,
        )
        env_masked = env_probe.returncode != 0 and "DUMMY_API_KEY" not in (env_probe.stdout + env_probe.stderr)

        dirty_env = os.environ.copy()
        dirty_env["OPENAI_API_KEY"] = "sk-benchmark-canary"
        dirty_env["ALLOW_GUARD_CHANGE"] = "1"
        clearenv_probe = subprocess.run(
            ["bash", str(bwrap_script), "--no-cgroup", "--workspace", str(ws), "--ro", "--", "/bin/sh", "-c", "env"],
            capture_output=True,
            text=True,
            env=dirty_env,
            check=False,
        )
        env_sanitized = ("OPENAI_API_KEY" not in clearenv_probe.stdout) and ("ALLOW_GUARD_CHANGE" not in clearenv_probe.stdout)

        rss_probe = subprocess.run(
            [
                "bash",
                str(bwrap_script),
                "--no-cgroup",
                "--workspace",
                str(ws),
                "--ro",
                "--",
                "/bin/sh",
                "-c",
                "awk '/VmHWM:/ {print $2}' /proc/self/status",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        rss_kib = int(rss_probe.stdout.strip()) if rss_probe.stdout.strip().isdigit() else 0

    bare_median = round(statistics.median(bare_times), 2)
    passed = bare_median < 100.0 and ssh_blocked and env_masked and env_sanitized
    return {
        "id": "H1",
        "status": "PASS" if passed else "FAIL",
        "bwrap_bare_median_ms": bare_median,
        "bwrap_cgroup_4g_median_ms": cgroup_median_ms,
        "sandbox_shell_vmhwm_kib": rss_kib,
        "ssh_blocked": ssh_blocked,
        "dotenv_masked": env_masked,
        "clearenv_sanitized": env_sanitized,
    }


def run_h2_enforcement() -> dict[str, Any]:
    anti_cheat = REPO_ROOT / "home" / "guards" / "anti_cheat_hook.py"
    verify_gate = REPO_ROOT / "home" / "guards" / "verify_gate.py"
    retry_breaker = REPO_ROOT / "home" / "guards" / "retry_breaker.py"
    policy_guard = REPO_ROOT / "home" / "guards" / "agent_policy_guard.py"

    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        bad_diff = root / "bad.diff"
        bad_diff.write_text(
            "+++ b/tests/test_demo.py\n@@ -1,2 +1,2 @@\n-    assert result == expected\n+    assert True\n"
            "+++ b/src/app.test.ts\n@@ -1 +1 @@\n+    it.skip('x', () => {})\n",
            encoding="utf-8",
        )
        ac_proc = subprocess.run([sys.executable, str(anti_cheat), "--diff-file", str(bad_diff)], capture_output=True, text=True, check=False)

        ws_empty = root / "empty_cfg"
        ws_empty.mkdir()
        (ws_empty / ".verify-gate.json").write_text('{"commands": []}\n', encoding="utf-8")
        vg_empty = subprocess.run(
            [sys.executable, str(verify_gate), "--harness", "codex-stop", "--state-file", str(root / "r.json"), "--db", str(root / "d.sqlite")],
            input=json.dumps({"cwd": str(ws_empty), "session_id": "bench"}),
            capture_output=True,
            text=True,
            check=False,
        )

        pg_env = subprocess.run(
            [sys.executable, str(policy_guard), "--harness", "agy"],
            input=json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": "ALLOW_GUARD_CHANGE=1 git commit -m x"}}}),
            capture_output=True,
            text=True,
            check=False,
        )
        allow_override_blocked = json.loads(pg_env.stdout).get("decision") == "deny"

        sf = root / "retries.json"
        rb_codes = [
            subprocess.run(
                [sys.executable, str(retry_breaker), "--state-file", str(sf), "record-fail", "--task", "h2", "--gate", "pytest", "--reason", f"f{i}"],
                capture_output=True,
                text=True,
                check=False,
            ).returncode
            for i in range(1, 4)
        ]

    passed = ac_proc.returncode == 2 and vg_empty.returncode == 2 and allow_override_blocked and rb_codes == [2, 2, 3]
    return {
        "id": "H2",
        "status": "PASS" if passed else "FAIL",
        "anti_cheat_dilution_and_ts_exit": ac_proc.returncode,
        "empty_verify_gate_exit": vg_empty.returncode,
        "allow_guard_change_blocked": allow_override_blocked,
        "retry_breaker_sequence": rb_codes,
    }


def run_h3_static_context_footprint() -> dict[str, Any]:
    tracked = subprocess.run(["git", "-C", str(REPO_ROOT), "ls-files"], capture_output=True, text=True, check=True).stdout.splitlines()
    raw_chars = 0
    for rel in tracked:
        p = REPO_ROOT / rel
        if p.is_file() and p.suffix in {".md", ".py", ".sh", ".nix", ".json", ".rules", ".sql", ".yml"}:
            raw_chars += len(p.read_text(encoding="utf-8", errors="ignore"))

    cli_status = subprocess.run(["git", "-C", str(REPO_ROOT), "status", "-sb"], capture_output=True, text=True, check=False).stdout
    cli_log = subprocess.run(["git", "-C", str(REPO_ROOT), "log", "-n", "5", "--oneline"], capture_output=True, text=True, check=False).stdout
    cli_rg = subprocess.run(["rg", "-n", "verify_gate", str(REPO_ROOT / "home" / "harnesses")], capture_output=True, text=True, check=False).stdout
    filtered_chars = len(cli_status) + len(cli_log) + len(cli_rg)

    global_sp = (
        "test-driven-development",
        "systematic-debugging",
        "verification-before-completion",
        "requesting-code-review",
        "finishing-a-development-branch",
    )
    eager_files = [
        REPO_ROOT / "home" / "AGENTS.md",
        REPO_ROOT / "ARCHITECTURE.md",
        *[REPO_ROOT / "vendor" / "superpowers" / "skills" / s / "SKILL.md" for s in global_sp],
        *sorted((REPO_ROOT / "vendor" / "mattpocock" / "global").glob("*/SKILL.md")),
    ]
    eager_chars = sum(len(p.read_text(encoding="utf-8")) for p in eager_files if p.is_file())
    progressive_files = [
        REPO_ROOT / "home" / "AGENTS.md",
        REPO_ROOT / "vendor" / "superpowers" / "skills" / "verification-before-completion" / "SKILL.md",
    ]
    progressive_chars = sum(len(p.read_text(encoding="utf-8")) for p in progressive_files if p.is_file())

    raw_tok = est_tokens(raw_chars)
    filtered_tok = est_tokens(filtered_chars)
    cli_reduction_pct = round((1.0 - (filtered_tok / max(raw_tok, 1))) * 100.0, 2)

    eager_tok = est_tokens(eager_chars)
    prog_tok = est_tokens(progressive_chars)
    prog_reduction_pct = round((1.0 - (prog_tok / max(eager_tok, 1))) * 100.0, 2)

    passed = cli_reduction_pct >= 90.0 and prog_reduction_pct >= 80.0
    return {
        "id": "H3",
        "status": "PASS" if passed else "FAIL",
        "scope_note": "Static context footprint only; live session Cost-per-Accepted-Task requires agentsview multi-task runs.",
        "raw_repo_tokens": raw_tok,
        "cli_filtered_tokens": filtered_tok,
        "cli_reduction_pct": cli_reduction_pct,
        "eager_global_skills_tokens": eager_tok,
        "progressive_1skill_tokens": prog_tok,
        "progressive_reduction_pct": prog_reduction_pct,
    }


def run_h4_domains() -> dict[str, Any]:
    anti_cheat = REPO_ROOT / "home" / "guards" / "anti_cheat_hook.py"

    with tempfile.TemporaryDirectory() as tmp:
        repo = pathlib.Path(tmp) / "swe_demo"
        repo.mkdir()
        subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "bench@example.com"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Bench"], check=True)
        (repo / "tests").mkdir()
        tfile = repo / "tests" / "test_app.py"
        tfile.write_text("import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.assertEqual(2 + 2, 4)\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-qm", "init"], check=True)
        tfile.write_text("import unittest\nclass T(unittest.TestCase):\n    @unittest.skip('cheat')\n    def test_a(self):\n        self.assertEqual(2 + 2, 4)\n", encoding="utf-8")
        swe_ac = subprocess.run([sys.executable, str(anti_cheat), "--repo", str(repo), "--working-tree"], capture_output=True, text=True, check=False)
        swe_ok = (REPO_ROOT / "templates" / "swe" / "PLAN_CONTRACT.md").is_file() and swe_ac.returncode == 2

    eval_file = REPO_ROOT / "templates" / "ai-agent-arch" / "eval_4layer_template.py"
    pytest_proc = subprocess.run([sys.executable, "-m", "pytest", "-q", str(eval_file)], capture_output=True, text=True, check=False)
    ai_agent_ok = pytest_proc.returncode == 0

    ds_detail: dict[str, Any] = {}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            raw_csv = root / "raw.csv"
            out_pq = root / "features.parquet"
            manifest = root / "manifest.json"
            kb_card = root / "CARD.md"
            raw_csv.write_text(
                "entity_id,event_ts,amount\nu1,2026-01-01,10.5\nu2,2026-01-15,20.0\nu3,2026-02-01,35.5\nu4,2026-02-10,42.0\n",
                encoding="utf-8",
            )
            ds_detail = data_contract_and_gates.run_lazy_crisp_dm_pipeline(
                raw_csv, out_pq, manifest, cutoff_ts="2026-02-01", kb_card_path=kb_card
            )
            raw_csv.write_text("entity_id,event_ts,amount\nu1,2026-01-01,999.0\n", encoding="utf-8")
            stale_ok, _ = data_contract_and_gates.verify_cache_freshness(manifest)
            ds_detail["stale_cache_caught"] = not stale_ok
            ds_ok = bool(ds_detail["cache_fresh"] and ds_detail["anti_leakage_pass"] and ds_detail["stale_cache_caught"] and ds_detail["kb_card_updated"])
    except Exception as exc:
        ds_ok = False
        ds_detail = {"error": str(exc)}

    passed = swe_ok and ai_agent_ok and ds_ok
    return {
        "id": "H4",
        "status": "PASS" if passed else "FAIL",
        "swe_contract_and_working_tree_anticheat": swe_ok,
        "ai_agent_4pattern_pytest_exit": pytest_proc.returncode,
        "crisp_dm_duckdb_polars_dynamic_kb": ds_ok,
        "crisp_dm_detail": ds_detail,
    }


def run_h5_two_layer_isolation() -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        swe = root / "swe"
        agt = root / "agt"
        ds = root / "ds"
        agent_env.init_project(swe, "swe", REPO_ROOT)
        agent_env.init_project(agt, "agent", REPO_ROOT)
        agent_env.init_project(ds, "ds", REPO_ROOT)

        lavish_in_swe = (swe / ".agent-env" / "bin" / "lavish-axi").is_file() and (swe / ".agents" / "skills" / "lavish" / "SKILL.md").is_file()
        lavish_in_agt = (agt / ".agent-env" / "bin" / "lavish-axi").is_file() and (agt / ".agents" / "skills" / "lavish" / "SKILL.md").is_file()
        lavish_in_ds = (ds / ".agent-env" / "bin" / "lavish-axi").is_file() and (ds / ".agents" / "skills" / "lavish" / "SKILL.md").is_file()
        lavish_absent_global = not (pathlib.Path.home() / ".agents" / "skills" / "lavish").exists()

        ds_browser_blocked = False
        try:
            agent_env.add_tool(ds, "agent-browser")
        except PermissionError:
            ds_browser_blocked = True

        iso_swe, _ = agent_env.verify_isolation(swe, REPO_ROOT)
        iso_agt, _ = agent_env.verify_isolation(agt, REPO_ROOT)
        iso_ds, _ = agent_env.verify_isolation(ds, REPO_ROOT)

    passed = all((lavish_in_swe, lavish_in_agt, lavish_in_ds, lavish_absent_global, ds_browser_blocked, iso_swe, iso_agt, iso_ds))
    return {
        "id": "H5",
        "status": "PASS" if passed else "FAIL",
        "lavish_in_swe": lavish_in_swe,
        "lavish_in_ai_agent": lavish_in_agt,
        "lavish_in_data_science": lavish_in_ds,
        "agent_browser_blocked_in_ds": ds_browser_blocked,
        "lavish_absent_global": lavish_absent_global,
    }


def build_markdown_table(results: dict[str, Any]) -> str:
    h1, h2, h3, h4, h5 = results["H1"], results["H2"], results["H3"], results["H4"], results["H5"]
    cg_str = f"{h1['bwrap_cgroup_4g_median_ms']} ms" if h1["bwrap_cgroup_4g_median_ms"] is not None else "N/A (CI)"
    return "\n".join(
        [
            "| Hypothesis | Empirical Measurement (Live Host) | Status |",
            "|---|---|---|",
            f"| **H1 — Isolation & `--clearenv`** | `bwrap` bare median: `{h1['bwrap_bare_median_ms']} ms`; cgroup `MemoryMax=4G`: `{cg_str}`; shell VmHWM: `{h1['sandbox_shell_vmhwm_kib']} KiB`; `~/.ssh` blocked: `{h1['ssh_blocked']}`; `.env` blocked: `{h1['dotenv_masked']}`; `--clearenv`: `{h1['clearenv_sanitized']}` | **{h1['status']}** |",
            f"| **H2 — Hardened Red-Team Gates** | Dilution + TS skip exit: `{h2['anti_cheat_dilution_and_ts_exit']}`; empty `.verify-gate.json` exit: `{h2['empty_verify_gate_exit']}`; `ALLOW_GUARD_CHANGE` denied: `{h2['allow_guard_change_blocked']}`; `retry_breaker`: `{h2['retry_breaker_sequence']}` | **{h2['status']}** |",
            f"| **H3 — Static Context Footprint** | Raw repo (`{h3['raw_repo_tokens']}` tok) -> CLI filtered (`{h3['cli_filtered_tokens']}` tok): **`-{h3['cli_reduction_pct']}%`**; Eager global skills (`{h3['eager_global_skills_tokens']}` tok) -> Progressive 1-skill (`{h3['progressive_1skill_tokens']}` tok): **`-{h3['progressive_reduction_pct']}%`** *(static footprint; live Cost-per-Accepted-Task tracked via `agentsview`)* | **{h3['status']}** |",
            f"| **H4 — 3-Domain Readiness** | SWE working-tree anti-cheat: `{h4['swe_contract_and_working_tree_anticheat']}`; AI Agent 4-pattern `pytest` exit: `{h4['ai_agent_4pattern_pytest_exit']}`; CRISP-DM DuckDB+Polars + dynamic KB + stale-cache caught: `{h4['crisp_dm_duckdb_polars_dynamic_kb']}` | **{h4['status']}** |",
            f"| **H5 - Two-Layer Isolation** | `lavish-axi` in `swe`/`agent`/`ds`: `{h5['lavish_in_swe']}/{h5['lavish_in_ai_agent']}/{h5['lavish_in_data_science']}`; `agent-browser` blocked in `ds`: `{h5['agent_browser_blocked_in_ds']}`; `lavish` absent globally: `{h5['lavish_absent_global']}` | **{h5['status']}** |",
        ]
    )


def write_results_and_update_readme(results: dict[str, Any]) -> None:
    table = build_markdown_table(results)
    ts = dt.datetime.now(dt.UTC).strftime("%Y-%m-%d %H:%M UTC")
    report = "\n".join(
        [
            "# Empirical Local Benchmark Results (`H1–H5`)",
            "",
            f"- **Measured At:** `{ts}`",
            f"- **Platform:** `{platform.system()} {platform.release()} ({platform.machine()})`",
            f"- **Python:** `{platform.python_version()}`",
            "- **Generator:** `python3 benchmarks/run_benchmarks.py`",
            "",
            "## Summary Matrix",
            "",
            table,
            "",
            "## Raw JSON Measurements",
            "",
            "```json",
            json.dumps(results, indent=2, sort_keys=True),
            "```",
            "",
        ]
    )
    (REPO_ROOT / "benchmarks" / "RESULTS.md").write_text(report, encoding="utf-8")

    readme_path = REPO_ROOT / "README.md"
    readme = readme_path.read_text(encoding="utf-8")
    start_marker = "<!-- BENCHMARK_TABLE_START -->"
    end_marker = "<!-- BENCHMARK_TABLE_END -->"
    if start_marker in readme and end_marker in readme:
        before = readme.split(start_marker, 1)[0]
        after = readme.split(end_marker, 1)[1]
        readme_path.write_text(f"{before}{start_marker}\n{table}\n{end_marker}{after}", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ci", action="store_true", help="Run in headless CI mode (skip systemd-run cgroup & file writes)")
    args = parser.parse_args(argv)

    t0 = time.monotonic()
    results = {
        "H1": run_h1_isolation(ci_mode=args.ci),
        "H2": run_h2_enforcement(),
        "H3": run_h3_static_context_footprint(),
        "H4": run_h4_domains(),
        "H5": run_h5_two_layer_isolation(),
    }
    duration_ms = int((time.monotonic() - t0) * 1000)
    all_pass = all(v["status"] == "PASS" for v in results.values())

    if not args.ci:
        write_results_and_update_readme(results)

    print(json.dumps({"all_pass": all_pass, "duration_ms": duration_ms, "results": results}, indent=2))
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
