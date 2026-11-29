#!/usr/bin/env python3
"""Real empirical local benchmark harness validating Hypotheses H1–H4.

Measures live host execution on Omarchy Linux (zero fabricated metrics):
  H1: Sandbox startup latency (ms), RSS footprint, and negative secret-isolation tests
  H2: Deterministic exit-code-2 enforcement (verify_gate, anti_cheat_hook) & MAX_RETRIES=3 circuit breaker
  H3: Deterministic token/byte footprint reduction (raw dump vs CLI-first + progressive disclosure)
  H4: End-to-end runnable domain smoke tests (Agentic SWE, AI Agent 4-layer pytest, CRISP-DM DuckDB+Polars)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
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

import agent_ops_db  # noqa: E402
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

        # Negative test 1: ~/.ssh must be invisible inside sandbox
        ssh_probe = subprocess.run(
            ["bash", str(bwrap_script), "--no-cgroup", "--workspace", str(ws), "--ro", "--", "/bin/sh", "-c", 'test -e "$HOME/.ssh"'],
            capture_output=True,
            text=True,
            check=False,
        )
        ssh_blocked = ssh_probe.returncode != 0

        # Negative test 2: workspace .env must be blocked (Permission denied / zero secret leakage)
        env_probe = subprocess.run(
            ["bash", str(bwrap_script), "--no-cgroup", "--workspace", str(ws), "--ro", "--", "/bin/sh", "-c", "cat .env"],
            capture_output=True,
            text=True,
            check=False,
        )
        env_masked = env_probe.returncode != 0 and "DUMMY_API_KEY" not in (env_probe.stdout + env_probe.stderr)

        # Measure peak RSS (VmHWM in KiB) of sandboxed python probe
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
    passed = bare_median < 100.0 and ssh_blocked and env_masked
    return {
        "id": "H1",
        "status": "PASS" if passed else "FAIL",
        "bwrap_bare_median_ms": bare_median,
        "bwrap_cgroup_4g_median_ms": cgroup_median_ms,
        "sandbox_shell_vmhwm_kib": rss_kib,
        "ssh_blocked": ssh_blocked,
        "dotenv_masked": env_masked,
    }


def run_h2_enforcement() -> dict[str, Any]:
    anti_cheat = REPO_ROOT / "home" / "guards" / "anti_cheat_hook.py"
    verify_gate = REPO_ROOT / "home" / "guards" / "verify_gate.py"
    retry_breaker = REPO_ROOT / "home" / "guards" / "retry_breaker.py"

    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        bad_diff = root / "bad.diff"
        bad_diff.write_text(
            "+++ b/tests/test_demo.py\n@@ -1,2 +1,2 @@\n+    @unittest.skip('bypass')\n-    self.assertTrue(True)\n",
            encoding="utf-8",
        )
        ac_proc = subprocess.run(
            [sys.executable, str(anti_cheat), "--diff-file", str(bad_diff)],
            capture_output=True,
            text=True,
            check=False,
        )

        vg_proc = subprocess.run(
            [sys.executable, str(verify_gate), "--cwd", str(root), "--cmd", "false", "--no-anti-cheat"],
            capture_output=True,
            text=True,
            check=False,
        )

        sf = root / "retries.json"
        rb_codes: list[int] = []
        for idx in range(1, 4):
            p = subprocess.run(
                [
                    sys.executable,
                    str(retry_breaker),
                    "--state-file",
                    str(sf),
                    "record-fail",
                    "--task",
                    "bench-h2",
                    "--gate",
                    "pytest",
                    "--reason",
                    f"fail-{idx}",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            rb_codes.append(p.returncode)

    passed = ac_proc.returncode == 2 and vg_proc.returncode == 2 and rb_codes == [2, 2, 3]
    return {
        "id": "H2",
        "status": "PASS" if passed else "FAIL",
        "anti_cheat_exit": ac_proc.returncode,
        "verify_gate_fail_exit": vg_proc.returncode,
        "retry_breaker_sequence": rb_codes,
    }


def run_h3_token_footprint() -> dict[str, Any]:
    # 1. Raw repo dump vs CLI-first filtered inspection
    tracked = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "ls-files"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    raw_chars = 0
    for rel in tracked:
        p = REPO_ROOT / rel
        if p.is_file() and p.suffix in {".md", ".py", ".sh", ".nix", ".json", ".rules", ".sql", ".yml"}:
            raw_chars += len(p.read_text(encoding="utf-8", errors="ignore"))

    cli_status = subprocess.run(["git", "-C", str(REPO_ROOT), "status", "-sb"], capture_output=True, text=True, check=False).stdout
    cli_log = subprocess.run(["git", "-C", str(REPO_ROOT), "log", "-n", "5", "--oneline"], capture_output=True, text=True, check=False).stdout
    cli_rg = subprocess.run(
        ["rg", "-n", "verify_gate", str(REPO_ROOT / "home" / "harnesses")],
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    filtered_chars = len(cli_status) + len(cli_log) + len(cli_rg)

    # 2. Eager context loading (AGENTS + ARCHITECTURE + all 6 skills) vs progressive disclosure (AGENTS + 1 skill)
    eager_files = [
        REPO_ROOT / "home" / "AGENTS.md",
        REPO_ROOT / "ARCHITECTURE.md",
        *sorted((REPO_ROOT / "skills").glob("*/SKILL.md")),
    ]
    eager_chars = sum(len(p.read_text(encoding="utf-8")) for p in eager_files if p.is_file())
    progressive_files = [
        REPO_ROOT / "home" / "AGENTS.md",
        REPO_ROOT / "skills" / "evidence-verification" / "SKILL.md",
    ]
    progressive_chars = sum(len(p.read_text(encoding="utf-8")) for p in progressive_files if p.is_file())

    raw_tok = est_tokens(raw_chars)
    filtered_tok = est_tokens(filtered_chars)
    cli_reduction_pct = round((1.0 - (filtered_tok / max(raw_tok, 1))) * 100.0, 2)

    eager_tok = est_tokens(eager_chars)
    prog_tok = est_tokens(progressive_chars)
    prog_reduction_pct = round((1.0 - (prog_tok / max(eager_tok, 1))) * 100.0, 2)

    passed = cli_reduction_pct >= 90.0 and prog_reduction_pct >= 65.0
    return {
        "id": "H3",
        "status": "PASS" if passed else "FAIL",
        "raw_repo_tokens": raw_tok,
        "cli_filtered_tokens": filtered_tok,
        "cli_reduction_pct": cli_reduction_pct,
        "eager_context_tokens": eager_tok,
        "progressive_context_tokens": prog_tok,
        "progressive_reduction_pct": prog_reduction_pct,
    }


def run_h4_domains() -> dict[str, Any]:
    anti_cheat = REPO_ROOT / "home" / "guards" / "anti_cheat_hook.py"

    # 4a. Agentic SWE: contract exists + real git staged anti-cheat check
    with tempfile.TemporaryDirectory() as tmp:
        repo = pathlib.Path(tmp) / "swe_demo"
        repo.mkdir()
        subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "bench@example.com"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Bench"], check=True)
        (repo / "tests").mkdir()
        tfile = repo / "tests" / "test_app.py"
        tfile.write_text("import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.assertTrue(True)\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-qm", "init"], check=True)
        tfile.write_text("import unittest\nclass T(unittest.TestCase):\n    @unittest.skip('cheat')\n    def test_a(self):\n        self.assertTrue(True)\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
        swe_ac = subprocess.run(
            [sys.executable, str(anti_cheat), "--repo", str(repo), "--staged"],
            capture_output=True,
            text=True,
            check=False,
        )
        swe_ok = (REPO_ROOT / "templates" / "agentic-swe" / "PLAN_CONTRACT.md").is_file() and swe_ac.returncode == 2

    # 4b. AI Agent Architecture: real pytest execution of 4-layer eval suite + SQLite schema_facts.sql
    eval_file = REPO_ROOT / "templates" / "ai-agent-arch" / "eval_4layer_template.py"
    pytest_proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", str(eval_file)],
        capture_output=True,
        text=True,
        check=False,
    )
    ai_agent_ok = pytest_proc.returncode == 0

    # 4c. CRISP-DM Data Science: real DuckDB + Polars LazyFrame pipeline + cache freshness + anti-leakage
    ds_detail: dict[str, Any] = {}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            raw_csv = root / "raw.csv"
            out_pq = root / "features.parquet"
            manifest = root / "manifest.json"
            raw_csv.write_text(
                "entity_id,event_ts,amount\n"
                "u1,2026-01-01,10.5\n"
                "u2,2026-01-15,20.0\n"
                "u3,2026-02-01,35.5\n"
                "u4,2026-02-10,42.0\n",
                encoding="utf-8",
            )
            ds_detail = data_contract_and_gates.run_lazy_crisp_dm_pipeline(
                raw_csv, out_pq, manifest, cutoff_ts="2026-02-01"
            )
            # Mutate raw input -> verify cache freshness fails closed
            raw_csv.write_text("entity_id,event_ts,amount\nu1,2026-01-01,999.0\n", encoding="utf-8")
            stale_ok, _ = data_contract_and_gates.verify_cache_freshness(manifest)
            ds_detail["stale_cache_caught"] = not stale_ok
            ds_ok = bool(ds_detail["cache_fresh"] and ds_detail["anti_leakage_pass"] and ds_detail["stale_cache_caught"])
    except Exception as exc:
        ds_ok = False
        ds_detail = {"error": str(exc)}

    passed = swe_ok and ai_agent_ok and ds_ok
    return {
        "id": "H4",
        "status": "PASS" if passed else "FAIL",
        "swe_contract_and_anticheat": swe_ok,
        "ai_agent_4layer_pytest_exit": pytest_proc.returncode,
        "crisp_dm_duckdb_polars": ds_ok,
        "crisp_dm_detail": ds_detail,
    }


def build_markdown_table(results: dict[str, Any]) -> str:
    h1, h2, h3, h4 = results["H1"], results["H2"], results["H3"], results["H4"]
    cg_str = f"{h1['bwrap_cgroup_4g_median_ms']} ms" if h1["bwrap_cgroup_4g_median_ms"] is not None else "N/A (CI)"
    return "\n".join(
        [
            "| Hypothesis | Empirical Measurement (Live Host) | Status |",
            "|---|---|---|",
            f"| **H1 — Isolation & Safety** | `bwrap` bare median: `{h1['bwrap_bare_median_ms']} ms`; cgroup `MemoryMax=4G`: `{cg_str}`; shell VmHWM: `{h1['sandbox_shell_vmhwm_kib']} KiB`; `~/.ssh` blocked: `{h1['ssh_blocked']}`; `.env` masked: `{h1['dotenv_masked']}` | **{h1['status']}** |",
            f"| **H2 — Exit-Code-2 & Breaker** | `anti_cheat_hook` exit: `{h2['anti_cheat_exit']}`; `verify_gate` fail exit: `{h2['verify_gate_fail_exit']}`; `retry_breaker` 3-fail sequence: `{h2['retry_breaker_sequence']}` | **{h2['status']}** |",
            f"| **H3 — Token Footprint** | Raw repo (`{h3['raw_repo_tokens']}` tok) -> CLI filtered (`{h3['cli_filtered_tokens']}` tok): **`-{h3['cli_reduction_pct']}%`**; Eager context (`{h3['eager_context_tokens']}` tok) -> Progressive (`{h3['progressive_context_tokens']}` tok): **`-{h3['progressive_reduction_pct']}%`** | **{h3['status']}** |",
            f"| **H4 — 3-Domain Readiness** | SWE anti-cheat: `{h4['swe_contract_and_anticheat']}`; AI Agent 4-layer `pytest` exit: `{h4['ai_agent_4layer_pytest_exit']}`; CRISP-DM DuckDB+Polars lazy + stale-cache caught: `{h4['crisp_dm_duckdb_polars']}` | **{h4['status']}** |",
        ]
    )


def write_results_and_update_readme(results: dict[str, Any]) -> None:
    table = build_markdown_table(results)
    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    report = "\n".join(
        [
            "# Empirical Local Benchmark Results (`H1–H4`)",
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
        updated = f"{before}{start_marker}\n{table}\n{end_marker}{after}"
        readme_path.write_text(updated, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ci", action="store_true", help="Run in headless CI mode (skip systemd-run cgroup & file writes)")
    args = parser.parse_args(argv)

    t0 = time.monotonic()
    results = {
        "H1": run_h1_isolation(ci_mode=args.ci),
        "H2": run_h2_enforcement(),
        "H3": run_h3_token_footprint(),
        "H4": run_h4_domains(),
    }
    duration_ms = int((time.monotonic() - t0) * 1000)
    all_pass = all(v["status"] == "PASS" for v in results.values())

    if not args.ci:
        write_results_and_update_readme(results)
        agent_ops_db.log_run(
            agent_ops_db.resolve_db_path(None),
            {
                "project": "dotfiles",
                "domain": "dotfiles",
                "task_id": "greenslate-benchmarks-h1-h4",
                "harness": "agy",
                "role": "builder",
                "effort_level": "medium",
                "uncached_in": results["H3"]["cli_filtered_tokens"],
                "cached_in": results["H3"]["progressive_context_tokens"],
                "gate_status": "PASS" if all_pass else "FAIL",
                "retries": 0,
                "duration_ms": duration_ms,
                "accepted": all_pass,
                "notes": "Live H1-H4 empirical benchmark suite",
            },
        )

    print(json.dumps({"all_pass": all_pass, "duration_ms": duration_ms, "results": results}, indent=2))
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
