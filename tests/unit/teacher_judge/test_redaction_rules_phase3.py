from __future__ import annotations

import pytest

from aria.core.teacher_judge.adapters import AdapterResponseError, build_teacher_request
from aria.core.teacher_judge.learning import RunIdentity
from aria.core.teacher_judge.message_models import Severity
from aria.core.teacher_judge.redaction import OutboundRedactor


def _identity() -> RunIdentity:
    return RunIdentity(
        user_id_hash="user-hash",
        trace_id="trace-1",
        run_id="run-1",
        step_id="step-1",
        agent_id="agent-1",
    )


def test_phase3_redaction_rules_strip_sensitive_fields() -> None:
    redactor = OutboundRedactor()
    payload = {
        "raw_html": "<html>secret token=sk-123456789abcDEF</html>",
        "email": "alice@example.com",
        "note": "api_key=my-secret-key",
    }
    redacted = redactor.redact_payload(payload)
    serialized = str(redacted)
    assert "raw_html" not in redacted
    assert "[REDACTED_EMAIL]" in serialized
    assert "[REDACTED_SECRET]" in serialized


def test_phase3_teacher_request_fails_closed_when_redaction_validation_fails() -> None:
    class _BadRedactor(OutboundRedactor):
        def redact_payload(self, payload: dict):  # type: ignore[override]
            _ = payload
            return {"raw_html": "<unsafe>"}

    with pytest.raises(AdapterResponseError, match="redaction_failed"):
        build_teacher_request(
            identity=_identity(),
            trigger="HIGH_IMPACT",
            severity=Severity.HIGH,
            task_summary="safe summary",
            current_plan="safe plan",
            available_tools=["web.click"],
            permissions={},
            mcp_list=[],
            trust_scores={},
            recent_steps=[{"step_id": "s1", "summary": "ok", "status": "ok"}] * 5,
            constraints={
                "max_steps": 10,
                "max_time_seconds": 120,
                "allowed_domains": ["example.com"],
                "confirmation_mode": "safe",
                "budget": {},
            },
            redactor=_BadRedactor(),
        )

