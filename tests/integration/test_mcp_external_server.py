from __future__ import annotations

import sys
from pathlib import Path

import pytest

from aria.core.mcp.client import ARIAMCPClient


@pytest.mark.asyncio
async def test_mcp_client_connects_to_external_server() -> None:
    client = ARIAMCPClient()
    server_script = Path(__file__).resolve().parents[1] / "fixtures" / "mcp_echo_server.py"
    assert server_script.exists()

    try:
        connected = await client.connect("external", [sys.executable, str(server_script)])
        assert connected is True
        assert "external.echo" in client.get_available_tools()
        assert "external.sum_numbers" in client.get_available_tools()

        echoed = await client.call_tool("external.echo", {"text": "hello"})
        summed = await client.call_tool("external.sum_numbers", {"a": 2, "b": 5})

        assert echoed == {"echo": "hello"}
        assert summed == {"total": 7}
    finally:
        await client.disconnect_all()
