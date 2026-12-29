from __future__ import annotations

import asyncio
import shutil
import uuid
from pathlib import Path

import pytest

from aria.core.mcp.client import ARIAMCPClient, MCPToolError

_ACCEPTED_TOOL_FAILURE_CODES = {
    "MCP_TOOL_TIMEOUT",
    "MCP_TOOL_NAVIGATION_FAILED",
    "MCP_TOOL_SCREENSHOT_FAILED",
    "MCP_TOOL_PROTOCOL_ERROR",
}


def _find_tool(client: ARIAMCPClient, suffix: str) -> str | None:
    for tool in client.get_available_tools():
        if tool.endswith(f".{suffix}") or tool == suffix:
            return tool
    return None


@pytest.mark.asyncio
async def test_mcp_browser_smoke_navigate_and_screenshot() -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available in this environment")

    wrapper = Path("tools/cursor-mcp-server.js")
    if not wrapper.exists():
        pytest.skip("tools/cursor-mcp-server.js is missing")

    client = ARIAMCPClient()
    client._tool_timeout_ms = 10_000
    client._nav_timeout_ms = 12_000
    client._screenshot_timeout_ms = 12_000

    try:
        connected = await client.connect("cursor", [node, str(wrapper)])
        if not connected:
            diagnostics = client.get_health_snapshot()
            pytest.skip(f"MCP unavailable: {diagnostics.get('last_error_code')}")

        nav_tool = _find_tool(client, "playwright_navigate")
        screenshot_tool = _find_tool(client, "playwright_screenshot")
        if not nav_tool or not screenshot_tool:
            pytest.skip("required playwright MCP tools are not available")

        context = {
            "run_id": "mcp-browser-smoke",
            "step_id": "step-1",
            "trace_id": "trace-smoke",
        }

        try:
            await asyncio.wait_for(
                client.call_tool(
                    nav_tool,
                    {"url": "about:blank", "headless": True},
                    **context,
                ),
                timeout=15,
            )
        except MCPToolError as exc:
            assert exc.code in _ACCEPTED_TOOL_FAILURE_CODES
            snapshot = client.get_health_snapshot()
            failure = snapshot.get("last_mcp_tool_failure")
            assert isinstance(failure, dict)
            assert failure.get("error_code") == exc.code
            return

        try:
            await asyncio.wait_for(
                client.call_tool(
                    screenshot_tool,
                    {
                        "name": f"aria_smoke_{uuid.uuid4().hex[:8]}",
                        "storeBase64": False,
                        "savePng": False,
                    },
                    **context,
                ),
                timeout=15,
            )
        except MCPToolError as exc:
            assert exc.code in _ACCEPTED_TOOL_FAILURE_CODES
            snapshot = client.get_health_snapshot()
            failure = snapshot.get("last_mcp_tool_failure")
            assert isinstance(failure, dict)
            assert failure.get("error_code") == exc.code
            return

        snapshot = client.get_health_snapshot()
        assert snapshot["status"] == "connected"
    finally:
        await client.disconnect_all()
