from __future__ import annotations

import pytest

from aria.core.hand.telemetry import HandSecurityCode, HandTelemetry
from aria.core.schemas.execution import CapabilityCall, ExecutionContext
from aria.models.events import EventType


@pytest.mark.asyncio
async def test_hand_telemetry_emits_correlation_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    async def _capture(event_type, payload):  # noqa: ANN001
        captured["event_type"] = event_type
        captured["payload"] = payload
        return "evt-1"

    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _capture)
    call = CapabilityCall(
        capability="web.click",
        parameters={"text": "Apply"},
        context=ExecutionContext(trace_id="trace-x", step_id="step-x", session_id="sess-x", attempt=2),
    )
    call.ensure_idempotency_key()

    await HandTelemetry.emit_security(
        call=call,
        code=HandSecurityCode.HAND_DOMAIN_VIOLATION,
        message="blocked",
        reason_code="runtime_domain_blocked",
        rationale="Runtime URL moved out-of-domain",
        evidence_ref="evidence:abc123",
        extra_context={"url": "https://evil.example"},
    )

    assert captured["event_type"] == EventType.AGENT_ERROR
    assert captured["payload"]["code"] == HandSecurityCode.HAND_DOMAIN_VIOLATION
    context = captured["payload"]["context"]
    assert context["trace_id"] == "trace-x"
    assert context["session_id"] == "sess-x"
    assert context["step_id"] == "step-x"
    assert context["call_id"] == call.call_id
    assert context["attempt"] == 2
    assert context["idempotency_key"] == call.idempotency_key
    assert context["reason_code"] == "runtime_domain_blocked"
    assert context["rationale"] == "Runtime URL moved out-of-domain"
    assert context["evidence_ref"] == "evidence:abc123"
