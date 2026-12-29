"""Task-start MCP bootstrap helpers.

This module provides a deterministic MCP auto-selection/auto-connect path so
task execution is not blocked on manual MCP selection in UI.
"""

from __future__ import annotations

import shlex
from dataclasses import dataclass
from typing import Any

from aria.config import get_settings
from aria.core.mcp.capability_contracts import load_mcp_capability_contracts
from aria.core.mcp.client import ARIAMCPClient, get_mcp_client
from aria.core.mcp.registry import get_domain_candidate_servers, resolve_default_connect_target
from aria.utils.logging import get_logger

logger = get_logger(__name__)

_REQUIRED_DOMAINS = {"cursor", "desktop"}


@dataclass(frozen=True, slots=True)
class MCPTaskBootstrapResult:
    """Outcome of task-start MCP bootstrap."""

    required: bool
    connected: bool
    selected_server: str | None
    attempted_servers: tuple[str, ...]
    diagnostics: dict[str, Any]


def _as_clean_str(value: Any) -> str | None:  # noqa: ANN401
    text = str(value or "").strip()
    return text or None


def _as_command_list(value: Any) -> list[str] | None:  # noqa: ANN401
    if isinstance(value, list):
        parsed = [str(item).strip() for item in value if str(item).strip()]
        return parsed or None
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            return None
        try:
            parsed = [token.strip() for token in shlex.split(cleaned) if token.strip()]
        except ValueError:
            parsed = [token.strip() for token in cleaned.split(" ") if token.strip()]
        return parsed or None
    return None


