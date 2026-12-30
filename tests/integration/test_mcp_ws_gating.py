from __future__ import annotations

import asyncio
import importlib
import secrets
from typing import Any

from fastapi.testclient import TestClient

from aria.config.settings import get_settings
from aria.events.bus import close_event_bus


def test_websocket_start_autoconnects_required_mcp(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    from aria.adapters.redis import state_store

    key = secrets.token_urlsafe(32)
    monkeypatch.setattr(get_settings().api.auth, "tokens", {"ws-fixture": key})
    monkeypatch.setattr(state_store, "_state_store", state_store.InMemoryStateStore())

    class _FakeMcpClient:
        def __init__(self) -> None:
            self.connected = False
            self.connect_attempts: list[str] = []

        def get_health_snapshot(self) -> dict[str, Any]:
            if self.connected:
                return {"status": "connected"}
            return {
                "status": "disconnected",
                "last_error_code": "MCP_PORT_CLOSED",
                "retry_hint": "Start MCP server and retry.",
            }

        async def connect(
            self,
            server_name: str,
            command: list[str] | None = None,
            endpoint: str | None = None,
        ) -> bool:
            _ = command, endpoint
            self.connect_attempts.append(server_name)
            self.connected = True
            return True

        @property
        def sessions(self) -> dict[str, Any]:
            if not self.connected:
                return {}
            return {"cursor": object()}

    fake_client = _FakeMcpClient()

    class _FakeStreamer:
        async def start(self, _session_id: str) -> None:
            return

        async def stop(self, _session_id: str) -> None:
            return

    async def _fake_run(*_args, **_kwargs) -> None:  # noqa: ANN202
        return

    monkeypatch.setattr("aria.core.mcp.task_bootstrap.get_mcp_client", lambda: fake_client)
    monkeypatch.setattr(websocket_server, "_run_brain_session", _fake_run)
    monkeypatch.setattr(websocket_server, "get_screenshot_streamer", lambda: _FakeStreamer())

    try:
        with (
            TestClient(websocket_server.app) as client,
            client.websocket_connect(
                "/session/ws-mcp-gating", headers={"x-api-key": key}
            ) as websocket,
        ):
            websocket.receive_json()  # connected
            websocket.send_json(
                {
                    "type": "command",
                    "data": {
                        "command": "start",
                        "goal": "open excel and write report",
                        "domain": "desktop",
                    },
                },
            )
            response = websocket.receive_json()
            assert response == {"type": "ack", "command": "start"}
            assert fake_client.connect_attempts == ["cursor"]
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()
