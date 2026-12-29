from __future__ import annotations

from aria.core.events.envelope_contract import (
    TraceContextModel,
    extract_trace_context,
    inject_trace_context,
)


def test_trace_context_header_roundtrip() -> None:
    headers = inject_trace_context(
        TraceContextModel(
            traceparent="00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01",
            tracestate="congo=t61rcWkgMzE",
            baggage={"k1": "v1", "k2": "v2"},
        ),
    )
    extracted = extract_trace_context(headers)
    assert extracted.traceparent == "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01"
    assert extracted.tracestate == "congo=t61rcWkgMzE"
    assert extracted.baggage == {"k1": "v1", "k2": "v2"}


def test_extract_trace_context_ignores_invalid_header_bytes() -> None:
    headers = [("traceparent", b"00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01"), ("baggage", b"role=tool"), ("bad", b"\xff")]
    extracted = extract_trace_context(headers)
    assert extracted.traceparent is not None
    assert extracted.baggage == {}
