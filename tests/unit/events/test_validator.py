from __future__ import annotations

from datetime import UTC, datetime

from aria.core.events.validator import EventValidator


def _base_event() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "event_id": "evt-1",
        "event_type": "brain.step.started",
        "produced_at": datetime.now(UTC).isoformat(),
        "created_at": datetime.now(UTC).isoformat(),
        "session_id": "sess-1",
        "trace_id": "trace-1",
        "run_id": "run-1",
        "correlation_id": "trace-1",
        "causation_id": "evt-0",
        "event_key": "u:r:s:hash",
        "agent_role": "planner",
        "producer": "tests",
        "retry_count": 0,
        "trace_context": {
            "traceparent": "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01",
            "tracestate": None,
            "baggage": {},
        },
        "payload": {"ok": True},
    }


def test_event_validator_accepts_valid_event() -> None:
    validator = EventValidator()
    result = validator.validate_event(_base_event())
    assert result.valid is True
    assert result.errors == []


def test_event_validator_rejects_pii() -> None:
    validator = EventValidator()
    event = _base_event()
    event["payload"] = {"email": "user@example.com"}

    result = validator.validate_event(event)
    assert result.valid is False
    assert any("PII detected" in item for item in result.errors)


def test_event_validator_checks_required_fields() -> None:
    validator = EventValidator()
    event = _base_event()
    event.pop("trace_id")

    result = validator.validate_event(event)
    assert result.valid is False
    assert any("Missing required field: trace_id" in item for item in result.errors)
