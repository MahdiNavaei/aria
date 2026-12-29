from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest

from aria.core.mcp.client import ARIAMCPClient, MCPToolError
from aria.routing import IntentBuilder


class _FakeSession:
    def __init__(self, tools: list[dict[str, Any]]) -> None:
        self._tools = tools
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def list_tools(self) -> list[dict[str, Any]]:
        return self._tools

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        self.calls.append((name, arguments))
        return {"name": name, "arguments": arguments}


class _SlowSession(_FakeSession):
    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        await asyncio.sleep(0.05)
        return await super().call_tool(name, arguments)


class _ErrorSession(_FakeSession):
    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if "navigate" in name:
            msg = "navigation failed"
            raise RuntimeError(msg)
        if "screenshot" in name:
            msg = "screenshot failed"
            raise RuntimeError(msg)
        return await super().call_tool(name, arguments)


class _FakeRuntime:
    def __init__(self, session: _FakeSession) -> None:
        self.session = session
        self.closed = False

    async def aclose(self) -> None:
        self.closed = True


class _FailingCloseRuntime(_FakeRuntime):
    async def aclose(self) -> None:
        message = "Attempted to exit cancel scope in a different task than it was entered in"
        raise RuntimeError(message)


@pytest.mark.asyncio
async def test_connect_discovers_tools_and_call_tool() -> None:
    tools = [
        {
            "name": "editor.open_file",
            "inputSchema": {"type": "object"},
            "description": "Open file",
        },
        {
            "name": "terminal.run_command",
            "inputSchema": {"type": "object"},
            "description": "Run command",
        },
    ]
    session = _FakeSession(tools=tools)
    runtime = _FakeRuntime(session=session)
    client = ARIAMCPClient()

    async def _fake_create_runtime(resolved) -> _FakeRuntime:  # noqa: ANN001
        _ = resolved
        return runtime

    client._create_runtime = _fake_create_runtime  # type: ignore[method-assign]

    connected = await client.connect("cursor", ["node", "cursor-mcp-server.js"])
    assert connected is True
    assert "cursor.editor.open_file" in client.get_available_tools()
    assert "cursor.terminal.run_command" in client.get_available_tools()

    result = await client.call_tool("cursor.editor.open_file", {"path": "a.py"})
    assert result["name"] == "editor.open_file"
    assert session.calls == [("editor.open_file", {"path": "a.py"})]


@pytest.mark.asyncio
async def test_connect_is_idempotent_for_same_endpoint_and_reconnects_when_endpoint_changes() -> None:
    tools = [
        {"name": "editor.open_file", "inputSchema": {"type": "object"}, "description": "Open file"},
    ]
    first_runtime = _FakeRuntime(session=_FakeSession(tools=tools))
    second_runtime = _FakeRuntime(session=_FakeSession(tools=tools))
    client = ARIAMCPClient()
    create_calls = 0

    async def _fake_create_runtime(resolved) -> _FakeRuntime:  # noqa: ANN001
        nonlocal create_calls
        _ = resolved
        create_calls += 1
        return first_runtime if create_calls == 1 else second_runtime

    client._create_runtime = _fake_create_runtime  # type: ignore[method-assign]

    assert await client.connect("cursor", endpoint="stdio://node tools/cursor-mcp-server.js")
    assert create_calls == 1

    # Same endpoint should not force disconnect/reconnect.
    assert await client.connect("cursor", endpoint="stdio://node tools/cursor-mcp-server.js")
    assert create_calls == 1
    assert first_runtime.closed is False

    # Endpoint change should reconnect and close prior runtime.
    assert await client.connect("cursor", endpoint="stdio://node tools/cursor-mcp-server.js --reconnect")
    assert create_calls == 2
    assert first_runtime.closed is True


@pytest.mark.asyncio
async def test_disconnect_swallows_cross_task_runtime_close_error() -> None:
    client = ARIAMCPClient()
    runtime = _FailingCloseRuntime(session=_FakeSession(tools=[]))
    client._runtimes["cursor"] = runtime  # noqa: SLF001
    client.sessions["cursor"] = runtime.session
    client.tools["cursor.echo"] = {"server": "cursor", "name": "echo"}

    await client.disconnect("cursor")

    assert "cursor" not in client.sessions
    assert "cursor" not in client._runtimes  # noqa: SLF001
    assert "cursor.echo" not in client.tools


