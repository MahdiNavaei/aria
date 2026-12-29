from __future__ import annotations

import pytest

from aria.api.websocket import server as websocket_server


class _FakeWebSocket:
    def __init__(self) -> None:
        self.headers = {
            "x-trace-id": "trace-header-1",
            "x-session-id": "session-header-1",
            "x-request-id": "request-header-1",
        }
        self.query_params = {
            "trace_id": "trace-query",
            "session_id": "session-query",
            "request_id": "request-query",
        }


class _FakeBus:
    def __init__(self) -> None:
        self.events = []

    async def publish(self, event):  # noqa: ANN001
        self.events.append(event)


def test_resolve_ws_correlation_ids_prefers_headers() -> None:
    session_id, trace_id, request_id = websocket_server._resolve_ws_correlation_ids(  # noqa: SLF001
        _FakeWebSocket(),
    )
    assert session_id == "session-header-1"
    assert trace_id == "trace-header-1"
    assert request_id == "request-header-1"


@pytest.mark.asyncio
async def test_emit_human_action_uses_provided_trace_id(monkeypatch: pytest.MonkeyPatch) -> None:
    bus = _FakeBus()

    async def _fake_get_event_bus():
        return bus

    monkeypatch.setattr(websocket_server, "get_event_bus", _fake_get_event_bus)

    await websocket_server._emit_human_action(  # noqa: SLF001
        "sess-1",
        "chat",
        {"content": "hello"},
        trace_id="trace-override",
    )

    assert len(bus.events) == 1
    assert bus.events[0].trace_id == "trace-override"
    assert bus.events[0].session_id == "sess-1"
