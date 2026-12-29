from __future__ import annotations

import pytest

import aria.core.reliability.otel_messaging as otel_module


def test_semconv_default_keeps_messaging_attributes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OTEL_SEMCONV_STABILITY_OPT_IN", raising=False)
    attrs = {
        "messaging.system": "kafka",
        "messaging.destination.name": "topic-a",
        "aria.run_id": "run-1",
    }
    filtered = otel_module._apply_semconv_attributes(attrs)  # noqa: SLF001
    assert filtered["messaging.system"] == "kafka"
    assert filtered["aria.run_id"] == "run-1"


def test_semconv_opt_out_drops_messaging_attributes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OTEL_SEMCONV_STABILITY_OPT_IN", "")
    attrs = {
        "messaging.system": "kafka",
        "messaging.destination.name": "topic-a",
        "aria.run_id": "run-1",
    }
    filtered = otel_module._apply_semconv_attributes(attrs)  # noqa: SLF001
    assert "messaging.system" not in filtered
    assert filtered["aria.run_id"] == "run-1"


def test_semconv_dup_mode_adds_alias_attributes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OTEL_SEMCONV_STABILITY_OPT_IN", "messaging/dup")
    attrs = {
        "messaging.system": "kafka",
        "messaging.destination.name": "topic-a",
        "messaging.kafka.partition": 3,
    }
    filtered = otel_module._apply_semconv_attributes(attrs)  # noqa: SLF001
    assert filtered["messaging.destination.name"] == "topic-a"
    assert filtered["messaging.destination"] == "topic-a"
    assert filtered["messaging.destination.partition.id"] == 3


def test_build_trace_links_accepts_valid_traceparent() -> None:
    links = otel_module._build_trace_links(  # noqa: SLF001
        [
            {
                "traceparent": "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01",
                "tracestate": "vendor=value",
            },
        ],
    )
    assert isinstance(links, list)
    if otel_module.Link is not None:  # noqa: SLF001
        assert len(links) == 1
