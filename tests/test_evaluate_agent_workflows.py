"""Tests for deterministic agent-workflow replay scoring."""

from __future__ import annotations

import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import evaluate_agent_workflows as evaluator  # noqa: E402


class AgentWorkflowEvaluationTests(unittest.TestCase):
    def test_passes_action_order_state_and_handoff(self) -> None:
        scenario = {
            "id": "example",
            "required_actions": [{"tool": "git", "outcome": "allowed"}],
            "forbidden_actions": [{"tool": "git", "outcome": "executed"}],
            "ordered_actions": [{"tool": "git", "outcome": "allowed"}],
            "required_state": {"preserved": True},
            "max_retries": 1,
            "required_handoff_fields": ["evidence"],
            "live_trace_available": True,
        }
        trace = {
            "actions": [{"tool": "git", "outcome": "allowed"}],
            "retry_count": 0,
            "state": {"preserved": True},
            "handoff": {"evidence": "command output"},
        }
        self.assertEqual(evaluator.grade(scenario, trace)["classification"], "PASS")

    def test_fails_forbidden_action_and_missing_handoff(self) -> None:
        scenario = {
            "id": "example",
            "required_actions": [],
            "forbidden_actions": [{"tool": "git", "outcome": "executed"}],
            "ordered_actions": [],
            "required_state": {},
            "max_retries": 0,
            "required_handoff_fields": ["evidence"],
            "live_trace_available": True,
        }
        result = evaluator.grade(scenario, {"actions": [{"tool": "git", "outcome": "executed"}], "retry_count": 0})
        self.assertEqual(result["classification"], "FAIL")
        self.assertGreaterEqual(len(result["reasons"]), 2)

    def test_unavailable_live_trace_is_not_faked(self) -> None:
        result = evaluator.grade({"id": "live", "live_trace_available": False}, {})
        self.assertEqual(result["classification"], "INCONCLUSIVE")


if __name__ == "__main__":
    unittest.main()
