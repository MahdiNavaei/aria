"""MCP management API routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from aria.config import get_settings
from aria.core.mcp.client import MCPToolError, get_mcp_client
from aria.core.mcp.endpoint import MCPResolveError, resolve_mcp_endpoint
from aria.core.mcp.registry import build_mcp_catalog_entries, resolve_default_connect_target
from aria.core.policy_wall.engine import get_policy_wall_engine
from aria.core.policy_wall.models import InputPolicyRequest
from aria.core.policy_wall.reason_codes import PolicyReasonCode
from aria.core.security import get_security_audit_log
from aria.utils.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)
audit_log = get_security_audit_log()
MCP_API_SCHEMA_VERSION = "mcp.api.v1"

def _evaluate_mcp_server_policy(
    server_name: str,
    *,
    source: str,
    allow_unknown_server: bool = False,
) -> None:
    policy = get_policy_wall_engine().evaluate_input(
        InputPolicyRequest(
            source=source,
            payload={"server_name": server_name},
            requested_mcp_server=server_name,
        ),
    )
    if policy.decision.value == "allow":
        return
    if (
        allow_unknown_server
        and policy.decision.value == "ask_user"
        and policy.reason_code == PolicyReasonCode.INPUT_UNKNOWN_MCP
    ):
        audit_log.log(
            "integration.mcp.policy_override",
            actor=source,
            resource=server_name,
            outcome="allow_unknown_server",
            details={
                "reason_code": policy.reason_code,
                "remediation_hint": policy.remediation_hint,
            },
        )
        return
    audit_log.log(
        "integration.mcp.policy_blocked",
        actor=source,
        resource=server_name,
        outcome=policy.decision.value,
        details={
            "reason_code": policy.reason_code,
            "remediation_hint": policy.remediation_hint,
        },
    )
    raise HTTPException(
        status_code=403,
        detail={
            "code": policy.reason_code,
            "message": policy.remediation_hint,
            "decision": policy.decision.value,
        },
    )


class MCPConnectRequest(BaseModel):
    """Connect payload for one MCP server."""

    server_name: str = Field(min_length=1)
    command: list[str] | None = None
    endpoint: str | None = None
    allow_unknown_server: bool = False


class MCPCallRequest(BaseModel):
    """Tool invocation payload."""

    tool_name: str = Field(min_length=1)
    arguments: dict[str, Any] = Field(default_factory=dict)
    run_id: str | None = None
    step_id: str | None = None
    trace_id: str | None = None


def _derive_connection_state(*, diagnostics: dict[str, Any], connected_servers: list[str], tool_count: int) -> str:
    status = str(diagnostics.get("status") or "").strip().lower()
    error_code = str(diagnostics.get("last_error_code") or "").strip().lower()
    has_tool_failure = diagnostics.get("last_mcp_tool_failure") is not None
    if status == "connected":
        if has_tool_failure:
            return "degraded"
        return "connected"
    if status == "degraded" or has_tool_failure:
        return "degraded"
    if error_code.startswith("blocked_") or error_code in {
        "input_unknown_mcp",
        "policy_blocked",
        "permission_denied",
        "mcp_server_not_authorized",
    }:
        return "blocked"
    if connected_servers or tool_count > 0:
        return "degraded"
    return "disconnected"


@router.get("/mcp/catalog")
async def get_mcp_catalog() -> dict[str, Any]:
    """Return MCP catalog entries for settings UI selection."""
    settings = get_settings()
    allowlisted_servers = {
        item.strip()
        for item in settings.policy_wall.allowlist.mcp_servers
        if str(item).strip()
    }
    authorized_servers = {
        item.strip()
        for item in settings.tooling_execution.sandbox.mcp_authorized_endpoints
        if str(item).strip()
    }
    client = get_mcp_client()
    connected_servers = {name.strip() for name in client.sessions if str(name).strip()}
    servers = build_mcp_catalog_entries(
        allowlisted_servers=allowlisted_servers,
        authorized_servers=authorized_servers,
        connected_servers=connected_servers,
    )
    return {
        "schema_version": MCP_API_SCHEMA_VERSION,
        "servers": servers,
        "allowlisted_servers": sorted(allowlisted_servers),
        "authorized_servers": sorted(authorized_servers),
        "connected_servers": sorted(connected_servers),
        "custom_server_supported": True,
    }


@router.get("/mcp/status")
async def get_mcp_status() -> dict[str, Any]:
    """Return connected MCP servers and discovered tools."""
    client = get_mcp_client()
    tools = client.get_available_tools()
    diagnostics = _normalize_mcp_status_diagnostics(client.get_health_snapshot())
    connected_servers = sorted(client.sessions.keys())
    connection_state = _derive_connection_state(
        diagnostics=diagnostics,
        connected_servers=connected_servers,
        tool_count=len(tools),
    )
    diagnostics["connection_state"] = connection_state
    return {
        "schema_version": MCP_API_SCHEMA_VERSION,
        "status": diagnostics.get("status", "unknown"),
        "connection_state": connection_state,
        "diagnostics": diagnostics,
        "connected_servers": connected_servers,
        "tools": tools,
        "tool_count": len(tools),
    }


@router.post("/mcp/connect")
async def connect_mcp_server(payload: MCPConnectRequest) -> dict[str, Any]:
    """Connect to one MCP server and discover tools."""
    _evaluate_mcp_server_policy(
        payload.server_name,
        source="api.mcp.connect",
        allow_unknown_server=payload.allow_unknown_server,
    )
    client = get_mcp_client()
    resolved_command = payload.command
    resolved_endpoint = payload.endpoint
    if not resolved_command and not resolved_endpoint:
        default_command, default_endpoint = resolve_default_connect_target(payload.server_name)
        resolved_command = default_command
        resolved_endpoint = default_endpoint

    ok = await client.connect(
        payload.server_name,
        command=resolved_command,
        endpoint=resolved_endpoint,
    )
    if not ok:
        diagnostics = client.get_health_snapshot()
        raise HTTPException(
            status_code=400,
            detail={
                "code": diagnostics.get("last_error_code", "MCP_PORT_CLOSED"),
                "message": diagnostics.get("last_error_message", "Failed to connect MCP server"),
                "retry_hint": diagnostics.get("retry_hint", "Retry after starting MCP server."),
            },
        )
    audit_log.log(
        "integration.mcp.connected",
        actor="api.mcp.connect",
        resource=payload.server_name,
        details={"command": resolved_command, "endpoint": resolved_endpoint},
    )
    return {
        "schema_version": MCP_API_SCHEMA_VERSION,
        "connected": True,
        "connection_state": "connected",
        "server_name": payload.server_name,
        "tools": [
            tool_name
            for tool_name in client.get_available_tools()
            if tool_name.startswith(f"{payload.server_name}.")
        ],
    }


@router.post("/mcp/disconnect/{server_name}")
async def disconnect_mcp_server(server_name: str) -> dict[str, Any]:
    """Disconnect one MCP server."""
    _evaluate_mcp_server_policy(server_name, source="api.mcp.disconnect")
    client = get_mcp_client()
    await client.disconnect(server_name)
    audit_log.log(
        "integration.mcp.disconnected",
        actor="api.mcp.disconnect",
        resource=server_name,
    )
    return {
        "schema_version": MCP_API_SCHEMA_VERSION,
        "disconnected": True,
        "connection_state": "disconnected",
        "server_name": server_name,
    }


@router.get("/mcp/tools")
async def list_mcp_tools() -> dict[str, Any]:
    """List discovered MCP tools and schemas."""
    client = get_mcp_client()
    tools = [
        {
            "name": tool_name,
            "schema": client.get_tool_schema(tool_name),
        }
        for tool_name in client.get_available_tools()
    ]
    diagnostics = _normalize_mcp_status_diagnostics(client.get_health_snapshot())
    connection_state = _derive_connection_state(
        diagnostics=diagnostics,
        connected_servers=sorted(client.sessions.keys()),
        tool_count=len(tools),
    )
    return {
        "schema_version": MCP_API_SCHEMA_VERSION,
        "connection_state": connection_state,
        "tools": tools,
        "count": len(tools),
    }


@router.post("/mcp/call")
async def call_mcp_tool(payload: MCPCallRequest) -> dict[str, Any]:
    """Invoke one discovered MCP tool."""
    server_name = (
        payload.tool_name.split(".", maxsplit=1)[0]
        if "." in payload.tool_name
        else payload.tool_name
    )
    _evaluate_mcp_server_policy(server_name, source="api.mcp.call")
    client = get_mcp_client()
    try:
        result = await client.call_tool(
            payload.tool_name,
            payload.arguments,
            run_id=payload.run_id,
            step_id=payload.step_id,
            trace_id=payload.trace_id,
        )
    except MCPToolError as exc:
        audit_log.log(
            "integration.mcp.call_failed",
            actor="api.mcp.call",
            resource=payload.tool_name,
            outcome=exc.code,
            details={
                "run_id": payload.run_id,
                "step_id": payload.step_id,
                "trace_id": payload.trace_id,
                "phase": exc.phase,
            },
        )
        status_code = 504 if exc.code == "MCP_TOOL_TIMEOUT" else 502
        raise HTTPException(
            status_code=status_code,
            detail={
                "code": exc.code,
                "message": str(exc),
                "tool_name": exc.tool_name,
                "phase": exc.phase,
                "timeout_ms": exc.timeout_ms,
                "elapsed_ms": exc.elapsed_ms,
                "hint": exc.hint,
            },
        ) from exc
    except PermissionError as exc:
        audit_log.log(
            "integration.mcp.permission_denied",
            actor="api.mcp.call",
            resource=payload.tool_name,
            outcome="denied",
            details={
                "run_id": payload.run_id,
                "step_id": payload.step_id,
                "trace_id": payload.trace_id,
            },
        )
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        audit_log.log(
            "integration.mcp.call_failed",
            actor="api.mcp.call",
            resource=payload.tool_name,
            outcome="protocol_error",
            details={
                "run_id": payload.run_id,
                "step_id": payload.step_id,
                "trace_id": payload.trace_id,
            },
        )
        logger.exception("MCP tool call failed", tool_name=payload.tool_name, error=str(exc))
        raise HTTPException(
            status_code=500,
            detail={
                "code": "MCP_TOOL_PROTOCOL_ERROR",
                "message": str(exc),
                "tool_name": payload.tool_name,
                "hint": "Reconnect MCP and retry.",
            },
        ) from exc
    audit_log.log(
        "integration.mcp.call_succeeded",
        actor="api.mcp.call",
        resource=payload.tool_name,
        details={
            "run_id": payload.run_id,
            "step_id": payload.step_id,
            "trace_id": payload.trace_id,
        },
    )
    return {
        "schema_version": MCP_API_SCHEMA_VERSION,
        "tool_name": payload.tool_name,
        "result": result,
    }


def _normalize_mcp_status_diagnostics(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Normalize MCP diagnostics payload for backward/forward compatibility."""
    diagnostics = dict(snapshot or {})
    resolved = None
    try:
        resolved = resolve_mcp_endpoint(settings=get_settings())
    except MCPResolveError:
        resolved = None

    configured_endpoint = str(
        diagnostics.get("configured_endpoint")
        or (resolved.configured_endpoint if resolved else diagnostics.get("endpoint") or "stdio://cursor-mcp-server"),
    )
    resolved_endpoint = str(
        diagnostics.get("resolved_endpoint")
        or diagnostics.get("endpoint")
        or (resolved.endpoint if resolved else "stdio://node tools/cursor-mcp-server.js"),
    )
    start_hint = str(
        diagnostics.get("start_command_hint")
        or (resolved.start_command_hint if resolved else "node tools/cursor-mcp-server.js"),
    )
    if "cursor-mcp-server" in start_hint:
        start_hint = "node tools/cursor-mcp-server.js"
    if resolved_endpoint.strip().lower() == "stdio://node":
        resolved_endpoint = f"stdio://{start_hint}"

    transport = str(diagnostics.get("transport") or "").strip().lower()
    if transport not in {"stdio", "http"}:
        transport = "http" if resolved_endpoint.startswith(("http://", "https://")) else "stdio"

    diagnostics.setdefault("status", "disconnected")
    diagnostics.setdefault("last_check_timestamp", "")
    diagnostics.setdefault("last_error_code", None)
    diagnostics.setdefault("last_error_message", None)
    diagnostics.setdefault("retry_hint", "Start MCP server and retry.")

    diagnostics["configured_endpoint"] = configured_endpoint
    diagnostics["resolved_endpoint"] = resolved_endpoint
    diagnostics["endpoint"] = resolved_endpoint
    diagnostics["transport"] = transport
    diagnostics["start_command_hint"] = start_hint
    diagnostics.setdefault("last_mcp_tool_failure", None)
    return diagnostics
