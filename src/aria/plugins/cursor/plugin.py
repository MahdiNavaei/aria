"""Cursor plugin for IDE-focused automation through MCP."""

from __future__ import annotations

from typing import Any, ClassVar

from aria.core.mcp import ARIAMCPClient, get_mcp_client
from aria.routing import IntentBuilder
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class CursorPlugin:
    """Plugin for Cursor IDE automation capabilities."""

    name = "cursor"
    version = "1.0.0"

    capabilities: ClassVar[list[str]] = [
        "cursor.editor.open_file",
        "cursor.editor.edit_code",
        "cursor.terminal.run_command",
        "cursor.chat.send_message",
    ]

    def __init__(
        self,
        mcp_client: ARIAMCPClient | None = None,
        server_command: list[str] | None = None,
    ) -> None:
        """Initialize plugin with optional injected MCP client for tests."""
        self._mcp_client = mcp_client
        self._server_command = server_command or ["node", "tools/cursor-mcp-server.js"]
        self._initialized = False

    async def initialize(self) -> bool:
        """Initialize plugin and connect to Cursor MCP server."""
        if self._mcp_client is None:
            self._mcp_client = get_mcp_client()
        self._initialized = await self._mcp_client.connect("cursor", self._server_command)
        return self._initialized

    async def execute(
        self,
        capability: str,
        parameters: dict[str, Any],
        context: dict[str, Any] | None = None,
    ) -> Any:  # noqa: ANN401
        """Execute one Cursor capability through MCP."""
        if not self._initialized or self._mcp_client is None:
            msg = "CursorPlugin not initialized"
            raise RuntimeError(msg)
        if capability not in self.capabilities:
            msg = f"Unknown capability: {capability}"
            raise ValueError(msg)

        task_description = (context or {}).get("task_description")
        if isinstance(task_description, str) and task_description.strip():
            intent = IntentBuilder.generate(
                goal=task_description,
                domain="cursor",
                generation_prompt=task_description,
            )
            return await self._mcp_client.call_tool(
                capability,
                parameters,
                intent=intent,
                validate_with_etac=True,
            )

        return await self._mcp_client.call_tool(capability, parameters)

    def get_brain_tools(self) -> list[dict[str, Any]]:
        """Return brain-facing tool definitions."""
        return [
            {
                "name": "cursor.editor.open_file",
                "description": "Open a file in Cursor IDE",
                "parameters": {
                    "path": {"type": "string", "description": "File path"},
                },
            },
            {
                "name": "cursor.editor.edit_code",
                "description": "Apply a code edit in Cursor IDE",
                "parameters": {
                    "path": {"type": "string"},
                    "instructions": {"type": "string"},
                },
            },
            {
                "name": "cursor.terminal.run_command",
                "description": "Execute a terminal command in Cursor",
                "parameters": {
                    "command": {"type": "string"},
                },
            },
        ]


def register_plugin() -> CursorPlugin:
    """Register Cursor plugin."""
    return CursorPlugin()
