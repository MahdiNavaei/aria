from __future__ import annotations

from typing import Any

import pytest

from aria.plugins.cursor import CursorPlugin


class _FakeMCPClient:
    def __init__(self) -> None:
        self.connected: list[tuple[str, list[str]]] = []
        self.calls: list[tuple[str, dict[str, Any], dict[str, Any]]] = []

    async def connect(self, server_name: str, command: list[str]) -> bool:
        self.connected.append((server_name, command))
        return True

    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        **kwargs: Any,
    ) -> dict[str, Any]:
        self.calls.append((tool_name, arguments, kwargs))
        return {"tool": tool_name, "arguments": arguments, "kwargs": kwargs}


@pytest.mark.asyncio
async def test_initialize_connects_to_cursor_server() -> None:
    client = _FakeMCPClient()
    plugin = CursorPlugin(mcp_client=client, server_command=["node", "cursor-server.js"])

    ok = await plugin.initialize()

    assert ok is True
    assert client.connected == [("cursor", ["node", "cursor-server.js"])]


@pytest.mark.asyncio
async def test_execute_requires_initialization() -> None:
    plugin = CursorPlugin(mcp_client=_FakeMCPClient())
    with pytest.raises(RuntimeError, match="not initialized"):
        await plugin.execute("cursor.editor.open_file", {"path": "a.py"}, {})


@pytest.mark.asyncio
async def test_execute_rejects_unknown_capability() -> None:
    client = _FakeMCPClient()
    plugin = CursorPlugin(mcp_client=client)
    await plugin.initialize()

    with pytest.raises(ValueError, match="Unknown capability"):
        await plugin.execute("cursor.unknown", {}, {})


@pytest.mark.asyncio
async def test_execute_calls_mcp_tool_and_passes_etac_context() -> None:
    client = _FakeMCPClient()
    plugin = CursorPlugin(mcp_client=client)
    await plugin.initialize()

    result = await plugin.execute(
        "cursor.editor.edit_code",
        {"path": "main.py", "instructions": "refactor"},
        {"task_description": "Refactor main.py for readability"},
    )

    assert result["tool"] == "cursor.editor.edit_code"
    assert client.calls[0][2]["validate_with_etac"] is True
    assert client.calls[0][2]["intent"] is not None


@pytest.mark.asyncio
async def test_execute_without_task_description_skips_etac_validation() -> None:
    client = _FakeMCPClient()
    plugin = CursorPlugin(mcp_client=client)
    await plugin.initialize()

    result = await plugin.execute(
        "cursor.chat.send_message",
        {"text": "hello"},
        {},
    )

    assert result["tool"] == "cursor.chat.send_message"
    assert client.calls[0][2] == {}