@pytest.mark.asyncio
async def test_call_tool_by_unqualified_name_when_unique() -> None:
    tools = [
        {"name": "chat.send_message", "inputSchema": {"type": "object"}, "description": "Chat"},
    ]
    session = _FakeSession(tools=tools)
    runtime = _FakeRuntime(session=session)
    client = ARIAMCPClient()

    async def _fake_create_runtime(resolved) -> _FakeRuntime:  # noqa: ANN001
        _ = resolved
        return runtime

    client._create_runtime = _fake_create_runtime  # type: ignore[method-assign]

    assert await client.connect("cursor", ["node", "tools/cursor-mcp-server.js"])
    result = await client.call_tool("chat.send_message", {"text": "hello"})
    assert result["name"] == "chat.send_message"
    assert session.calls == [("chat.send_message", {"text": "hello"})]


@pytest.mark.asyncio
async def test_call_tool_with_etac_rejection_raises_permission_error() -> None:
    tools = [
        {"name": "editor.open_file", "inputSchema": {"type": "object"}, "description": "Open file"},
    ]
    session = _FakeSession(tools=tools)
    runtime = _FakeRuntime(session=session)
    client = ARIAMCPClient()

    async def _fake_create_runtime(resolved) -> _FakeRuntime:  # noqa: ANN001
        _ = resolved
        return runtime

    client._create_runtime = _fake_create_runtime  # type: ignore[method-assign]
    assert await client.connect("cursor", ["node", "tools/cursor-mcp-server.js"])

    async def _reject_route(intent):
        _ = intent
        return SimpleNamespace(success=False)

    client._etac_router = SimpleNamespace(route=_reject_route)  # type: ignore[assignment]
    intent = IntentBuilder.generate("Edit file", "cursor", "Edit file")

    with pytest.raises(PermissionError):
        await client.call_tool(
            "cursor.editor.open_file",
            {"path": "main.py"},
            intent=intent,
            validate_with_etac=True,
        )


@pytest.mark.asyncio
async def test_connect_failure_returns_false_and_disconnect_all_cleans_up() -> None:
    client = ARIAMCPClient()

    async def _fail_create_runtime(resolved):  # noqa: ANN001
        _ = resolved
        message = "mcp is unavailable"
        raise RuntimeError(message)

    client._create_runtime = _fail_create_runtime  # type: ignore[method-assign]

    connected = await client.connect("cursor", ["node", "server.js"])
    assert connected is False
    assert client.get_available_tools() == []

    # also validates no exception when disconnecting empty state
    await client.disconnect_all()


def test_normalize_tool_result_parses_json_text_content() -> None:
    class _TextContent:
        def __init__(self, text: str) -> None:
            self._text = text

        def model_dump(self) -> dict[str, Any]:
            return {"type": "text", "text": self._text}

    raw = SimpleNamespace(content=[_TextContent('{"ok": true, "value": 3}')])
    normalized = ARIAMCPClient._normalize_tool_result(raw)
    assert normalized == {"ok": True, "value": 3}


def test_normalize_tool_result_serializes_non_json_content() -> None:
    class _TextContent:
        def __init__(self, text: str) -> None:
            self._text = text

        def model_dump(self) -> dict[str, Any]:
            return {"type": "text", "text": self._text}

    raw = SimpleNamespace(content=[_TextContent("plain text")])
    normalized = ARIAMCPClient._normalize_tool_result(raw)
    assert normalized == [{"type": "text", "text": "plain text"}]


def test_classify_connect_error_maps_expected_codes() -> None:
    assert ARIAMCPClient._classify_connect_error(FileNotFoundError("node")) == "MCP_COMMAND_NOT_FOUND"
    assert ARIAMCPClient._classify_connect_error(RuntimeError("No such file: cursor-mcp-server.js")) == "MCP_SCRIPT_MISSING"
    assert ARIAMCPClient._classify_connect_error(RuntimeError("connection timeout")) == "MCP_TIMEOUT"
    assert ARIAMCPClient._classify_connect_error(RuntimeError("authentication failed")) == "MCP_AUTH_FAILED"
    assert ARIAMCPClient._classify_connect_error(RuntimeError("handshake protocol mismatch")) == "MCP_HANDSHAKE_FAILED"
    assert ARIAMCPClient._classify_connect_error(RuntimeError("socket refused")) == "MCP_PORT_CLOSED"


