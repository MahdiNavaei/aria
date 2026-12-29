from __future__ import annotations

from aria.eval_harness.models import (
    EvalRunReport,
    EvalScenarioResult,
    JudgeDecision,
    JudgeVerdict,
    PairwiseComparison,
)
from aria.eval_harness.trace_manifest import build_trace_manifest


def test_phase7_trace_manifest_contains_scenario_mapping() -> None:
    report = EvalRunReport(suite="golden", subset="fast")
    report.results = [
        EvalScenarioResult(
            scenario_id="s1",
            passed=True,
            success=True,
            reason_codes=["completed"],
            judge_verdict=JudgeVerdict(decision=JudgeDecision.ACCEPT, rationale_short=["ok"], confidence=0.9),
            pairwise=PairwiseComparison(passed=True),
            metrics={"latency_ms": 10.0},
            trace_id="trace-1",
            run_id=report.run_id,
        ),
    ]
    manifest = build_trace_manifest(report)
    assert manifest["scenario_count"] == 1
    assert manifest["scenarios"][0]["trace_id"] == "trace-1"
