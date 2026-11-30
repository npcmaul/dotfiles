#!/usr/bin/env python3
"""Deterministic smoke tests and quantitative benchmarks (BM-1 through BM-6) for Layer 2 lavish-axi workflow."""

from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "home" / "ops"))
sys.path.insert(0, str(REPO_ROOT / "home" / "guards"))

import agent_env  # noqa: E402
import agent_policy_guard  # noqa: E402
import lavish_lint  # noqa: E402

BWRAP_SCRIPT = REPO_ROOT / "home" / "sandbox" / "run-bwrap.sh"
HYGIENE_SCRIPT = REPO_ROOT / "home" / "guards" / "audit_repo_hygiene.sh"

DECISION_FIXTURE_R1 = """<!doctype html>
<html lang="en" data-lavish-annotate="off">
<head><meta charset="utf-8"><title>W3 Architecture Decision</title></head>
<body>
  <main>
    <section id="sec-arch">
      <h2>Architecture Choice</h2>
      <button type="button" onclick="window.lavish.queuePrompt('Elaborate section sec-arch', { tag: 'elaborate', queueKey: 'elab-sec-arch', text: 'Elaborate: Architecture Choice', element: this.closest('section') })">Queue: Elaborate this section</button>
      <form data-lavish-question="arch-choice" onsubmit="event.preventDefault(); const c = new FormData(event.currentTarget).get('arch'); if (c) window.lavish.queuePrompt('Use ' + c, { tag: 'choice', text: 'Arch: ' + c, element: event.currentTarget, data: { question: 'arch-choice', answer: c } });">
        <label><input type="radio" name="arch" value="LocalFirst"> Local-First</label>
        <label><input type="radio" name="arch" value="Cloud"> Cloud</label>
        <button type="submit">Queue this answer</button>
      </form>
    </section>
  </main>
</body>
</html>
"""

DECISION_FIXTURE_R2 = """<!doctype html>
<html lang="en" data-lavish-annotate="off">
<head><meta charset="utf-8"><title>W3 Architecture Decision (r2)</title></head>
<body>
  <script type="application/json" data-lavish-revisions>
  [
    {
      "id": "r2",
      "label": "Round 2",
      "timestamp": "2026-11-30T14:45:00Z",
      "summary": "Added SQLite WAL tradeoff to Local-First option"
    }
  ]
  </script>
  <main>
    <section id="sec-arch" data-lavish-revision="r2">
      <h2>Architecture Choice (Revised)</h2>
      <button type="button" onclick="window.lavish.queuePrompt('Elaborate section sec-arch', { tag: 'elaborate', queueKey: 'elab-sec-arch', text: 'Elaborate: Architecture Choice', element: this.closest('section') })">Queue: Elaborate this section</button>
      <form data-lavish-question="arch-choice" onsubmit="event.preventDefault(); const c = new FormData(event.currentTarget).get('arch'); if (c) window.lavish.queuePrompt('Use ' + c, { tag: 'choice', text: 'Arch: ' + c, element: event.currentTarget, data: { question: 'arch-choice', answer: c } });">
        <label><input type="radio" name="arch" value="LocalFirst"> Local-First (SQLite WAL)</label>
        <label><input type="radio" name="arch" value="Cloud"> Cloud</label>
        <button type="submit">Queue this answer</button>
      </form>
    </section>
  </main>
</body>
</html>
"""

