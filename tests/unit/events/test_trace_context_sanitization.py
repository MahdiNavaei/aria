from __future__ import annotations

from aria.core.events.trace_context import validate_and_sanitize


def test_invalid_all_zero_trace_id_drops_tracestate_and_baggage() -> None:
    result = validate_and_sanitize(
        {
            "traceparent": "00-00000000000000000000000000000000-bbbbbbbbbbbbbbbb-01",
            "tracestate": "vendor=value",
            "baggage": {"tenant_id": "t1"},
        },
    )
    assert result.invalid_traceparent is True
    assert result.context.traceparent is None
    assert result.context.tracestate is None
    assert result.context.baggage == {}


def test_invalid_all_zero_parent_id_drops_attached_context() -> None:
    result = validate_and_sanitize(
        {
            "traceparent": "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-0000000000000000-01",
            "tracestate": "vendor=value",
            "baggage": {"tenant_id": "t1"},
        },
    )
    assert result.invalid_traceparent is True
    assert result.context.traceparent is None
    assert result.context.tracestate is None
    assert result.context.baggage == {}


def test_invalid_hex_case_or_length_is_sanitized() -> None:
    result_uppercase = validate_and_sanitize(
        {
            "traceparent": "00-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA-BBBBBBBBBBBBBBBB-01",
            "tracestate": "vendor=value",
        },
    )
    assert result_uppercase.invalid_traceparent is True
    assert result_uppercase.context.traceparent is None
    assert result_uppercase.context.tracestate is None

    result_bad_length = validate_and_sanitize(
        {
            "traceparent": "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbb-01",
            "tracestate": "vendor=value",
        },
    )
    assert result_bad_length.invalid_traceparent is True
    assert result_bad_length.context.traceparent is None
    assert result_bad_length.context.tracestate is None
