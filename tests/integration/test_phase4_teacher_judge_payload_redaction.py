from __future__ import annotations

from aria.core.teacher_judge.adapters import build_teacher_request
from aria.core.teacher_judge.learning import RunIdentity
from aria.core.teacher_judge.message_models import Severity


def test_phase4_teacher_judge_payload_redaction() -> None:
    identity = RunIdentity(
        user_id_hash="u1",
        trace_id="trace-1",
        run_id="run-1",
        step_id="step-1",
        agent_id="agent",
    )

    message = build_teacher_request(
        identity=identity,
        trigger="runtime_failure",
        severity=Severity.HIGH,
        task_summary="Need to proceed",
        current_plan="Use token=abc123 and email test@example.com",
        available_tools=["web.navigate"],
        permissions={"token": "secret-token"},
        mcp_list=["cursor"],
        trust_scores={"web": "high"},
        recent_steps=[{"summary": "Captured profile data and waiting for review.", "status": "done"}],
        constraints={"max_steps": 10, "max_time_seconds": 100, "budget": {"api_key": "x"}},
    )

    dumped = message.model_dump(mode="json")
    text = str(dumped)
    assert "test@example.com" not in text
    assert "secret-token" not in text
    assert "[REDACTED" in text