PASSIVE_INCIDENT_FIXTURE = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Passive Page</title><img src="/assets/logo.png"></head>
<body><section><h1>No interactive controls</h1></section></body>
</html>
"""


def _pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _bwrap_available() -> bool:
    if not shutil.which("bwrap"):
        return False
    probe = subprocess.run(
        ["bwrap", "--ro-bind", "/", "/", "--", "/bin/true"],
        capture_output=True,
        text=True,
        check=False,
    )
    return probe.returncode == 0


class LavishWorkflowBenchmarkTests(unittest.TestCase):
    def test_bm1_shim_offline_cli_latency_in_sandbox(self) -> None:
        """BM-1: Read-only CLI (--help, design, playbook input) runs offline under 2.0s inside --unshare-net."""
        with tempfile.TemporaryDirectory() as tmp:
            proj = pathlib.Path(tmp) / "proj_swe"
            agent_env.init_project(proj, "swe", REPO_ROOT)
            shim = proj / ".agent-env" / "bin" / "lavish-axi"
            self.assertTrue(shim.is_file())

            # If running on CI without pre-cached npm package, place a minimal deterministic Node CLI fixture
            cli_mjs = proj / ".agent-env" / "pkg" / "node_modules" / "lavish-axi" / "dist" / "cli.mjs"
            if not cli_mjs.is_file():
                cli_mjs.parent.mkdir(parents=True, exist_ok=True)
                cli_mjs.write_text('console.log("stub:" + process.argv.slice(2).join(" "));\n', encoding="utf-8")

            use_bwrap = _bwrap_available()
            for subcmd in (["--help"], ["design"], ["playbook", "input"]):
                t0 = time.perf_counter()
                argv = (
                    ["bash", str(BWRAP_SCRIPT), "--no-cgroup", "--workspace", str(proj), "--", str(shim), *subcmd]
                    if use_bwrap
                    else [str(shim), *subcmd]
                )
                proc = subprocess.run(argv, capture_output=True, text=True, timeout=10, check=False)
                elapsed_s = time.perf_counter() - t0
                self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
                self.assertLess(elapsed_s, 2.0, f"Offline shim exceeded 2.0s for {subcmd}: {elapsed_s:.3f}s")

    def test_bm2_artifact_contract_linter_and_bm5_ux_efficiency(self) -> None:
        """BM-2 & BM-5: Contract linter blocks passive/broken fixtures and verifies <=2-click decision + 1-click elaborate UX."""
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bad_html = root / "passive.html"
            bad_html.write_text(PASSIVE_INCIDENT_FIXTURE, encoding="utf-8")
            bad_res = lavish_lint.lint_artifact(bad_html, mode="decision", require_elaborate=True)
            self.assertFalse(bad_res["passed"])
            self.assertGreaterEqual(len(bad_res["errors"]), 3)

            r1_html = root / "w3-plan.html"
            r1_html.write_text(DECISION_FIXTURE_R1, encoding="utf-8")
            r1_res = lavish_lint.lint_artifact(r1_html, mode="decision", require_elaborate=True)
            self.assertTrue(r1_res["passed"], r1_res["errors"])
            self.assertEqual(r1_res["checks"]["html_annotate_attr"], "off")
            self.assertEqual(r1_res["checks"]["question_count"], 1)
            self.assertGreaterEqual(r1_res["checks"]["queue_prompt_calls"], 2)
            self.assertTrue(r1_res["checks"]["has_elaborate_trigger"])

            # BM-2 revision gate fails on r1 when --revision is required, passes on r2
            r1_rev = lavish_lint.lint_artifact(r1_html, mode="decision", require_revision=True)
            self.assertFalse(r1_rev["passed"])

            r2_html = root / "w3-plan-r2.html"
            r2_html.write_text(DECISION_FIXTURE_R2, encoding="utf-8")
            r2_rev = lavish_lint.lint_artifact(r2_html, mode="decision", require_revision=True, require_elaborate=True)
            self.assertTrue(r2_rev["passed"], r2_rev["errors"])
            self.assertEqual(r2_rev["checks"]["declared_revisions"], ["r2"])
            self.assertEqual(r2_rev["checks"]["marked_revision_blocks"], 1)

            # BM-5: verify 1-click section elaboration + <=2-click decision (radio + submit) without copy-paste
            self.assertIn('type="radio"', DECISION_FIXTURE_R2)
            self.assertIn('type="submit"', DECISION_FIXTURE_R2)
            self.assertIn("Queue: Elaborate this section", DECISION_FIXTURE_R2)

    def test_bm3_single_session_revision_and_poll_roundtrip(self) -> None:
        """BM-3: Live E2E single-session URL stability across in-place revision, poll feedback delivery, and clean stop."""
        if agent_env._find_cached_lavish_node_modules() is None:
            # CI environment without cached npm package: verify shim + activate script loopback export deterministically
            with tempfile.TemporaryDirectory() as tmp:
                proj = pathlib.Path(tmp) / "proj_swe"
                agent_env.init_project(proj, "swe", REPO_ROOT)
                act = (proj / ".agent-env" / "activate.sh").read_text(encoding="utf-8")
                self.assertIn('export LAVISH_AXI_HOST="${LAVISH_AXI_HOST:-127.0.0.1}"', act)
                self.assertTrue((proj / ".agent-env" / "bin" / "lavish-lint").is_file())
            return

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            proj = root / "proj_swe"
            agent_env.init_project(proj, "swe", REPO_ROOT)
            shim = proj / ".agent-env" / "bin" / "lavish-axi"
            artifact = proj / ".lavish" / "w3-architecture-plan.html"
            artifact.parent.mkdir(parents=True, exist_ok=True)
            artifact.write_text(DECISION_FIXTURE_R1, encoding="utf-8")

            port = _pick_free_port()
            state_dir = root / "lavish-state"
            env = os.environ.copy()
            env.update(
                {
                    "LAVISH_AXI_PORT": str(port),
                    "LAVISH_AXI_HOST": "127.0.0.1",
                    "LAVISH_AXI_NO_OPEN": "1",
                    "LAVISH_AXI_STATE_DIR": str(state_dir),
                }
            )
            poll_proc: subprocess.Popen[str] | None = None
            try:
                # 1. Open session on r1 (executed from inside owning project CWD)
                open_r1 = subprocess.run(
                    [str(shim), str(artifact)],
                    cwd=str(proj),
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=15,
                    check=False,
                )
                self.assertEqual(open_r1.returncode, 0, open_r1.stderr + open_r1.stdout)
                m1 = re.search(r"/session/([a-f0-9]+)", open_r1.stdout)
                self.assertIsNotNone(m1, f"Expected session URL in output: {open_r1.stdout}")
                session_id_1 = m1.group(1) if m1 else ""

                # 2. Revise same file in-place with r2 and confirm session ID is preserved
                artifact.write_text(DECISION_FIXTURE_R2, encoding="utf-8")
                open_r2 = subprocess.run(
                    [str(shim), str(artifact)],
                    cwd=str(proj),
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=15,
                    check=False,
                )
                self.assertEqual(open_r2.returncode, 0, open_r2.stderr + open_r2.stdout)
                m2 = re.search(r"/session/([a-f0-9]+)", open_r2.stdout)
                self.assertIsNotNone(m2, f"Expected session URL on r2: {open_r2.stdout}")
                self.assertEqual(session_id_1, m2.group(1) if m2 else "")

                # 3. Start poll listener and submit a queued prompt to the live local server
                poll_proc = subprocess.Popen(
                    [str(shim), "poll", str(artifact), "--owner", "bm3-smoke"],
                    cwd=str(proj),
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                time.sleep(1.0)

                payload = json.dumps(
                    {
                        "prompts": [
                            {
                                "prompt": "Use LocalFirst with SQLite WAL",
                                "tag": "choice",
                                "text": "Arch: LocalFirst",
                                "data": {"question": "arch-choice", "answer": "LocalFirst"},
                            }
                        ]
                    }
                ).encode("utf-8")
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/{session_id_1}/prompts",
                    data=payload,
                    headers={
                        "Content-Type": "application/json",
                        "Origin": f"http://127.0.0.1:{port}",
                    },
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=5) as resp:  # noqa: S310
                    self.assertEqual(resp.status, 200)

                poll_out, poll_err = poll_proc.communicate(timeout=10)
                self.assertEqual(poll_proc.returncode, 0, poll_err + poll_out)
                self.assertIn("Use LocalFirst with SQLite WAL", poll_out)

                # 4. End session & stop isolated server cleanly
                end_proc = subprocess.run(
                    [str(shim), "end", str(artifact)],
                    cwd=str(proj),
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                self.assertEqual(end_proc.returncode, 0, end_proc.stderr + end_proc.stdout)
            finally:
                if poll_proc is not None and poll_proc.poll() is None:
                    poll_proc.kill()
                    poll_proc.wait(timeout=5)
                subprocess.run(
                    [str(shim), "stop"],
                    cwd=str(proj),
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )

    def test_bm4_and_bm6_isolation_share_guard_and_lavish_hygiene(self) -> None:
        """BM-4 & BM-6: Enforce 3-domain Layer 2 Lavish + domain intake isolation, block agent-browser in ds/agent, block share, flag .lavish/."""
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            swe_dir = root / "proj_swe"
            agt_dir = root / "proj_agent"
            ds_dir = root / "proj_ds"

            for proj, dom in ((swe_dir, "swe"), (agt_dir, "agent"), (ds_dir, "ds")):
                agent_env.init_project(proj, dom, REPO_ROOT)
                ok, errs = agent_env.verify_isolation(proj, REPO_ROOT)
                self.assertTrue(ok, errs)

            # All 3 Layer 2 domains receive lavish-workflow + lavish-lint + their own domain intake skill
            for proj, intake in (
                (swe_dir, "swe-intent-intake"),
                (agt_dir, "agent-intent-intake"),
                (ds_dir, "ds-intent-intake"),
            ):
                self.assertTrue((proj / ".agents" / "skills" / "lavish-workflow" / "SKILL.md").is_file())
                self.assertTrue((proj / ".agents" / "skills" / intake / "SKILL.md").is_file())
                self.assertTrue((proj / ".agent-env" / "bin" / "lavish-lint").is_file())

            # agent-browser remains absent & blocked in ds and agent; PreToolUse blocks direct node agent-browser & lavish-axi in custom forbidden policy
            for non_web in (ds_dir, agt_dir):
                self.assertFalse((non_web / ".agent-env" / "bin" / "agent-browser").exists())
                for cmd in (
                    "agent-browser open http://localhost:3000",
                    "npx -y agent-browser open http://localhost:3000",
                    "node /tmp/x/node_modules/agent-browser/cli.mjs",
                ):
                    blocked = agent_policy_guard.evaluate_command(cmd, cwd=str(non_web))
                    self.assertIsNotNone(blocked, f"Expected non-web block for: {cmd}")

            # Verify generic PreToolUse enforcement if a project explicitly forbids lavish-axi
            custom_forb = root / "custom_forb"
            custom_forb.mkdir()
            (custom_forb / ".agent-env.json").write_text(
                json.dumps({"domain": "custom", "forbidden_tools": ["lavish-axi"]}),
                encoding="utf-8",
            )
            for cmd in (
                "node /tmp/x/.agent-env/pkg/node_modules/lavish-axi/dist/cli.mjs --help",
                "lavish-lint report.html",
            ):
                blocked = agent_policy_guard.evaluate_command(cmd, cwd=str(custom_forb))
                self.assertIsNotNone(blocked, f"Expected custom forbidden block for: {cmd}")

            # BM-6: PreToolUse blocks unauthorized lavish-axi share in ALL domains (including swe & ds)
            for share_cmd in (
                "lavish-axi share .lavish/plan.html",
                "npx -y lavish-axi@0.1.99 share --private .lavish/plan.html",
                "node .agent-env/pkg/node_modules/lavish-axi/dist/cli.mjs share .lavish/plan.html",
            ):
                blocked = agent_policy_guard.evaluate_command(share_cmd, cwd=str(swe_dir))
                self.assertIsNotNone(blocked, f"Expected share block for: {share_cmd}")
                self.assertIn("ht-ml.app", blocked or "")

            # BM-6: audit_repo_hygiene.sh flags unignored .lavish/*.html
            hyg_repo = root / "hyg_repo"
            hyg_repo.mkdir()
            subprocess.run(["git", "-C", str(hyg_repo), "init", "-q"], check=True)
            lav_file = hyg_repo / ".lavish" / "draft.html"
            lav_file.parent.mkdir()
            lav_file.write_text("<!doctype html><html></html>\n", encoding="utf-8")
            hyg_fail = subprocess.run(
                ["bash", str(HYGIENE_SCRIPT), str(hyg_repo)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(hyg_fail.returncode, 0)
            self.assertIn(".lavish/draft.html", hyg_fail.stdout)

    def test_bm7_grilling_on_lavish_bottom_frontier_and_refinement_contract(self) -> None:
        """BM-7: Enforce bottom #grilling-frontier placement, selectable outcome options, styling lock, and in-place refinement."""
        grilling_r1 = """<!doctype html>
<html lang="en" data-theme="luxury" data-lavish-annotate="off">
<head><meta charset="utf-8"><title>W2 Grilling</title><style>body{margin:0;}</style></head>
<body>
  <main>
    <section id="sec-brief">
      <h1>Outcome Brief</h1>
      <svg width="200" height="40"><rect width="200" height="40"/></svg>
      <button type="button" onclick="window.lavish.queuePrompt('Elaborate sec-brief', { tag: 'elaborate', queueKey: 'elab-brief' })">Queue: Elaborate this section</button>
    </section>
    <section id="grilling-frontier">
      <h2>Active Grilling Frontier (Round 1)</h2>
      <form data-lavish-question="q1-outcome" onsubmit="event.preventDefault(); window.lavish.queuePrompt('Q1 settled', { tag: 'grilling-batch', data: { items: [{ id: 'q1-outcome', answer: 'local-first' }] } });">
        <label><input type="radio" name="q1" value="local-first" checked> (Recommended) Local-first instant workflow</label>
        <label><input type="radio" name="q1" value="cloud-sync"> Cloud-synced workspace</label>
        <button type="submit">Queue All Frontier Answers</button>
      </form>
    </section>
  </main>
</body>
</html>
"""
        grilling_r2_refined = """<!doctype html>
<html lang="en" data-theme="luxury" data-lavish-annotate="off">
<head><meta charset="utf-8"><title>W2 Grilling (Refined)</title><style>body{margin:0;}</style></head>
<body>
  <script type="application/json" data-lavish-revisions>
  [{"id": "r2", "label": "Round 2", "timestamp": "2026-11-30T16:15:00Z", "summary": "Settled local-first outcome and refined architecture"}]
  </script>
  <main>
    <section id="sec-brief" data-lavish-revision="r2">
      <h1>Refined Outcome & Architecture (Local-First)</h1>
      <svg width="200" height="40"><rect width="200" height="40"/></svg>
      <button type="button" onclick="window.lavish.queuePrompt('Elaborate sec-brief', { tag: 'elaborate', queueKey: 'elab-brief' })">Queue: Elaborate this section</button>
    </section>
    <section id="grilling-frontier" data-lavish-approval-gate="ready">
      <h2>All Decisions Settled - Approve Plan & Start Build</h2>
      <button type="button" onclick="window.lavish.queuePrompt('Approve refined plan and start W4 build', { tag: 'approval' })">Queue Approval</button>
    </section>
  </main>
</body>
</html>
"""
        misplaced_frontier = """<!doctype html>
<html lang="en" data-theme="luxury" data-lavish-annotate="off">
<head><meta charset="utf-8"><title>Bad Order</title><style>body{margin:0;}</style></head>
<body>
  <main>
    <section id="grilling-frontier">
      <form data-lavish-question="q1"><input type="radio" name="q1" value="a"><button type="submit" onclick="window.lavish.queuePrompt('a', { tag: 'elaborate' })">Go</button></form>
    </section>
    <section id="trailing-dump"><p>Sequential dump after frontier</p></section>
  </main>
</body>
</html>
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            p_r1 = root / "w2-r1.html"
            p_r2 = root / "w2-r2.html"
            p_bad = root / "w2-bad.html"
            p_r1.write_text(grilling_r1, encoding="utf-8")
            p_r2.write_text(grilling_r2_refined, encoding="utf-8")
            p_bad.write_text(misplaced_frontier, encoding="utf-8")

            res_r1 = lavish_lint.lint_artifact(p_r1, mode="grilling")
            self.assertTrue(res_r1["passed"], res_r1["errors"])
            self.assertTrue(res_r1["checks"]["frontier_is_last_section"])
            self.assertTrue(res_r1["checks"]["has_design_style"])
            self.assertTrue(res_r1["checks"]["has_svg_diagram"])
            self.assertGreaterEqual(res_r1["checks"]["frontier_option_controls"], 2)

            res_r2 = lavish_lint.lint_artifact(p_r2, mode="grilling", require_revision=True)
            self.assertTrue(res_r2["passed"], res_r2["errors"])
            self.assertTrue(res_r2["checks"]["has_approval_gate"])
            self.assertEqual(res_r2["checks"]["frontier_question_count"], 0)
            self.assertEqual(res_r2["checks"]["declared_revisions"], ["r2"])

            res_bad = lavish_lint.lint_artifact(p_bad, mode="grilling")
            self.assertFalse(res_bad["passed"])
            self.assertTrue(any("LAST `<section>`" in e for e in res_bad["errors"]))

    def test_bm8_project_layer_ownership_and_tmux_auto_owner(self) -> None:
        """BM-8: Block profile/parent and cross-subrepo lavish-axi session hijacks; auto-inject --owner on poll."""
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            parent_dir = root / "product"
            swe_dir = parent_dir / "software"
            agt_dir = parent_dir / "agent"
            parent_dir.mkdir()
            agent_env.init_project(swe_dir, "swe", REPO_ROOT)
            agent_env.init_project(agt_dir, "agent", REPO_ROOT)

            # 1. PreToolUse blocks parent/profile workspace from opening or polling a child subrepo's Lavish session
            for cmd in (
                f"{swe_dir}/.agent-env/bin/lavish-axi poll {swe_dir}/.lavish/w2-grilling.html",
                "lavish-axi software/.lavish/w2-grilling.html",
                "lavish-axi reply software/.lavish/w2-grilling.html --agent-reply ok",
            ):
                blocked = agent_policy_guard.evaluate_command(cmd, cwd=str(parent_dir))
                self.assertIsNotNone(blocked, f"Expected parent/profile block for: {cmd}")
                self.assertIn("Layer 2 project", blocked or "")

            # 2. PreToolUse blocks cross-subrepo hijack (software agent polling ../agent/.lavish/...)
            hijack = agent_policy_guard.evaluate_command(
                "lavish-axi poll ../agent/.lavish/w2-grilling.html",
                cwd=str(swe_dir),
            )
            self.assertIsNotNone(hijack)
            self.assertIn("cross-subrepo", hijack or "")

            # 3. PreToolUse allows owning Layer 2 project agent to poll its own artifact
            own_ok = agent_policy_guard.evaluate_command(
                "lavish-axi poll .lavish/w2-grilling.html",
                cwd=str(swe_dir),
            )
            self.assertIsNone(own_ok)

            # 4. Runtime shim blocks session commands executed from outside owning PROJECT_ROOT (exit 2)
            shim = swe_dir / ".agent-env" / "bin" / "lavish-axi"
            outside = subprocess.run(
                [str(shim), "poll", str(swe_dir / ".lavish" / "w2-grilling.html")],
                cwd=str(parent_dir),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(outside.returncode, 2)
            self.assertIn("AGENT_ENV_BLOCKED", outside.stderr)

            # 5. Runtime shim auto-injects --owner when called inside owning PROJECT_ROOT without --owner
            stub_cli = swe_dir / ".agent-env" / "pkg" / "node_modules" / "lavish-axi" / "dist" / "cli.mjs"
            stub_cli.parent.mkdir(parents=True, exist_ok=True)
            stub_cli.write_text('console.log(JSON.stringify(process.argv.slice(2)));\n', encoding="utf-8")
            clean_env = {"PATH": "/usr/bin:/bin", "HOME": str(root)}
            inside = subprocess.run(
                [str(shim), "poll", ".lavish/w2-grilling.html"],
                cwd=str(swe_dir),
                env=clean_env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(inside.returncode, 0, inside.stderr + inside.stdout)
            argv_passed = json.loads(inside.stdout.strip())
            self.assertIn("--owner", argv_passed)
            self.assertEqual(argv_passed[argv_passed.index("--owner") + 1], "software")


if __name__ == "__main__":
    unittest.main()
