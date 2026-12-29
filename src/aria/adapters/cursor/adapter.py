"""Cursor adapter backed by MCP tools."""

from __future__ import annotations

from time import perf_counter
from typing import Any

from aria.core.hand.capability import (
    Capability,
    CapabilityAdapter,
    CapabilityCategory,
    CapabilityResult,
    ExecutionContext,
)
from aria.core.mcp.client import ARIAMCPClient, MCPToolError, get_mcp_client
from aria.core.mcp.selector import record_mcp_selection_outcome
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class CursorAdapter(CapabilityAdapter):
    """Execute Cursor capabilities through the MCP bridge."""

    def __init__(self, mcp_client: ARIAMCPClient | None = None) -> None:
        self._mcp = mcp_client or get_mcp_client()
        self._tool_map: dict[Capability, str] = {
            Capability.CURSOR_OPEN_FILE: "editor.open_file",
            Capability.CURSOR_EDIT: "editor.edit_code",
            Capability.CURSOR_RUN_COMMAND: "terminal.run_command",
            Capability.CURSOR_CHAT: "chat.send_message",
        }

    @property
    def category(self) -> CapabilityCategory:
        return CapabilityCategory.CURSOR

    @property
    def capabilities(self) -> list[Capability]:
        return list(self._tool_map.keys())

    async def initialize(self) -> None:
        """No-op: MCP connections are managed through /api/mcp endpoints."""
        return

    async def cleanup(self) -> None:
        """No-op: lifecycle handled by MCP client/session manager."""
        return

    async def execute(
        self,
        capability: Capability,
        parameters: dict[str, Any],
        context: ExecutionContext,
    ) -> CapabilityResult:
        """Execute one cursor capability via a connected MCP server."""
        tool_suffix = self._tool_map.get(capability)
        if tool_suffix is None:
            return CapabilityResult.fail(f"Unsupported cursor capability: {capability.value}")

        tool_candidates = self._resolve_tool_candidates(tool_suffix, context)
        if not tool_candidates:
            return CapabilityResult.fail(
                "Cursor MCP server is not connected. Connect it from Settings > MCP.",
            )

        attempted_errors: list[dict[str, Any]] = []
        for server_name, tool_name in tool_candidates:
            started = perf_counter()
            try:
                result = await self._mcp.call_tool(
                    tool_name,
                    parameters,
                    run_id=context.session_id,
                    step_id=context.step_id,
                    trace_id=context.trace_id,
                )
            except MCPToolError as exc:
                elapsed_ms = int((perf_counter() - started) * 1000)
                logger.warning(
                    "Cursor MCP call failed",
                    server=server_name,
                    tool=tool_name,
                    error_code=exc.code,
                    error=str(exc),
                )
                record_mcp_selection_outcome(
                    capability=capability.value,
                    session_id=context.session_id,
                    server_name=server_name,
                    success=False,
                    latency_ms=elapsed_ms,
                    error_code=exc.code,
                )
                attempted_errors.append(
                    {
                        "server_name": server_name,
                        "tool_name": tool_name,
                        "error_code": exc.code,
                        "message": str(exc),
                    },
                )
                continue
            except Exception as exc:  # noqa: BLE001
                elapsed_ms = int((perf_counter() - started) * 1000)
                logger.warning("Cursor MCP call failed", server=server_name, tool=tool_name, error=str(exc))
                record_mcp_selection_outcome(
                    capability=capability.value,
                    session_id=context.session_id,
                    server_name=server_name,
                    success=False,
                    latency_ms=elapsed_ms,
                    error_code="MCP_TOOL_PROTOCOL_ERROR",
                )
                attempted_errors.append(
                    {
                        "server_name": server_name,
                        "tool_name": tool_name,
                        "error_code": "MCP_TOOL_PROTOCOL_ERROR",
                        "message": str(exc),
                    },
                )
                continue

            elapsed_ms = int((perf_counter() - started) * 1000)
            record_mcp_selection_outcome(
                capability=capability.value,
                session_id=context.session_id,
                server_name=server_name,
                success=True,
                latency_ms=elapsed_ms,
                error_code=None,
            )
            return CapabilityResult.ok(
                {
                    "tool_name": tool_name,
                    "mcp_server_used": server_name,
                    "mcp_attempted_servers": [item[0] for item in tool_candidates],
                    "mcp_fallback_attempts": len(attempted_errors),
                    "mcp_selection_outcome_recorded": True,
                    "selection_outcome": "success",
                    "result": result,
                },
            )

        last_error = attempted_errors[-1] if attempted_errors else {}
        return CapabilityResult.fail(
            str(last_error.get("message") or "Cursor MCP call failed"),
            data={
                "error_code": str(last_error.get("error_code") or "MCP_TOOL_PROTOCOL_ERROR"),
                "tool_name": str(last_error.get("tool_name") or ""),
                "mcp_server_used": str(last_error.get("server_name") or ""),
                "mcp_attempted_servers": [item[0] for item in tool_candidates],
                "mcp_attempt_errors": attempted_errors,
                "mcp_selection_outcome_recorded": True,
                "selection_outcome": "failed",
            },
        )

    def _resolve_tool_candidates(self, suffix: str, context: ExecutionContext) -> list[tuple[str, str]]:
        available = self._mcp.get_available_tools()
        metadata = context.metadata if isinstance(context.metadata, dict) else {}
        ordered_servers: list[str] = []
        preferred_server = str(metadata.get("mcp_server") or "").strip()
        if preferred_server:
            ordered_servers.append(preferred_server)
        fallback_servers_raw = metadata.get("mcp_fallback_servers")
        if isinstance(fallback_servers_raw, list):
            ordered_servers.extend(
                str(item).strip()
                for item in fallback_servers_raw
                if str(item).strip()
            )
        for tool in available:
            server = tool.split(".", maxsplit=1)[0] if "." in tool else ""
            if server:
                ordered_servers.append(server)

        # Stable de-dup.
        seen_servers: set[str] = set()
        server_candidates: list[str] = []
        for server in ordered_servers:
            normalized = str(server).strip()
            if not normalized or normalized in seen_servers:
                continue
            seen_servers.add(normalized)
            server_candidates.append(normalized)

        resolved: list[tuple[str, str]] = []
        seen_tools: set[str] = set()
        for server in server_candidates:
            exact = f"{server}.{suffix}"
            if exact in available and exact not in seen_tools:
                resolved.append((server, exact))
                seen_tools.add(exact)

            # Some servers expose same capability names with custom prefixes.
            for tool_name in available:
                if tool_name in seen_tools:
                    continue
                if not tool_name.endswith(f".{suffix}"):
                    continue
                candidate_server = tool_name.split(".", maxsplit=1)[0] if "." in tool_name else ""
                if candidate_server == server:
                    resolved.append((server, tool_name))
                    seen_tools.add(tool_name)
        return resolved
