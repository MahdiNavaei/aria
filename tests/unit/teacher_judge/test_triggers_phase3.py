from __future__ import annotations

from aria.core.teacher_judge.triggers import TriggerEngine, TriggerSnapshot


def test_phase3_trigger_reason_codes_are_low_cardinality_and_stable() -> None:
    engine = TriggerEngine()
    events = engine.evaluate(
        TriggerSnapshot(
            planner_confidence=0.30,
            replans_without_progress=3,
            high_impact=True,
            run_id="run-42",
            step_ids=["step-1"],
            action_ids=["action-1"],
            tool_errors=["timeout: upstream failed with long stacktrace ..."],
            metrics_refs={"latency_ms": 1200},
        ),
    )
    assert events
    for event in events:
        assert event.reason_codes
        for reason in event.reason_codes:
            assert reason == reason.lower()
            assert " " not in reason
        evidence = event.evidence_refs
        assert evidence["run_id"] == "run-42"
        assert evidence["step_ids"] == ["step-1"]
        assert evidence["action_ids"] == ["action-1"]

