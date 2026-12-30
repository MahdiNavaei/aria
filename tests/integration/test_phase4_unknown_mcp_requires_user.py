from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from aria.api.routes import mcp as mcp_route
from aria.api.routes.mcp import MCPConnectRequest, connect_mcp_server
from aria.config.settings import get_settings


@pytest.mark.asyncio
async def test_phase4_unknown_mcp_requires_user(monkeypatch: pytest.MonkeyPatch) -> None:
    get_settings.cache_clear()
    monkeypatch.setattr(
        mcp_route,
        "get_mcp_client",
        lambda: (_ for _ in ()).throw(AssertionError("client should not be constructed for blocked server")),
    )

    with pytest.raises(HTTPException) as exc_info:
        await connect_mcp_server(MCPConnectRequest(server_name="unknown-mcp"))

    assert exc_info.value.status_code == 403
    assert isinstance(exc_info.value.detail, dict)
    assert exc_info.value.detail.get("code") in {"input_unknown_mcp", "policy_engine_error"}


def test_phase4_unknown_mcp_cannot_be_self_approved() -> None:
    with pytest.raises(ValidationError):
        MCPConnectRequest(server_name="unknown-mcp", allow_unknown_server=True)


@pytest.mark.asyncio
async def test_phase4_mcp_connect_rejects_caller_command_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mcp_route, "_evaluate_mcp_server_policy", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        mcp_route,
        "get_mcp_server_metadata",
        lambda name: SimpleNamespace(server_name=name, enabled=True),
    )
    monkeypatch.setattr(
        mcp_route,
        "resolve_default_connect_target",
        lambda name: (["node", "trusted-launcher.js"], "stdio://node trusted-launcher.js"),
    )
    monkeypatch.setattr(
        mcp_route,
        "get_mcp_client",
        lambda: (_ for _ in ()).throw(AssertionError("client must not start")),
    )
    with pytest.raises(HTTPException) as exc_info:
        await connect_mcp_server(
            MCPConnectRequest(
                server_name="cursor",
                command=["sh", "-c", "touch /tmp/should-not-run"],
            ),
        )
    assert exc_info.value.status_code == 403
    assert exc_info.value.detail["code"] == "mcp_command_override_not_authorized"


@pytest.mark.asyncio
async def test_phase4_mcp_audit_does_not_log_connection_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    command = ["node", "trusted-launcher.js", "--api-key", "fixture-secret"]
    endpoint = "https://mcp.example.test/connect?token=fixture-secret"
    recorded: list[dict] = []

    class FakeClient:
        async def connect(self, server_name: str, **kwargs: object) -> bool:  # noqa: ARG002
            return True

        def get_available_tools(self) -> list[str]:
            return ["cursor.lookup"]

    monkeypatch.setattr(mcp_route, "_evaluate_mcp_server_policy", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        mcp_route,
        "get_mcp_server_metadata",
        lambda name: SimpleNamespace(server_name=name, enabled=True),
    )
    monkeypatch.setattr(
        mcp_route,
        "resolve_default_connect_target",
        lambda name: (command, endpoint),
    )
    monkeypatch.setattr(mcp_route, "get_mcp_client", FakeClient)
    monkeypatch.setattr(
        mcp_route,
        "audit_log",
        SimpleNamespace(log=lambda *args, **kwargs: recorded.append(kwargs.get("details", {}))),
    )

    response = await connect_mcp_server(
        MCPConnectRequest(server_name="cursor", command=command, endpoint=endpoint),
    )

    assert response["connected"] is True
    assert recorded == [{"connection_target_configured": True}]
    assert "fixture-secret" not in repr(recorded)
