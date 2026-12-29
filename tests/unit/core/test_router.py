"""Unit tests for task router and respond_only."""

from __future__ import annotations

import pytest

from aria.core.router.task_router import Domain, get_task_router, is_respond_only


@pytest.mark.asyncio
async def test_router_routes_safe_short_reply_to_respond_only() -> None:
    """Smoke prompt 'سلام. فقط یک کلمه بگو: آماده' routes to generic (respond_only)."""
    assert is_respond_only("سلام. فقط یک کلمه بگو: آماده") is True
    router = get_task_router()
    result = await router.route_task("سلام. فقط یک کلمه بگو: آماده")
    assert result == Domain.GENERIC


@pytest.mark.asyncio
async def test_router_auto_connects_required_mcp_without_manual_selection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Desktop start path should continue when MCP auto-bootstrap succeeds."""
    from aria.api.websocket.server import _ensure_domain_dependencies  # noqa: PLC0415
    from aria.core.mcp.task_bootstrap import MCPTaskBootstrapResult  # noqa: PLC0415

    async def _fake_bootstrap(*_args, **_kwargs):  # noqa: ANN202
        return MCPTaskBootstrapResult(
            required=True,
            connected=True,
            selected_server="cursor",
            attempted_servers=("cursor",),
            diagnostics={"status": "connected"},
        )

    monkeypatch.setattr("aria.api.websocket.server.ensure_mcp_ready_for_task", _fake_bootstrap)
    await _ensure_domain_dependencies("desktop")


@pytest.mark.asyncio
async def test_router_surfaces_actionable_error_when_mcp_bootstrap_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When required MCP bootstrap fails, websocket returns actionable diagnostic."""
    from aria.api.websocket.server import _ensure_domain_dependencies  # noqa: PLC0415
    from aria.core.mcp.task_bootstrap import MCPTaskBootstrapResult  # noqa: PLC0415

    async def _fake_bootstrap(*_args, **_kwargs):  # noqa: ANN202
        return MCPTaskBootstrapResult(
            required=True,
            connected=False,
            selected_server=None,
            attempted_servers=("cursor",),
            diagnostics={
                "status": "disconnected",
                "last_error_code": "MCP_PORT_CLOSED",
                "retry_hint": "Start MCP server.",
            },
        )

    monkeypatch.setattr("aria.api.websocket.server.ensure_mcp_ready_for_task", _fake_bootstrap)
    with pytest.raises(ValueError) as exc_info:
        await _ensure_domain_dependencies("desktop")
    assert "MCP unavailable" in str(exc_info.value)
    assert "MCP_PORT_CLOSED" in str(exc_info.value)
    assert "Start MCP server" in str(exc_info.value)


def test_router_does_not_route_tool_intent_to_respond_only() -> None:
    """Prompts with tool verbs do NOT route to respond_only."""
    assert is_respond_only("open excel and click the first cell") is False
    assert is_respond_only("کلیک کن روی دکمه") is False


def test_registry_add_new_domain_without_code_change() -> None:
    """Registry loads from config; new domains in config are available."""
    from aria.core.router.capability_registry import get_capability_registry

    registry = get_capability_registry()
    assert "job_apply" in registry
    assert "cursor" in registry
    assert "desktop" in registry
    assert "generic" in registry
    for domain, entry in registry.items():
        assert isinstance(entry, dict)
        assert "domain" in entry or "keywords" in entry or "required_tools" in entry
