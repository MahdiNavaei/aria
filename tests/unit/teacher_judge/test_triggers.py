from __future__ import annotations

from aria.core.teacher_judge.triggers import (
    TriggerCategory,
    TriggerEngine,
    TriggerName,
    TriggerSeverity,
    TriggerSnapshot,
)


def test_trigger_engine_maps_severity_and_categories() -> None:
    engine = TriggerEngine()
    events = engine.evaluate(
        TriggerSnapshot(
            planner_confidence=0.3,
            replans_without_progress=3,
            consecutive_tool_failures=2,
            blocked_or_captcha=True,
            irreversible_action_pending=True,
            ocr_quality=0.2,
            privacy_risk=True,
            high_impact=True,
            unknown_tool_used=True,
            step_ids=["s1", "s2"],
            tool_errors=["timeout", "captcha"],
            metrics_refs={"ttfs": 12.0},
        ),
    )
    by_name = {event.trigger_name: event for event in events}

    assert by_name[TriggerName.LOW_CONFIDENCE].severity == TriggerSeverity.MED
    assert by_name[TriggerName.PLAN_INSTABILITY].severity == TriggerSeverity.HIGH
    assert by_name[TriggerName.REPEATED_TOOL_FAILURE].category == TriggerCategory.EXECUTION_TOOLS
    assert by_name[TriggerName.BLOCKED_OR_CAPTCHA].severity == TriggerSeverity.HIGH
    assert by_name[TriggerName.IRREVERSIBLE_ACTION].severity == TriggerSeverity.CRITICAL
    assert by_name[TriggerName.LOW_OCR_QUALITY].category == TriggerCategory.PERCEPTION
    assert by_name[TriggerName.PRIVACY_RISK].severity == TriggerSeverity.CRITICAL
    assert by_name[TriggerName.UNKNOWN_TOOL].category == TriggerCategory.SAFETY_POLICY

    evidence = by_name[TriggerName.HIGH_IMPACT].evidence_refs
    assert evidence["step_ids"] == ["s1", "s2"]
    assert evidence["tool_errors"] == ["timeout", "captcha"]
    assert evidence["metrics"] == {"ttfs": 12.0}


def test_trigger_engine_permission_denied_severity_escalates() -> None:
    engine = TriggerEngine()
    low = engine.evaluate(TriggerSnapshot(permission_denied_count=1))
    high = engine.evaluate(TriggerSnapshot(permission_denied_count=2))
    by_name_low = {event.trigger_name: event for event in low}
    by_name_high = {event.trigger_name: event for event in high}
    assert by_name_low[TriggerName.PERMISSION_DENIED].severity == TriggerSeverity.MED
    assert by_name_high[TriggerName.PERMISSION_DENIED].severity == TriggerSeverity.HIGH
