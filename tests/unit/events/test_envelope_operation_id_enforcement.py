from __future__ import annotations

from aria.core.events.envelope_contract import build_envelope, validate_envelope
from aria.models.events import EventType


def test_build_envelope_sets_operation_action_and_idempotency_ids() -> None:
    envelope = build_envelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-op",
        trace_id="trace-op",
        run_id="run-op",
        step_id="step-op",
        payload={"capability_id": "web.click", "action_id": "act-op"},
        producer="tests.unit",
    )
    assert envelope.operation_id
    assert envelope.action_id == "act-op"
    assert envelope.idempotency_key


def test_strict_validation_rejects_missing_operation_action_idempotency() -> None:
    invalid = {
        "schema_version": "1.0",
        "event_id": "evt-op-1",
        "event_type": EventType.HAND_EXECUTION_STARTED.value,
        "session_id": "sess-op",
        "trace_id": "trace-op",
        "run_id": "run-op",
        "payload": {"capability_id": "web.click"},
        "producer": "tests.unit",
        "trace_context": {"traceparent": "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01"},
    }
    result = validate_envelope(invalid, strict_mode=True, allow_legacy_envelope=False)
    assert result.valid is False
    assert any("operation_id" in error for error in result.errors)
    assert any("action_id" in error for error in result.errors)
    assert any("idempotency_key" in error for error in result.errors)
