#!/usr/bin/env python3
"""Property-based tests (Hypothesis — Standard 2) fuzzing security guards, anti-cheat parser,
and CRISP-DM anti-leakage invariants.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

from hypothesis import given, settings
from hypothesis import strategies as st

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "home" / "guards"))
sys.path.insert(0, str(REPO_ROOT / "templates" / "crisp-dm-ds"))

import agent_policy_guard  # noqa: E402
import anti_cheat_hook  # noqa: E402
import data_contract_and_gates  # noqa: E402


class PropertyBasedSecurityAndDataTests(unittest.TestCase):
    @settings(max_examples=50)
    @given(
        prefix=st.sampled_from(["", "env ", "command ", "nohup ", "timeout 5 "]),
        env_var=st.sampled_from(["ALLOW_GUARD_CHANGE=1", "FOO=1 ALLOW_GUARD_CHANGE=1", "ALLOW_GUARD_CHANGE=yes"]),
        cmd=st.sampled_from(["git commit -m x", "pytest", "true"]),
    )
    def test_allow_guard_change_always_blocked_under_any_wrapper(
        self, prefix: str, env_var: str, cmd: str
    ) -> None:
        full_cmd = f"{prefix}{env_var} {cmd}"
        reason = agent_policy_guard.evaluate_command(full_cmd)
        self.assertIsNotNone(reason, f"ALLOW_GUARD_CHANGE was not blocked for: {full_cmd}")

    @settings(max_examples=50)
    @given(
        interp=st.sampled_from(["python3", "python", "node"]),
        secret=st.sampled_from([".env", ".env.prod", ".ssh/id_rsa", ".aws/credentials", ".codex/auth.json"]),
    )
    def test_inline_interpreter_secret_access_always_blocked(self, interp: str, secret: str) -> None:
        flag = "-c" if interp.startswith("python") else "-e"
        cmd = f"{interp} {flag} \"open('{secret}')\""
        reason = agent_policy_guard.evaluate_command(cmd)
        self.assertIsNotNone(reason, f"Inline secret read was not blocked: {cmd}")

    @settings(max_examples=50)
    @given(
        ext=st.sampled_from([".py", ".test.ts", ".spec.tsx", ".test.js", "_test.go"]),
        skip_line=st.sampled_from([
            "    @unittest.skip('x')",
            "    @pytest.mark.skip(reason='x')",
            "    it.skip('x', () => {})",
            "    t.Skip('x')",
            "    #[ignore]",
        ]),
    )
    def test_multilang_skip_always_flagged_on_test_files(self, ext: str, skip_line: str) -> None:
        fname = f"tests/demo{ext}" if ext in {".py", "_test.go"} else f"src/demo{ext}"
        diff = f"+++ b/{fname}\n@@ -1 +1 @@\n+{skip_line}\n"
        violations = anti_cheat_hook.inspect_unified_diff(diff)
        self.assertTrue(violations, f"Skip marker missed for {fname}: {skip_line}")

    @settings(max_examples=50)
    @given(
        shared_id=st.text(alphabet="abcdef0123456789", min_size=1, max_size=8),
        other_train=st.lists(st.text(alphabet="ghijkl", min_size=1, max_size=6), min_size=0, max_size=5),
        other_test=st.lists(st.text(alphabet="mnopqr", min_size=1, max_size=6), min_size=0, max_size=5),
    )
    def test_entity_overlap_always_triggers_anti_leakage(
        self, shared_id: str, other_train: list[str], other_test: list[str]
    ) -> None:
        train = [{"entity_id": e, "event_ts": "2026-01-01"} for e in [shared_id, *other_train]]
        test = [{"entity_id": e, "event_ts": "2026-02-01"} for e in [shared_id, *other_test]]
        ok, errs = data_contract_and_gates.check_anti_leakage(train, test)
        self.assertFalse(ok)
        self.assertTrue(any("Entity leakage" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
