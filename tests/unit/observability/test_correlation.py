"""Tests for the correlation ID middleware."""

from __future__ import annotations

from aria.api.middleware.correlation import (
    get_correlation_ids,
    get_request_id,
    get_session_id,
    get_trace_id,
    request_id_var,
    session_id_var,
    trace_id_var,
)


def test_context_vars_default_empty() -> None:
    """Context variables default to empty string."""
    assert get_trace_id() == ""
    assert get_session_id() == ""
    assert get_request_id() == ""


def test_context_vars_set_and_get() -> None:
    """Setting context vars makes them readable."""
    t1 = trace_id_var.set("trace-123")
    s1 = session_id_var.set("sess-456")
    r1 = request_id_var.set("req-789")
    try:
        assert get_trace_id() == "trace-123"
        assert get_session_id() == "sess-456"
        assert get_request_id() == "req-789"

        ids = get_correlation_ids()
        assert ids["trace_id"] == "trace-123"
        assert ids["session_id"] == "sess-456"
        assert ids["request_id"] == "req-789"
    finally:
        trace_id_var.reset(t1)
        session_id_var.reset(s1)
        request_id_var.reset(r1)
