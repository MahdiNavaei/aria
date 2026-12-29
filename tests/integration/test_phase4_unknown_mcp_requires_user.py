from __future__ import annotations

import pytest
from fastapi import HTTPException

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

