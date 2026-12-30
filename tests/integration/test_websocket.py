from __future__ import annotations

import asyncio
import importlib
import secrets
import time
from typing import Any

from fastapi.testclient import TestClient

from aria.adapters.redis import state_store as state_store_module
from aria.config.settings import get_settings
from aria.events.bus import close_event_bus


def _configured_ws_fixture(monkeypatch, websocket_server) -> dict[str, str]:
    key = secrets.token_urlsafe(32)
    monkeypatch.setattr(get_settings().api.auth, "tokens", {"ws-fixture": key})
    monkeypatch.setattr(state_store_module, "_state_store", state_store_module.InMemoryStateStore())
    return {"x-api-key": key}


def test_websocket_connect(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    headers = _configured_ws_fixture(monkeypatch, websocket_server)

    try:
        with (
            TestClient(websocket_server.app) as client,
            client.websocket_connect("/ws", headers=headers) as websocket,
        ):
            connected = websocket.receive_json()
            assert connected.get("type") == "connected"
            assert connected.get("ready") is True

            websocket.send_json({"type": "subscribe", "topics": ["*"]})
            response = websocket.receive_json()
            assert response.get("type") == "subscribed"
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


class _DummyWebSocket:
    def __init__(self) -> None:
        self.messages: list[dict[str, Any]] = []

    async def send_json(self, message: dict[str, Any]) -> None:
        self.messages.append(message)


def test_websocket_command_payload_compatibility(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)
    received: list[dict[str, Any]] = []

    async def _fake_handle_command(
        session_id: str, payload: dict[str, Any], *, principal_id: str | None
    ) -> None:
        assert session_id == "s1"
        assert principal_id == "ws-fixture"
        received.append(payload)

    monkeypatch.setattr(websocket_server, "_handle_command", _fake_handle_command)
    ws = _DummyWebSocket()
    websocket_server.manager._tenant_ids[ws] = "ws-fixture"
    asyncio.run(
        state_store_module._state_store.set_session_state("owned-task", {"owner_id": "ws-fixture"})
    )
    asyncio.run(websocket_server._register_connection_task("s1", "owned-task"))

    try:
        asyncio.run(
            websocket_server._handle_client_message(
                ws,
                "s1",
                {"type": "command", "command": "start", "payload": {"goal": "apply to jobs"}},
            ),
        )
        asyncio.run(
            websocket_server._handle_client_message(
                ws,
                "s1",
                {"type": "command", "data": {"command": "start", "goal": "apply to jobs"}},
            ),
        )
        assert received[0]["command"] == "start"
        assert received[0]["payload"]["goal"] == "apply to jobs"
        assert received[1]["command"] == "start"
        assert received[1]["goal"] == "apply to jobs"
        assert ws.messages[-1] == {"type": "ack", "command": "start"}
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_websocket_human_action_compatibility(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)
    emitted: list[tuple[str, dict[str, Any]]] = []

    async def _fake_emit_human_action(
        session_id: str,
        action_type: str,
        payload: dict[str, Any],
    ) -> None:
        assert session_id == "owned-task"
        emitted.append((action_type, payload))

    monkeypatch.setattr(websocket_server, "_emit_human_action", _fake_emit_human_action)
    ws = _DummyWebSocket()
    websocket_server.manager._tenant_ids[ws] = "ws-fixture"
    asyncio.run(
        state_store_module._state_store.set_session_state("owned-task", {"owner_id": "ws-fixture"})
    )
    asyncio.run(websocket_server._register_connection_task("s1", "owned-task"))

    try:
        asyncio.run(
            websocket_server._handle_client_message(
                ws,
                "s1",
                {"type": "human_action", "action": "chat", "content": "hello"},
            ),
        )
        asyncio.run(
            websocket_server._handle_client_message(
                ws,
                "s1",
                {"type": "chat", "data": {"content": "hi"}},
            ),
        )
        assert emitted[0] == ("chat", {"content": "hello"})
        assert emitted[1] == ("chat", {"content": "hi"})
        assert ws.messages[-1] == {"type": "ack", "action": "chat"}
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_websocket_hitl_response_ack_status(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)
    ws = _DummyWebSocket()
    websocket_server.manager._tenant_ids[ws] = "ws-fixture"
    asyncio.run(
        state_store_module._state_store.set_session_state("owned-task", {"owner_id": "ws-fixture"})
    )
    asyncio.run(websocket_server._register_connection_task("s1", "owned-task"))

    asyncio.run(
        state_store_module._state_store.set_session_state(
            "hitl:owned-task", {"status": "pending", "request": {"request_id": "pending-fixture"}}
        )
    )

    async def _apply(_session_id: str, _response: dict[str, Any], *, principal_id: str) -> bool:
        assert principal_id == "ws-fixture"
        assert _session_id == "owned-task"
        assert _response["request_id"] == "pending-fixture"
        return True

    async def _ignore(_session_id: str, _response: dict[str, Any], *, principal_id: str) -> bool:
        return False

    try:
        monkeypatch.setattr(websocket_server, "submit_hitl_response", _apply)
        asyncio.run(
            websocket_server._handle_client_message(
                ws,
                "s1",
                {
                    "type": "hitl_response",
                    "response": {"action": "approve", "request_id": "pending-fixture"},
                },
            ),
        )
        assert ws.messages[-1] == {
            "type": "ack",
            "action": "hitl_response",
            "status": "accepted",
            "task_id": "owned-task",
        }

        monkeypatch.setattr(websocket_server, "submit_hitl_response", _ignore)
        asyncio.run(
            websocket_server._handle_client_message(
                ws,
                "s1",
                {
                    "type": "hitl_response",
                    "response": {"action": "approve", "request_id": "pending-fixture"},
                },
            ),
        )
        assert ws.messages[-1] == {
            "type": "ack",
            "action": "hitl_response",
            "status": "ignored",
            "task_id": "owned-task",
        }
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_websocket_command_round_trip_with_data_envelope(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    headers = _configured_ws_fixture(monkeypatch, websocket_server)
    captured: dict[str, Any] = {}

    async def _fake_handle_command(
        session_id: str, payload: dict[str, Any], *, principal_id: str | None
    ) -> None:
        assert principal_id == "ws-fixture"
        captured["session_id"] = session_id
        captured["payload"] = payload

    monkeypatch.setattr(websocket_server, "_handle_command", _fake_handle_command)

    try:
        with (
            TestClient(websocket_server.app) as client,
            client.websocket_connect("/ws", headers=headers) as websocket,
        ):
            websocket.receive_json()  # connected
            websocket.send_json(
                {
                    "type": "command",
                    "data": {
                        "command": "start",
                        "goal": "apply to backend jobs",
                        "domain": "job_apply",
                    },
                },
            )
            ack = websocket.receive_json()
            assert ack == {"type": "ack", "command": "start"}
            assert captured["session_id"]
            assert captured["payload"]["goal"] == "apply to backend jobs"
            assert captured["payload"]["domain"] == "job_apply"
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_websocket_command_validation_error_returns_error_message(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    headers = _configured_ws_fixture(monkeypatch, websocket_server)

    try:
        with (
            TestClient(websocket_server.app) as client,
            client.websocket_connect("/ws", headers=headers) as websocket,
        ):
            websocket.receive_json()  # connected
            websocket.send_json({"type": "command", "data": {"command": "start"}})
            response = websocket.receive_json()
            assert response["type"] == "error"
            assert response["message"] == "command_failed"
            assert response["command"] == "start"
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_websocket_prepare_message_truncates_oversized_payload(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)

    try:
        large_message = {
            "type": "screenshot",
            "event_type": "eye.perception.completed",
            "session_id": "sess-oversized",
            "timestamp": "2026-01-01T00:00:00Z",
            "data": {"image": "x" * 400_000, "page_info": {"url": "https://example.com"}},
        }
        prepared = websocket_server._prepare_ws_message(large_message, max_bytes=2_000)
        assert prepared["type"] == "screenshot"
        assert prepared["data"]["truncated"] is True
        assert prepared["data"]["reason"] == "ws_message_too_large"
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_websocket_auto_domain_resolution(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)

    class _FakeRouter:
        async def route_task(self, goal: str):  # noqa: ANN001
            _ = goal
            return "desktop"

    monkeypatch.setattr(
        "aria.core.router.task_router.get_task_router",
        lambda: _FakeRouter(),
    )

    try:
        resolved = asyncio.run(websocket_server._resolve_domain("open excel", "auto"))
        assert resolved == "desktop"
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_websocket_auto_domain_prefers_web_for_domain_goals(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)

    class _FakeRouter:
        async def route_task(self, goal: str):  # noqa: ANN001
            _ = goal
            return "desktop"

    monkeypatch.setattr(
        "aria.core.router.task_router.get_task_router",
        lambda: _FakeRouter(),
    )

    try:
        resolved = asyncio.run(
            websocket_server._resolve_domain(
                "go to digikala.com and extract phone details to excel",
                "auto",
            ),
        )
        assert resolved == "job_apply"
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_websocket_generic_domain_preserved(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)

    try:
        resolved = asyncio.run(websocket_server._resolve_domain("open excel", "generic"))
        assert resolved == "generic"
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_run_brain_session_always_stops_screenshot_stream(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)
    sent: list[dict[str, Any]] = []
    stop_calls: list[str | None] = []

    class _FakeBrain:
        async def run(self, **_kwargs):  # noqa: ANN003
            raise RuntimeError("planner failed")

    class _FakeStreamer:
        async def stop(self, session_id: str | None = None) -> None:
            stop_calls.append(session_id)

    async def _fake_send_to_session(_session_id: str, message: dict[str, Any]) -> None:
        sent.append(message)

    async def _fake_get_brain() -> _FakeBrain:
        return _FakeBrain()

    async def _noop_status(*_args, **_kwargs) -> None:  # noqa: ANN002, ANN003
        return None

    monkeypatch.setattr(websocket_server, "get_brain", _fake_get_brain)
    monkeypatch.setattr(websocket_server, "get_screenshot_streamer", lambda: _FakeStreamer())
    monkeypatch.setattr(websocket_server.manager, "send_to_session", _fake_send_to_session)
    monkeypatch.setattr(websocket_server, "_update_status_flag", _noop_status)

    try:
        asyncio.run(websocket_server._run_brain_session("goal", "desktop", "sess-1"))
        assert any(msg.get("type") == "status" for msg in sent)
        assert any(msg.get("type") == "error" for msg in sent)
        assert stop_calls == ["sess-1"]
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_run_brain_session_forces_failed_on_non_terminal_brain_result(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)
    sent: list[dict[str, Any]] = []

    class _FakeBrain:
        async def run(self, **_kwargs):  # noqa: ANN003
            return {"task_status": "running"}

    class _FakeStreamer:
        async def stop(self, _session_id: str | None = None) -> None:
            return None

    async def _fake_send_to_session(_session_id: str, message: dict[str, Any]) -> None:
        sent.append(message)

    async def _fake_get_brain() -> _FakeBrain:
        return _FakeBrain()

    async def _fake_bootstrap(*_args, **_kwargs):  # noqa: ANN002, ANN003, ANN202
        from aria.core.mcp.task_bootstrap import MCPTaskBootstrapResult

        return MCPTaskBootstrapResult(
            required=False,
            connected=False,
            selected_server=None,
            attempted_servers=(),
            diagnostics={},
        )

    async def _noop_status(*_args, **_kwargs) -> None:  # noqa: ANN002, ANN003
        return None

    monkeypatch.setattr(websocket_server, "get_brain", _fake_get_brain)
    monkeypatch.setattr(websocket_server, "ensure_mcp_ready_for_task", _fake_bootstrap)
    monkeypatch.setattr(websocket_server, "get_screenshot_streamer", lambda: _FakeStreamer())
    monkeypatch.setattr(websocket_server.manager, "send_to_session", _fake_send_to_session)
    monkeypatch.setattr(websocket_server, "_update_status_flag", _noop_status)

    try:
        asyncio.run(
            websocket_server._run_brain_session(
                "goal", "desktop", "sess-non-terminal", dependencies_ready=False
            )
        )
        status_messages = [msg for msg in sent if msg.get("type") == "status"]
        assert status_messages
        terminal = status_messages[-1]["data"]
        assert terminal["status"] == "failed"
        assert terminal["error_code"] == "executor_no_terminal_state"
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_run_brain_session_propagates_user_id_to_brain_run(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)
    captured: dict[str, Any] = {}

    class _FakeBrain:
        async def run(self, **kwargs):  # noqa: ANN003
            captured.update(kwargs)
            return {"task_status": "completed"}

    class _FakeStreamer:
        async def stop(self, _session_id: str | None = None) -> None:
            return None

    async def _fake_send_to_session(_session_id: str, _message: dict[str, Any]) -> None:
        return None

    async def _fake_get_brain() -> _FakeBrain:
        return _FakeBrain()

    async def _fake_bootstrap(*_args, **_kwargs):  # noqa: ANN002, ANN003, ANN202
        from aria.core.mcp.task_bootstrap import MCPTaskBootstrapResult

        return MCPTaskBootstrapResult(
            required=False,
            connected=False,
            selected_server=None,
            attempted_servers=(),
            diagnostics={},
        )

    async def _noop_status(*_args, **_kwargs) -> None:  # noqa: ANN002, ANN003
        return None

    monkeypatch.setattr(websocket_server, "get_brain", _fake_get_brain)
    monkeypatch.setattr(websocket_server, "ensure_mcp_ready_for_task", _fake_bootstrap)
    monkeypatch.setattr(websocket_server, "get_screenshot_streamer", lambda: _FakeStreamer())
    monkeypatch.setattr(websocket_server.manager, "send_to_session", _fake_send_to_session)
    monkeypatch.setattr(websocket_server, "_update_status_flag", _noop_status)

    try:
        asyncio.run(
            websocket_server._run_brain_session(
                "goal",
                "desktop",
                "sess-user-id",
                user_id="ws-user-42",
                dependencies_ready=False,
            ),
        )
        assert captured["user_id"] == "ws-user-42"
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_run_brain_session_persists_bounded_terminal_result_fields(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)
    status_updates: list[tuple[str, dict[str, Any] | None]] = []

    class _FakeBrain:
        async def run(self, **_kwargs):  # noqa: ANN003
            return {
                "task_status": "completed",
                "last_response": "Title: Example Domain",
                "demo_result": {"title": "Example Domain", "status": "completed"},
                "last_result": {"evidence_bundle_ref": {"evidence_bundle_id": "evb-demo"}},
            }

    class _FakeStreamer:
        async def stop(self, _session_id: str | None = None) -> None:
            return None

    async def _fake_send_to_session(_session_id: str, _message: dict[str, Any]) -> None:
        return None

    async def _fake_get_brain() -> _FakeBrain:
        return _FakeBrain()

    async def _fake_bootstrap(*_args, **_kwargs):  # noqa: ANN002, ANN003, ANN202
        from aria.core.mcp.task_bootstrap import MCPTaskBootstrapResult

        return MCPTaskBootstrapResult(
            required=False,
            connected=False,
            selected_server=None,
            attempted_servers=(),
            diagnostics={},
        )

    async def _capture_status(
        _session_id: str,
        status: str,
        *,
        state_updates: dict[str, Any] | None = None,
    ) -> None:
        status_updates.append((status, state_updates))

    monkeypatch.setattr(websocket_server, "get_brain", _fake_get_brain)
    monkeypatch.setattr(websocket_server, "ensure_mcp_ready_for_task", _fake_bootstrap)
    monkeypatch.setattr(websocket_server, "get_screenshot_streamer", lambda: _FakeStreamer())
    monkeypatch.setattr(websocket_server.manager, "send_to_session", _fake_send_to_session)
    monkeypatch.setattr(websocket_server, "_update_status_flag", _capture_status)

    try:
        asyncio.run(
            websocket_server._run_brain_session(
                "goal",
                "generic",
                "sess-result-fields",
                dependencies_ready=False,
            ),
        )
        terminal_updates = [
            fields for status, fields in status_updates if status == "completed" and fields
        ]
        assert terminal_updates
        assert terminal_updates[-1]["last_response"] == "Title: Example Domain"
        assert terminal_updates[-1]["result"]["title"] == "Example Domain"
        assert terminal_updates[-1]["evidence_bundle_ref"]["evidence_bundle_id"] == "evb-demo"
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_handle_command_start_forwards_user_id_to_run_session(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)
    captured: dict[str, Any] = {}

    class _FakeStreamer:
        async def start(self, _session_id: str) -> None:
            return None

    async def _fake_resolve_domain(_goal: str, _requested_domain: Any) -> str:  # noqa: ANN401
        return "desktop"

    async def _fake_ensure_dependencies(
        _domain: str, *, user_preferences: dict[str, Any] | None = None
    ) -> None:
        captured["deps_user_preferences"] = user_preferences
        return None

    async def _fake_run_brain_session(**kwargs):  # noqa: ANN003
        captured["run_kwargs"] = kwargs
        return None

    async def _fake_set_control_flag(_session_id: str, action: str) -> None:
        captured["control_session_id"] = _session_id
        captured["control_action"] = action

    def _fake_spawn_background_task(coro: Any, *, name: str):  # noqa: ANN401
        captured["task_name"] = name
        return asyncio.create_task(coro)

    async def _noop_status(*_args, **_kwargs) -> None:  # noqa: ANN002, ANN003
        return None

    monkeypatch.setattr(websocket_server, "_resolve_domain", _fake_resolve_domain)
    monkeypatch.setattr(websocket_server, "_ensure_domain_dependencies", _fake_ensure_dependencies)
    monkeypatch.setattr(websocket_server, "_run_brain_session", _fake_run_brain_session)
    monkeypatch.setattr(websocket_server, "_spawn_background_task", _fake_spawn_background_task)
    monkeypatch.setattr(websocket_server, "_set_control_flag", _fake_set_control_flag)
    monkeypatch.setattr(websocket_server, "_update_status_flag", _noop_status)
    monkeypatch.setattr(websocket_server, "get_screenshot_streamer", lambda: _FakeStreamer())

    try:
        asyncio.run(
            websocket_server._handle_command(
                "sess-user-command",
                {
                    "command": "start",
                    "goal": "open website",
                    "user_id": "forged-fixture",
                },
                principal_id="ws-user-cmd",
            ),
        )
        assert captured["run_kwargs"]["user_id"] == "ws-user-cmd"
        task_id = captured["run_kwargs"]["session_id"]
        assert task_id != "sess-user-command"
        assert captured["run_kwargs"]["connection_session_id"] == "sess-user-command"
        assert captured["task_name"] == f"brain_run:{task_id}"
        assert captured["control_session_id"] == task_id
        assert captured["control_action"] == "start"
        assert (
            asyncio.run(state_store_module._state_store.get_session_state(task_id))["owner_id"]
            == "ws-user-cmd"
        )
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_handle_command_start_generates_fresh_task_id_per_submission(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)
    task_ids: list[str] = []

    class _FakeStreamer:
        async def start(self, _session_id: str) -> None:
            return None

    async def _fake_resolve_domain(_goal: str, _requested_domain: Any) -> str:  # noqa: ANN401
        return "generic"

    async def _fake_ensure_dependencies(
        _domain: str, *, user_preferences: dict[str, Any] | None = None
    ) -> None:
        return None

    async def _fake_run_brain_session(**kwargs):  # noqa: ANN003
        task_ids.append(kwargs["session_id"])
        return None

    def _fake_spawn_background_task(coro: Any, *, name: str):  # noqa: ANN401
        return asyncio.create_task(coro)

    async def _noop(*_args, **_kwargs) -> None:  # noqa: ANN002, ANN003
        return None

    monkeypatch.setattr(websocket_server, "_resolve_domain", _fake_resolve_domain)
    monkeypatch.setattr(websocket_server, "_ensure_domain_dependencies", _fake_ensure_dependencies)
    monkeypatch.setattr(websocket_server, "_run_brain_session", _fake_run_brain_session)
    monkeypatch.setattr(websocket_server, "_spawn_background_task", _fake_spawn_background_task)
    monkeypatch.setattr(websocket_server, "_set_control_flag", _noop)
    monkeypatch.setattr(websocket_server, "_update_status_flag", _noop)
    monkeypatch.setattr(websocket_server, "get_screenshot_streamer", lambda: _FakeStreamer())

    try:
        for goal in ("open python downloads", "open python downloads again"):
            asyncio.run(
                websocket_server._handle_command(
                    "shared-ws-session",
                    {"command": "start", "goal": goal, "domain": "generic"},
                    principal_id="ws-fixture",
                ),
            )
        assert len(task_ids) == 2
        assert task_ids[0] != task_ids[1]
        assert all(task_id != "shared-ws-session" for task_id in task_ids)
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_websocket_lifecycle_transitions_are_deterministic(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)

    try:
        snapshot = websocket_server._reduce_lifecycle_snapshot(None, incoming_status="submitted")
        assert snapshot["phase"] == "submitted"
        assert snapshot["ui_status"] == "running"

        snapshot = websocket_server._reduce_lifecycle_snapshot(
            snapshot,
            incoming_status="running",
            start_ack=True,
        )
        assert snapshot["phase"] == "running"
        assert snapshot["started"] is True

        snapshot = websocket_server._reduce_lifecycle_snapshot(
            snapshot, incoming_status="completed"
        )
        assert snapshot["phase"] == "completed"
        assert snapshot["ui_status"] == "completed"
        assert snapshot["terminal"] is True
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_websocket_lifecycle_out_of_order_terminal_fails(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)

    try:
        snapshot = websocket_server._reduce_lifecycle_snapshot(None, incoming_status="completed")
        assert snapshot["phase"] == "failed"
        assert snapshot["ui_status"] == "failed"
        assert snapshot["error_code"] == "terminal_without_start_ack"

        snapshot = websocket_server._reduce_lifecycle_snapshot(
            {
                "phase": "running",
                "ui_status": "running",
                "started": True,
                "terminal": False,
                "error_code": None,
            },
            incoming_status="idle",
        )
        assert snapshot["phase"] == "failed"
        assert snapshot["ui_status"] == "failed"
        assert snapshot["error_code"] == "ended_idle_without_failure"

        assert websocket_server._map_task_status_for_ui("cancelled") == "cancelled"
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_websocket_start_ack_followed_by_progress_and_terminal(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    monkeypatch.setenv("WS_PING_INTERVAL", "1")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    headers = _configured_ws_fixture(monkeypatch, websocket_server)

    class _FakeBrain:
        async def run(self, **_kwargs):  # noqa: ANN003
            await asyncio.sleep(0.05)
            return {"task_status": "completed"}

    class _FakeStreamer:
        async def start(self, _session_id: str) -> None:
            return None

        async def stop(self, _session_id: str | None = None) -> None:
            return None

    async def _fake_get_brain() -> _FakeBrain:
        return _FakeBrain()

    async def _fake_bootstrap(*_args, **_kwargs):  # noqa: ANN002, ANN003, ANN202
        from aria.core.mcp.task_bootstrap import MCPTaskBootstrapResult

        return MCPTaskBootstrapResult(
            required=False,
            connected=False,
            selected_server=None,
            attempted_servers=(),
            diagnostics={},
        )

    monkeypatch.setattr(websocket_server, "get_brain", _fake_get_brain)
    monkeypatch.setattr(websocket_server, "ensure_mcp_ready_for_task", _fake_bootstrap)
    monkeypatch.setattr(websocket_server, "get_screenshot_streamer", lambda: _FakeStreamer())

    try:
        with (
            TestClient(websocket_server.app) as client,
            client.websocket_connect("/session/ws-ack", headers=headers) as websocket,
        ):
            websocket.receive_json()  # connected
            websocket.send_json(
                {
                    "type": "command",
                    "data": {"command": "start", "goal": "open https://example.com and summarize"},
                },
            )

            saw_start_ack = False
            saw_progress = False
            saw_terminal = False

            deadline = time.monotonic() + 5.0
            while time.monotonic() < deadline and not saw_terminal:
                message = websocket.receive_json()
                if message.get("type") == "status":
                    data = message.get("data", {})
                    if data.get("start_ack") is True:
                        saw_start_ack = True
                    if data.get("status") in {"completed", "failed"}:
                        saw_terminal = True
                elif message.get("type") in {"step", "event", "screenshot"}:
                    saw_progress = True
                elif message.get("type") == "ping":
                    websocket.send_json({"type": "pong"})

            assert saw_start_ack is True
            assert saw_progress is True
            assert saw_terminal is True
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_websocket_heartbeat_keeps_connection_alive_when_pong_received(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    monkeypatch.setenv("WS_PING_INTERVAL", "1")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    headers = _configured_ws_fixture(monkeypatch, websocket_server)

    try:
        with (
            TestClient(websocket_server.app) as client,
            client.websocket_connect("/session/ws-heartbeat", headers=headers) as websocket,
        ):
            websocket.receive_json()  # connected

            ping_count = 0
            deadline = time.monotonic() + 3.2
            while time.monotonic() < deadline:
                message = websocket.receive_json()
                if message.get("type") == "ping":
                    ping_count += 1
                    websocket.send_json({"type": "pong"})

            assert ping_count >= 2
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_websocket_reconnect_receives_status_snapshot(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    monkeypatch.setenv("WS_PING_INTERVAL", "1")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    headers = _configured_ws_fixture(monkeypatch, websocket_server)

    class _FakeBrain:
        async def run(self, **_kwargs):  # noqa: ANN003
            await asyncio.sleep(0.8)
            return {"task_status": "completed"}

    class _FakeStreamer:
        async def start(self, _session_id: str) -> None:
            return None

        async def stop(self, _session_id: str | None = None) -> None:
            return None

    async def _fake_get_brain() -> _FakeBrain:
        return _FakeBrain()

    async def _fake_bootstrap(*_args, **_kwargs):  # noqa: ANN002, ANN003, ANN202
        from aria.core.mcp.task_bootstrap import MCPTaskBootstrapResult

        return MCPTaskBootstrapResult(
            required=False,
            connected=False,
            selected_server=None,
            attempted_servers=(),
            diagnostics={},
        )

    monkeypatch.setattr(websocket_server, "get_brain", _fake_get_brain)
    monkeypatch.setattr(websocket_server, "ensure_mcp_ready_for_task", _fake_bootstrap)
    monkeypatch.setattr(websocket_server, "get_screenshot_streamer", lambda: _FakeStreamer())

    session_path = "/session/ws-reconnect"
    try:
        with TestClient(websocket_server.app) as client:
            with client.websocket_connect(session_path, headers=headers) as first_ws:
                first_ws.receive_json()  # connected
                first_ws.send_json(
                    {
                        "type": "command",
                        "data": {"command": "start", "goal": "open https://example.com"},
                    },
                )
                saw_ack = False
                deadline = time.monotonic() + 2.0
                while time.monotonic() < deadline and not saw_ack:
                    message = first_ws.receive_json()
                    if (
                        message.get("type") == "status"
                        and message.get("data", {}).get("start_ack") is True
                    ):
                        saw_ack = True
                    elif message.get("type") == "ping":
                        first_ws.send_json({"type": "pong"})
                assert saw_ack is True

            with client.websocket_connect(session_path, headers=headers) as second_ws:
                second_ws.receive_json()  # connected
                saw_recovered_or_terminal = False
                deadline = time.monotonic() + 5.0
                while time.monotonic() < deadline and not saw_recovered_or_terminal:
                    message = second_ws.receive_json()
                    if message.get("type") == "status":
                        data = message.get("data", {})
                        if data.get("recovered") is True or data.get("status") in {
                            "completed",
                            "failed",
                        }:
                            saw_recovered_or_terminal = True
                    elif message.get("type") == "ping":
                        second_ws.send_json({"type": "pong"})

                assert saw_recovered_or_terminal is True
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_websocket_event_messages_include_event_identity(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    monkeypatch.setenv("WS_PING_INTERVAL", "1")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server
    from aria.models.events import EventType
    from aria.models.events.envelope import EventEnvelope

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)

    try:
        envelope = EventEnvelope(
            event_type=EventType.BRAIN_STEP_COMPLETED,
            session_id="ws-event-id",
            trace_id="ws-event-id",
            payload={"step_id": "s-1"},
        )
        mapped = asyncio.run(websocket_server._map_event_to_ws_message(envelope))
        assert mapped["type"] == "step"
        assert mapped["event_type"] == EventType.BRAIN_STEP_COMPLETED.value
        assert isinstance(mapped.get("event_id"), str) and mapped["event_id"]
        assert isinstance(mapped.get("event_key"), str) and mapped["event_key"]
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_websocket_maps_hitl_expired_event(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    monkeypatch.setenv("WS_PING_INTERVAL", "1")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server
    from aria.models.events import EventType
    from aria.models.events.envelope import EventEnvelope

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)

    try:
        envelope = EventEnvelope(
            event_type=EventType.HITL_EXPIRED,
            session_id="ws-hitl-expired",
            trace_id="ws-hitl-expired",
            payload={"reason": "timeout", "error": "Human response timeout"},
        )
        mapped = asyncio.run(websocket_server._map_event_to_ws_message(envelope))
        assert mapped["type"] == "hitl.expired"
        assert mapped["event_type"] == EventType.HITL_EXPIRED.value
        assert mapped["data"]["reason"] == "timeout"
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_websocket_maps_assistant_message_event(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    monkeypatch.setenv("WS_PING_INTERVAL", "1")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())

    from aria.api.websocket import server as websocket_server
    from aria.models.events import EventType
    from aria.models.events.envelope import EventEnvelope

    websocket_server = importlib.reload(websocket_server)
    _configured_ws_fixture(monkeypatch, websocket_server)

    try:
        envelope = EventEnvelope(
            event_type=EventType.ASSISTANT_MESSAGE,
            session_id="ws-assistant-message",
            trace_id="ws-assistant-message",
            payload={
                "message": "READY_PHASE1",
                "run_id": "ws-assistant-message",
                "domain": "generic",
            },
        )
        mapped = asyncio.run(websocket_server._map_event_to_ws_message(envelope))
        assert mapped["type"] == "assistant.message"
        assert mapped["event_type"] == EventType.ASSISTANT_MESSAGE.value
        assert mapped["data"]["message"] == "READY_PHASE1"
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()


def test_ws_start_refuses_unavailable_authoritative_owner_store(monkeypatch):
    from aria.api.websocket import server as websocket_server

    async def unavailable():
        raise ConnectionError("synthetic disconnected store")

    def unexpected_start(*args, **kwargs):
        raise AssertionError("an unowned websocket task must not start")

    monkeypatch.setattr(websocket_server, "get_state_store", unavailable)
    monkeypatch.setattr(websocket_server, "_spawn_background_task", unexpected_start)
    import pytest

    with pytest.raises(RuntimeError, match="task_ownership_store_unavailable"):
        asyncio.run(
            websocket_server._handle_command(
                "connection-fixture",
                {"command": "start", "goal": "fixture", "domain": "generic"},
                principal_id="ws-fixture",
            )
        )


def test_ws_reconnect_terminal_snapshot_and_cross_principal_reuse(monkeypatch):
    import pytest
    from starlette.websockets import WebSocketDisconnect

    monkeypatch.setenv("ARIA_EVENT_BUS_BACKEND", "inmemory")
    monkeypatch.setenv("WS_ENFORCE_TENANT_ISOLATION", "0")
    get_settings.cache_clear()
    asyncio.run(close_event_bus())
    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)
    owner_key = secrets.token_urlsafe(32)
    other_key = secrets.token_urlsafe(32)
    monkeypatch.setattr(
        get_settings().api.auth, "tokens", {"owner-fixture": owner_key, "other-fixture": other_key}
    )
    store = state_store_module.InMemoryStateStore()
    monkeypatch.setattr(state_store_module, "_state_store", store)
    connection_id = "reconnect-fixture"
    task_id = "completed-owned-fixture"

    async def seed():
        await store.set_session_state(task_id, {"owner_id": "owner-fixture", "status": "completed"})
        await websocket_server._register_connection_task(connection_id, task_id)
        await websocket_server._transition_session_lifecycle(task_id, incoming_status="submitted")
        await websocket_server._transition_session_lifecycle(
            task_id, incoming_status="running", start_ack=True
        )
        await websocket_server._transition_session_lifecycle(task_id, incoming_status="completed")

    asyncio.run(seed())
    path = f"/session/{connection_id}"
    try:
        with TestClient(websocket_server.app) as client:
            # Connection owner is verified against the persisted task even when
            # no earlier socket remains attached.
            with pytest.raises(WebSocketDisconnect) as denied:
                with client.websocket_connect(path, headers={"x-api-key": other_key}):
                    pass
            assert denied.value.code == 4403
            with client.websocket_connect(
                path, subprotocols=["aria-v1", f"aria-auth.{owner_key}"]
            ) as socket:
                assert socket.accepted_subprotocol == "aria-v1"
                assert socket.receive_json()["type"] == "connected"
                recovered = socket.receive_json()
                assert recovered["type"] == "status"
                assert recovered["session_id"] == task_id
                assert recovered["data"]["task_id"] == task_id
                assert recovered["data"]["recovered"] is True
                assert recovered["data"]["status"] == "completed"
    finally:
        asyncio.run(close_event_bus())
        get_settings.cache_clear()
