from __future__ import annotations

from types import SimpleNamespace

import pytest

from aria.core.mcp.task_bootstrap import (
    ensure_mcp_ready_for_task,
    format_mcp_unavailable_message,
    resolve_preferred_mcp_server,
)


def _fake_settings(*, allowlisted: list[str], authorized: list[str]) -> SimpleNamespace:
    return SimpleNamespace(
        policy_wall=SimpleNamespace(
            allowlist=SimpleNamespace(
                mcp_servers=list(allowlisted),
            ),
        ),
        tooling_execution=SimpleNamespace(
            sandbox=SimpleNamespace(
                mcp_authorized_endpoints=list(authorized),
            ),
        ),
    )


class _FakeMcpClient:
    def __init__(self) -> None:
        self.connected = False
        self.connected_server: str | None = None
        self.calls: list[tuple[str, list[str] | None, str | None]] = []

    def get_health_snapshot(self) -> dict[str, str]:
        if self.connected:
            return {"status": "connected"}
        return {
            "status": "disconnected",
            "last_error_code": "MCP_PORT_CLOSED",
            "retry_hint": "Start MCP server.",
        }

    async def connect(
        self,
        server_name: str,
        command: list[str] | None = None,
        endpoint: str | None = None,
    ) -> bool:
        self.calls.append((server_name, command, endpoint))
        self.connected = True
        self.connected_server = server_name
        return True

    @property
    def sessions(self) -> dict[str, object]:
        if not self.connected or not self.connected_server:
            return {}
        return {self.connected_server: object()}


def test_resolve_preferred_mcp_server_pref_overrides_defaults() -> None:
    preferred = resolve_preferred_mcp_server(
        capability="cursor.run_command",
        domain="cursor",
        user_preferences={"mcp": {"preferred_server": "playwright"}},
    )
    assert preferred == "playwright"


@pytest.mark.asyncio
async def test_ensure_mcp_ready_required_domain_autoconnects_default_cursor(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = _FakeMcpClient()
    monkeypatch.setattr(
        "aria.core.mcp.task_bootstrap.get_settings",
        lambda: _fake_settings(allowlisted=["cursor"], authorized=["cursor"]),
    )

    result = await ensure_mcp_ready_for_task(domain="desktop", client=fake_client)

    assert result.required is True
    assert result.connected is True
    assert result.selected_server == "cursor"
    assert result.attempted_servers == ("cursor",)
    assert fake_client.calls and fake_client.calls[0][0] == "cursor"


@pytest.mark.asyncio
async def test_ensure_mcp_ready_non_required_domain_is_fail_open(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = _FakeMcpClient()
    monkeypatch.setattr(
        "aria.core.mcp.task_bootstrap.get_settings",
        lambda: _fake_settings(allowlisted=["cursor"], authorized=["cursor"]),
    )

    result = await ensure_mcp_ready_for_task(domain="job_apply", client=fake_client)

    assert result.required is False
    assert result.connected is False
    assert result.selected_server is None
    assert result.attempted_servers == ()


@pytest.mark.asyncio
async def test_ensure_mcp_ready_required_domain_with_auto_connect_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = _FakeMcpClient()
    monkeypatch.setattr(
        "aria.core.mcp.task_bootstrap.get_settings",
        lambda: _fake_settings(allowlisted=["cursor"], authorized=["cursor"]),
    )

    result = await ensure_mcp_ready_for_task(
        domain="cursor",
        user_preferences={"mcp": {"auto_connect": False}},
        client=fake_client,
    )

    assert result.required is True
    assert result.connected is False
    assert result.attempted_servers == ()
    assert "MCP unavailable" in format_mcp_unavailable_message(result)
