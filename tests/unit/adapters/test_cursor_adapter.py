from __future__ import annotations

from typing import Any

import pytest

from aria.adapters.cursor import CursorAdapter
from aria.core.hand.capability import Capability, ExecutionContext


class _FakeMCPClient:
    def __init__(self, tools: list[str]) -> None:
        self._tools = tools
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.fail_tools: set[str] = set()

    def get_available_tools(self) -> list[str]:
        return list(self._tools)

    async def call_tool(self, tool_name: str, arguments: dict[str, Any], **_kwargs: Any) -> dict[str, Any]:
        if tool_name in self.fail_tools:
            from aria.core.mcp.client import MCPToolError  # noqa: PLC0415

            raise MCPToolError(
                code="MCP_TOOL_PROTOCOL_ERROR",
                message=f"forced failure: {tool_name}",
                tool_name=tool_name,
                phase="invoke",
            )
        self.calls.append((tool_name, arguments))
        return {"ok": True, "tool_name": tool_name, "arguments": arguments}


def _ctx() -> ExecutionContext:
    return ExecutionContext(session_id="test", domain="cursor")


@pytest.mark.asyncio
async def test_cursor_adapter_executes_with_connected_cursor_server() -> None:
    client = _FakeMCPClient(["cursor.editor.open_file"])
    adapter = CursorAdapter(mcp_client=client)

    result = await adapter.execute(
        Capability.CURSOR_OPEN_FILE,
        {"path": "src/main.py"},
        _ctx(),
    )

    assert result.success is True
    assert result.data is not None
    assert result.data["tool_name"] == "cursor.editor.open_file"
    assert result.data["mcp_server_used"] == "cursor"
    assert client.calls == [("cursor.editor.open_file", {"path": "src/main.py"})]


@pytest.mark.asyncio
async def test_cursor_adapter_fails_when_mcp_not_connected() -> None:
    client = _FakeMCPClient([])
    adapter = CursorAdapter(mcp_client=client)

    result = await adapter.execute(
        Capability.CURSOR_EDIT,
        {"path": "src/main.py", "instructions": "refactor this function"},
        _ctx(),
    )

    assert result.success is False
    assert "not connected" in (result.error or "").lower()


@pytest.mark.asyncio
async def test_cursor_adapter_uses_suffix_fallback_for_other_server_name() -> None:
    client = _FakeMCPClient(["mycursor.editor.edit_code"])
    adapter = CursorAdapter(mcp_client=client)

    result = await adapter.execute(
        Capability.CURSOR_EDIT,
        {"path": "src/main.py", "instructions": "rename variable x to y"},
        _ctx(),
    )

    assert result.success is True
    assert result.data is not None
    assert result.data["tool_name"] == "mycursor.editor.edit_code"


@pytest.mark.asyncio
async def test_cursor_adapter_failover_to_fallback_server_from_metadata() -> None:
    client = _FakeMCPClient(["cursor.editor.edit_code", "filesystem.editor.edit_code"])
    client.fail_tools.add("cursor.editor.edit_code")
    adapter = CursorAdapter(mcp_client=client)

    context = ExecutionContext(
        session_id="test",
        domain="cursor",
        metadata={
            "mcp_server": "cursor",
            "mcp_fallback_servers": ["filesystem"],
        },
    )
    result = await adapter.execute(
        Capability.CURSOR_EDIT,
        {"path": "src/main.py", "instructions": "rename variable x to y"},
        context,
    )

    assert result.success is True
    assert result.data is not None
    assert result.data["mcp_server_used"] == "filesystem"
    assert result.data["mcp_fallback_attempts"] == 1
