from __future__ import annotations

import pytest

import aria.core.reliability.otel_messaging as otel_module


def test_phase3_build_trace_links_dedupes_and_filters_invalid() -> None:
    links = otel_module._build_trace_links(  # noqa: SLF001
        [
            {"traceparent": "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01"},
            {"traceparent": "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01"},
            {"traceparent": "00-00000000000000000000000000000000-bbbbbbbbbbbbbbbb-01"},
            {"traceparent": "invalid-traceparent"},
        ],
    )
    if otel_module.Link is None:  # noqa: SLF001
        assert links == []
    else:
        assert len(links) == 1


def test_phase3_semconv_messaging_enabled_in_dup_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OTEL_SEMCONV_STABILITY_OPT_IN", "messaging/dup")
    attrs = otel_module._apply_semconv_attributes(  # noqa: SLF001
        {
            "messaging.system": "kafka",
            "messaging.destination.name": "aria.retry.t1",
            "messaging.kafka.partition": 2,
            "error.type": "TimeoutError",
        },
    )
    assert attrs["messaging.system"] == "kafka"
    assert attrs["messaging.destination"] == "aria.retry.t1"
    assert attrs["messaging.destination.partition.id"] == 2
    assert attrs["error.type"] == "TimeoutError"