def test_health_snapshot_reports_disconnected_with_retry_hint() -> None:
    client = ARIAMCPClient()
    snapshot = client.get_health_snapshot()
    assert snapshot["status"] in {"disconnected", "degraded"}
    assert snapshot["last_error_code"] == "MCP_PORT_CLOSED"
    assert "retry" in snapshot["retry_hint"].lower()


def test_health_snapshot_reports_connected_when_session_exists() -> None:
    client = ARIAMCPClient()
    client.sessions["cursor"] = object()
    client._clear_health_error()
    snapshot = client.get_health_snapshot()
    assert snapshot["status"] == "connected"
    assert snapshot["last_error_code"] is None


def test_health_snapshot_includes_resolved_and_configured_endpoint_fields() -> None:
    client = ARIAMCPClient()
    snapshot = client.get_health_snapshot()
    assert "resolved_endpoint" in snapshot
    assert "configured_endpoint" in snapshot
    assert "last_mcp_tool_failure" in snapshot


def test_connect_timeout_resolution_prefers_ms() -> None:
    settings = SimpleNamespace(connect_timeout_ms=2500, connect_timeout_seconds=1.0)
    assert ARIAMCPClient._resolve_connect_timeout_seconds(settings) == 2.5


@pytest.mark.asyncio
async def test_tool_timeout_is_typed_and_persisted() -> None:
    tools = [
        {"name": "playwright_navigate", "inputSchema": {"type": "object"}, "description": "Navigate"},
    ]
    session = _SlowSession(tools=tools)
    runtime = _FakeRuntime(session=session)
    client = ARIAMCPClient()
    client._nav_timeout_ms = 5

    async def _fake_create_runtime(resolved) -> _FakeRuntime:  # noqa: ANN001
        _ = resolved
        return runtime

    client._create_runtime = _fake_create_runtime  # type: ignore[method-assign]
    assert await client.connect("cursor", ["node", "tools/cursor-mcp-server.js"])

    with pytest.raises(MCPToolError) as exc_info:
        await client.call_tool("cursor.playwright_navigate", {"url": "about:blank"})

    assert exc_info.value.code == "MCP_TOOL_TIMEOUT"
    snapshot = client.get_health_snapshot()
    last_failure = snapshot["last_mcp_tool_failure"]
    assert isinstance(last_failure, dict)
    assert last_failure["error_code"] == "MCP_TOOL_TIMEOUT"
    assert last_failure["tool_name"] == "cursor.playwright_navigate"


@pytest.mark.asyncio
async def test_tool_error_mapping_is_deterministic() -> None:
    tools = [
        {"name": "playwright_navigate", "inputSchema": {"type": "object"}, "description": "Navigate"},
        {"name": "playwright_screenshot", "inputSchema": {"type": "object"}, "description": "Screenshot"},
    ]
    session = _ErrorSession(tools=tools)
    runtime = _FakeRuntime(session=session)
    client = ARIAMCPClient()

    async def _fake_create_runtime(resolved) -> _FakeRuntime:  # noqa: ANN001
        _ = resolved
        return runtime

    client._create_runtime = _fake_create_runtime  # type: ignore[method-assign]
    assert await client.connect("cursor", ["node", "tools/cursor-mcp-server.js"])

    with pytest.raises(MCPToolError) as nav_exc:
        await client.call_tool("cursor.playwright_navigate", {"url": "about:blank"})
    assert nav_exc.value.code == "MCP_TOOL_NAVIGATION_FAILED"

    with pytest.raises(MCPToolError) as shot_exc:
        await client.call_tool("cursor.playwright_screenshot", {"name": "snap"})
    assert shot_exc.value.code == "MCP_TOOL_SCREENSHOT_FAILED"
