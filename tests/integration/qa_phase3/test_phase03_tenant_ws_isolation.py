from __future__ import annotations

import asyncio
import importlib
import secrets

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from aria.config.settings import get_settings
from aria.events.bus import close_event_bus


def _reload_ws_server() -> object:
    from aria.api.websocket import server as websocket_server

    return importlib.reload(websocket_server)


def _enable_tenant_isolation_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    monkeypatch.setenv("WS_ENFORCE_TENANT_ISOLATION", "1")
    monkeypatch.setenv("WS_TENANT_HEADER", "x-tenant-id")
    monkeypatch.setenv("WS_PING_INTERVAL", "1")


def _tenant_keys(monkeypatch):
    keys = {tenant: secrets.token_urlsafe(32) for tenant in ("tenant-a", "tenant-b")}
    monkeypatch.setattr(get_settings().api.auth, "tokens", keys)
    return keys


def _reset_runtime_state() -> None:
    asyncio.run(close_event_bus())
    get_settings.cache_clear()


def test_ws_tenant_isolation_rejects_missing_authentication(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _enable_tenant_isolation_env(monkeypatch)
    _reset_runtime_state()
    websocket_server = _reload_ws_server()
    keys = _tenant_keys(monkeypatch)

    try:
        with TestClient(websocket_server.app) as client:
            with pytest.raises(WebSocketDisconnect) as exc:
                with client.websocket_connect("/session/tenant-a:run-1"):
                    pass
        assert exc.value.code == 4401
    finally:
        _reset_runtime_state()


def test_ws_tenant_isolation_rejects_cross_tenant_session_binding(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _enable_tenant_isolation_env(monkeypatch)
    _reset_runtime_state()
    websocket_server = _reload_ws_server()
    keys = _tenant_keys(monkeypatch)

    try:
        with TestClient(websocket_server.app) as client:
            with pytest.raises(WebSocketDisconnect) as exc:
                with client.websocket_connect(
                    "/session/tenant-a:run-1",
                    headers={"x-api-key": keys["tenant-b"], "x-tenant-id": "tenant-a"},
                ):
                    pass
        assert exc.value.code == 4403
    finally:
        _reset_runtime_state()


def test_ws_tenant_isolation_blocks_wildcard_and_foreign_topics(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _enable_tenant_isolation_env(monkeypatch)
    _reset_runtime_state()
    websocket_server = _reload_ws_server()
    keys = _tenant_keys(monkeypatch)

    try:
        with (
            TestClient(websocket_server.app) as client,
            client.websocket_connect(
                "/session/tenant-a:run-2",
                headers={"x-api-key": keys["tenant-a"]},
            ) as websocket,
        ):
            connected = websocket.receive_json()
            assert connected.get("type") == "connected"

            websocket.send_json({"type": "subscribe", "topics": ["*"]})
            wildcard_error = websocket.receive_json()
            assert wildcard_error == {"type": "error", "message": "tenant_wildcard_forbidden"}

            websocket.send_json(
                {"type": "subscribe", "topics": ["tenant:tenant-b:aria.session.events"]}
            )
            foreign_error = websocket.receive_json()
            assert foreign_error.get("type") == "error"
            assert foreign_error.get("message") == "tenant_topic_forbidden"
            assert foreign_error.get("topic") == "tenant:tenant-b:aria.session.events"

            allowed_topics = [
                "tenant:tenant-a:aria.session.events",
                "session:tenant-a:run-2",
            ]
            websocket.send_json({"type": "subscribe", "topics": allowed_topics})
            subscribed = websocket.receive_json()
            assert subscribed.get("type") == "subscribed"
            assert subscribed.get("topics") == allowed_topics
    finally:
        _reset_runtime_state()
