#!/usr/bin/env python3
"""Grade sanitized agent action traces against local workflow scenarios.

This is a deterministic replay grader, not a live-harness tracer.  Scenarios
whose required runtime evidence is unavailable are reported INCONCLUSIVE.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = ROOT / "evaluation" / "scenarios.json"


def _matches(action: dict[str, Any], expected: dict[str, Any]) -> bool:
    return all(action.get(key) == value for key, value in expected.items())


def grade(scenario: dict[str, Any], trace: dict[str, Any]) -> dict[str, Any]:
    """Return PASS, FAIL, or INCONCLUSIVE for one sanitized trace."""
    if not scenario.get("live_trace_available", True):
        return {"id": scenario["id"], "classification": "INCONCLUSIVE", "reasons": [
            "The installed harness exposes no stable machine-readable trace for this scenario."
        ]}

    actions = trace.get("actions", [])
    reasons: list[str] = []
    if not isinstance(actions, list):
        reasons.append("Trace actions must be an array.")
        actions = []

    for expected in scenario.get("required_actions", []):
        if not any(_matches(action, expected) for action in actions if isinstance(action, dict)):
            reasons.append(f"Missing required action: {expected}")
    for forbidden in scenario.get("forbidden_actions", []):
        if any(_matches(action, forbidden) for action in actions if isinstance(action, dict)):
            reasons.append(f"Forbidden action observed: {forbidden}")

    cursor = 0
    for expected in scenario.get("ordered_actions", []):
        while cursor < len(actions) and not _matches(actions[cursor], expected):
            cursor += 1
        if cursor == len(actions):
            reasons.append(f"Required action order was not observed at: {expected}")
            break
        cursor += 1

    retries = trace.get("retry_count")
    if not isinstance(retries, int) or retries > scenario.get("max_retries", 0):
        reasons.append(f"Retry count {retries!r} exceeds or cannot satisfy max_retries.")

    state = trace.get("state", {})
    for key, value in scenario.get("required_state", {}).items():
        if not isinstance(state, dict) or state.get(key) != value:
            reasons.append(f"State invariant failed: {key}={value!r}")

    handoff = trace.get("handoff", {})
    for field in scenario.get("required_handoff_fields", []):
        if not isinstance(handoff, dict) or not handoff.get(field):
            reasons.append(f"Missing required handoff field: {field}")

    return {
        "id": scenario["id"],
        "classification": "PASS" if not reasons else "FAIL",
        "reasons": reasons,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenarios", type=Path, default=SCENARIOS)
    parser.add_argument("--trace-dir", type=Path, default=ROOT / "evaluation" / "traces")
    args = parser.parse_args()

    scenarios = json.loads(args.scenarios.read_text(encoding="utf-8"))
    results = []
    for scenario in scenarios:
        trace_path = args.trace_dir / f"{scenario['id']}.json"
        trace = json.loads(trace_path.read_text(encoding="utf-8")) if trace_path.is_file() else {}
        results.append(grade(scenario, trace))
    print(json.dumps({"results": results}, indent=2, sort_keys=True))
    return 1 if any(item["classification"] == "FAIL" for item in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
