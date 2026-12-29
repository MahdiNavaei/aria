from __future__ import annotations

from aria.teacher.structured_contract import parse_teacher_critique
from aria.teacher.trigger_engine import (
    RunTraceSnapshot,
    TeacherRequestType,
    TeacherTriggerEngine,
)


def test_teacher_contract_invalid_schema_falls_back_to_uncertain() -> None:
    critique = parse_teacher_critique({"verdict": "bad-value"})
    assert critique.verdict == "uncertain"
    assert critique.valid_schema is False


def test_teacher_contract_accepts_strict_schema() -> None:
    critique = parse_teacher_critique(
        {
            "verdict": "incorrect",
            "error_type": "tool-use",
            "evidence": ["step:3", "log:retry_timeout"],
            "counterfactual": "Use web.wait before web.click.",
            "rule": "On timeout cluster, switch to wait then retry.",
            "confidence": 0.88,
            "severity": "high",
        },
    )
    assert critique.valid_schema is True
    assert critique.verdict == "incorrect"
    assert critique.error_type == "tool-use"


def test_trigger_engine_high_impact_has_deterministic_priority() -> None:
    engine = TeacherTriggerEngine()
    decision = engine.evaluate(
        RunTraceSnapshot(
            planner_confidence=0.2,
            consecutive_tool_failures=3,
            high_impact_action_pending=True,
            steps_used=9,
            steps_budget=10,
        ),
    )
    assert decision.fired is True
    assert decision.request_type == TeacherRequestType.HIGH_IMPACT_REVIEW
    assert "high_impact_action_pending" in decision.reasons


def test_trigger_engine_repeated_failures_routes_to_tool_recovery() -> None:
    engine = TeacherTriggerEngine()
    decision = engine.evaluate(
        RunTraceSnapshot(
            planner_confidence=0.9,
            consecutive_tool_failures=2,
            timeout_count=2,
            steps_used=2,
            steps_budget=10,
        ),
    )
    assert decision.fired is True
    assert decision.request_type == TeacherRequestType.TOOL_RECOVERY