def _extract_mcp_preferences(user_preferences: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(user_preferences, dict):
        return {}
    raw = user_preferences.get("mcp")
    if not isinstance(raw, dict):
        return {}
    return dict(raw)


def _preferred_server_from_preferences(user_preferences: dict[str, Any] | None) -> str | None:
    prefs = _extract_mcp_preferences(user_preferences)
    for key in ("selected_server", "preferred_server", "server_name", "server"):
        value = _as_clean_str(prefs.get(key))
        if value:
            return value
    return None


def resolve_preferred_mcp_server(
    *,
    capability: str,
    domain: str,
    user_preferences: dict[str, Any] | None,
) -> str | None:
    """Resolve preferred MCP server for one capability/domain.

    Priority:
    1) explicit user preference (`user_preferences.mcp.preferred_server`)
    2) deterministic capability/domain defaults
    """

    preferred = _preferred_server_from_preferences(user_preferences)
    if preferred:
        return preferred

    cap = str(capability or "").strip().lower()
    normalized_domain = str(domain or "").strip().lower()
    if cap.startswith("cursor.") or normalized_domain == "cursor":
        return "cursor"
    if normalized_domain == "desktop":
        return "cursor"
    return None


def _candidate_servers_for_task(
    *,
    domain: str,
    user_preferences: dict[str, Any] | None,
) -> list[str]:
    normalized_domain = str(domain or "").strip().lower()
    candidates: list[str] = []

    preferred = _preferred_server_from_preferences(user_preferences)
    if preferred:
        candidates.append(preferred)

    for item in get_domain_candidate_servers(normalized_domain):
        candidates.append(item.server_name)

    # Domain contracts remain explicit source of required behavior.
    domain_contracts, _ = load_mcp_capability_contracts()
    domain_contract = domain_contracts.get(normalized_domain)
    if domain_contract is not None:
        candidates.extend(list(domain_contract.primary))
        candidates.extend(list(domain_contract.fallback))

    if normalized_domain in _REQUIRED_DOMAINS and "cursor" not in candidates:
        # Backward compatible default for hard-required domains.
        candidates.append("cursor")

    # Stable de-dup preserving order.
    seen: set[str] = set()
    deduped: list[str] = []
    for server_name in candidates:
        normalized = str(server_name).strip()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        deduped.append(normalized)
    return deduped


def _allowed_servers() -> set[str]:
    settings = get_settings()
    allowlisted = {
        str(item).strip()
        for item in settings.policy_wall.allowlist.mcp_servers
        if str(item).strip()
    }
    authorized = {
        str(item).strip()
        for item in settings.tooling_execution.sandbox.mcp_authorized_endpoints
        if str(item).strip()
    }
    return allowlisted | authorized


def _resolve_connect_args(
    *,
    server_name: str,
    user_preferences: dict[str, Any] | None,
) -> tuple[list[str] | None, str | None]:
    prefs = _extract_mcp_preferences(user_preferences)
    preferred_server = _preferred_server_from_preferences(user_preferences)

    # Apply explicit command/endpoint only when they target selected server.
    if preferred_server and preferred_server == server_name:
        pref_command = _as_command_list(prefs.get("command"))
        pref_endpoint = _as_clean_str(prefs.get("endpoint"))
        if pref_command or pref_endpoint:
            return pref_command, pref_endpoint

    command, endpoint = resolve_default_connect_target(server_name)
    return command, endpoint


def _safe_snapshot(client: ARIAMCPClient) -> dict[str, Any]:
    try:
        snapshot = client.get_health_snapshot()
        if isinstance(snapshot, dict):
            return dict(snapshot)
        return {}
    except Exception as exc:  # noqa: BLE001
        logger.debug("MCP health snapshot failed", error=str(exc))
        return {}


def format_mcp_unavailable_message(result: MCPTaskBootstrapResult) -> str:
    """Build actionable MCP unavailability message for API/UI surfaces."""

    diagnostics = dict(result.diagnostics or {})
    code = str(diagnostics.get("last_error_code") or "MCP_PORT_CLOSED")
    hint = str(diagnostics.get("retry_hint") or "Start MCP server and retry.")
    attempted = ", ".join(result.attempted_servers)
    if attempted:
        hint = f"{hint} Attempted: {attempted}."
    return f"MCP unavailable ({code}). {hint}"


async def ensure_mcp_ready_for_task(
    *,
    domain: str,
    user_preferences: dict[str, Any] | None = None,
    client: ARIAMCPClient | None = None,
) -> MCPTaskBootstrapResult:
    """Ensure MCP readiness for task start.

    This is fail-open for non-required domains and fail-closed for domains in
    `_REQUIRED_DOMAINS`.
    """

    normalized_domain = str(domain or "").strip().lower()
    required = normalized_domain in _REQUIRED_DOMAINS
    mcp_client = client or get_mcp_client()
    before = _safe_snapshot(mcp_client)

    if str(before.get("status") or "").lower() == "connected":
        selected = next(iter(mcp_client.sessions.keys()), None)
        return MCPTaskBootstrapResult(
            required=required,
            connected=True,
            selected_server=selected,
            attempted_servers=(),
            diagnostics=before,
        )

    candidates = _candidate_servers_for_task(
        domain=normalized_domain,
        user_preferences=user_preferences,
    )
    if not required and not candidates:
        return MCPTaskBootstrapResult(
            required=False,
            connected=False,
            selected_server=None,
            attempted_servers=(),
            diagnostics=before,
        )

    prefs = _extract_mcp_preferences(user_preferences)
    auto_connect = bool(prefs.get("auto_connect", True))
    allow_unknown = bool(prefs.get("allow_unknown_server", False))
    allowed_servers = _allowed_servers()

    attempted: list[str] = []
    connected_server: str | None = None

    if auto_connect:
        for server_name in candidates:
            if not allow_unknown and allowed_servers and server_name not in allowed_servers:
                logger.info(
                    "Skipping MCP auto-connect for non-allowlisted server",
                    server_name=server_name,
                )
                continue
            command, endpoint = _resolve_connect_args(
                server_name=server_name,
                user_preferences=user_preferences,
            )
            attempted.append(server_name)
            if await mcp_client.connect(server_name, command=command, endpoint=endpoint):
                connected_server = server_name
                break

    after = _safe_snapshot(mcp_client)
    connected = str(after.get("status") or "").lower() == "connected"
    if not connected and connected_server is not None:
        connected = True

    if connected and connected_server is None:
        connected_server = next(iter(mcp_client.sessions.keys()), None)

    return MCPTaskBootstrapResult(
        required=required,
        connected=connected,
        selected_server=connected_server,
        attempted_servers=tuple(attempted),
        diagnostics=after,
    )
