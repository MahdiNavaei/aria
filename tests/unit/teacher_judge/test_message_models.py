from __future__ import annotations

import pytest
from pydantic import ValidationError

from aria.core.teacher_judge.message_models import (
    JudgeRequestMessage,
    JudgeVerdictMessage,
    TeacherCritiqueMessage,
    TeacherRequestMessage,
    json_schema_for,
    validate_message,
)


def _base_fields() -> dict[str, str]:
    return {
        "trace_id": "trace-1",
        "run_id": "run-1",
        "step_id": "step-1",
        "agent_id": "planner-1",
        "user_id_hash": "user_abc",
    }


def _teacher_request_payload() -> dict[str, object]:
    payload: dict[str, object] = {
        **_base_fields(),
        "trigger": "LOW_CONFIDENCE",
        "severity": "MED",
        "task_summary": "Summarize next action safely.",
        "current_plan": "Check constraints, then perform safe fallback.",
        "tool_context": {
            "available_tools": ["web.navigate", "web.click"],
            "permissions": {"allowed_domains": ["indeed.com"]},
            "mcp_list": ["browser"],
            "trust_scores": {"browser:web.navigate": "high"},
        },
        "recent_steps_digest": [
            {"step_id": f"s{i}", "summary": f"step {i}", "status": "ok"}
            for i in range(1, 6)
        ],
        "constraints": {
            "max_steps": 12,
            "max_time_seconds": 90,
            "allowed_domains": ["indeed.com"],
            "confirmation_mode": "safe",
            "budget": {"max_teacher_calls": 2},
        },
        "expected_output_format": "TeacherCritiqueMessage:v1",
    }
    return payload


def test_teacher_request_schema_validates() -> None:
    message = validate_message("teacher_request", _teacher_request_payload())
    assert isinstance(message, TeacherRequestMessage)


def test_teacher_critique_schema_validates() -> None:
    payload = {
        **_base_fields(),
        "verdict": "incorrect",
        "error_type": "tool-use",
        "evidence_refs": ["step:s2"],
        "counterfactual_plan": "Use retry with wait before click.",
        "policy_rule_candidate": {"rule": "retry_then_wait"},
        "memory_note_candidate": {"note": "timeouts need wait"},
        "risk_assessment": {"risk": "med"},
        "confidence": 0.86,
        "cost_estimate": {"usd": 0.03},
        "missed_alternatives": ["use cached result"],
        "why_not_explanations": {"cached result": "stale"},
        "what_would_change": {"fresh page": "success likely"},
    }
    message = validate_message("teacher_critique", payload)
    assert isinstance(message, TeacherCritiqueMessage)


def test_judge_request_schema_validates() -> None:
    payload = {
        **_base_fields(),
        "critique_ref": "critique:1",
        "decision_context_digest": "Apply patch for repeated permission denied.",
        "requested_decision": "approve_patch",
    }
    message = validate_message("judge_request", payload)
    assert isinstance(message, JudgeRequestMessage)


def test_judge_verdict_schema_validates() -> None:
    payload = {
        **_base_fields(),
        "accept": True,
        "score": 93,
        "risk": "low",
        "reason_codes": ["passes_policy"],
        "required_changes": [],
        "confidence": 0.91,
    }
    message = validate_message("judge_verdict", payload)
    assert isinstance(message, JudgeVerdictMessage)


def test_teacher_request_rejects_pii() -> None:
    payload = _teacher_request_payload()
    payload["task_summary"] = "email me at test@example.com"
    with pytest.raises(ValidationError):
        TeacherRequestMessage.model_validate(payload)


def test_judge_request_rejects_invalid_decision() -> None:
    payload = {
        **_base_fields(),
        "critique_ref": "critique:2",
        "decision_context_digest": "digest",
        "requested_decision": "approve_everything",
    }
    with pytest.raises(ValidationError):
        JudgeRequestMessage.model_validate(payload)


def test_json_schemas_exposed_for_all_types() -> None:
    for message_type in ("teacher_request", "teacher_critique", "judge_request", "judge_verdict"):
        schema = json_schema_for(message_type)
        assert isinstance(schema, dict)
        assert "properties" in schema
        assert "required" in schema
