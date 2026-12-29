from __future__ import annotations

from aria.core.events.envelope_contract import build_envelope, validate_envelope
from aria.models.events import EventType


def test_build_envelope_sets_phase0_fields() -> None:
    envelope = build_envelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-1",
        trace_id="trace-1",
        payload={"action": "click"},
        producer="tests",
    )

    assert envelope.created_at is not None
    assert envelope.run_id == "sess-1"
    assert envelope.correlation_id == "trace-1"
    assert envelope.causation_id == envelope.event_id
    assert envelope.producer == "tests"
    assert envelope.retry_count == 0
    assert envelope.trace_context.traceparent is not None


def test_validate_envelope_rejects_missing_traceparent_strict() -> None:
    envelope = build_envelope(
        event_type=EventType.AGENT_COMMAND,
        session_id="sess-2",
        trace_id="trace-2",
        payload={"command": "start"},
    )
    envelope.trace_context.traceparent = None

    result = validate_envelope(envelope, strict_mode=True, allow_legacy_envelope=False)
    assert result.valid is False
    assert any("trace_context.traceparent" in err for err in result.errors)


def test_validate_envelope_allows_legacy_missing_phase0_fields() -> None:
    legacy = {
        "schema_version": "1.0",
        "event_id": "evt-1",
        "event_type": "agent.command",
        "session_id": "sess-3",
        "trace_id": "trace-3",
        "payload": {"command": "go"},
    }
    result = validate_envelope(legacy, strict_mode=False, allow_legacy_envelope=True)
    assert result.valid is True
    assert result.warnings


def test_validate_envelope_strict_rejects_invalid_traceparent_and_drops_tracestate() -> None:
    envelope = build_envelope(
        event_type=EventType.AGENT_COMMAND,
        session_id="sess-4",
        trace_id="trace-4",
        payload={"command": "go"},
    )
    envelope.trace_context.traceparent = "00-00000000000000000000000000000000-bbbbbbbbbbbbbbbb-01"
    envelope.trace_context.tracestate = "vendor=value"

    result = validate_envelope(envelope, strict_mode=True, allow_legacy_envelope=False)
    assert result.valid is False
    assert envelope.trace_context.tracestate is None


def test_validate_envelope_lenient_accepts_sanitized_invalid_traceparent() -> None:
    envelope = build_envelope(
        event_type=EventType.AGENT_COMMAND,
        session_id="sess-5",
        trace_id="trace-5",
        payload={"command": "go"},
    )
    envelope.trace_context.traceparent = "00-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA-BBBBBBBBBBBBBBBB-01"
    envelope.trace_context.tracestate = "vendor=value"

    result = validate_envelope(envelope, strict_mode=False, allow_legacy_envelope=True)
    assert result.valid is True
    assert envelope.trace_context.traceparent is None
    assert envelope.trace_context.tracestate is None
