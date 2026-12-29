from __future__ import annotations

import pytest
from fastapi import HTTPException

from aria.api.routes import mcp as mcp_route
from aria.api.routes.mcp import MCPCallRequest, call_mcp_tool


class _FakeClient:
    async def call_tool(self, tool_name: str, arguments: dict, **kwargs):  # noqa: ANN001
        _ = tool_name, arguments, kwargs
        raise PermissionError("denied")


@pytest.mark.asyncio
async def test_phase4_permission_denied_audit(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: list[tuple[str, dict]] = []

    class _Audit:
        @staticmethod
        def log(event_type: str, **kwargs):  # noqa: ANN003, ANN201
            captured.append((event_type, kwargs))

    monkeypatch.setattr(mcp_route, "audit_log", _Audit())
    monkeypatch.setattr(mcp_route, "get_mcp_client", lambda: _FakeClient())
    monkeypatch.setattr(mcp_route, "_evaluate_mcp_server_policy", lambda *_args, **_kwargs: None)

    with pytest.raises(HTTPException) as exc_info:
        await call_mcp_tool(
            MCPCallRequest(
                tool_name="cursor.search",
                arguments={"q": "test"},
                run_id="run-1",
                step_id="step-1",
                trace_id="trace-1",
            ),
        )

    assert exc_info.value.status_code == 403
    assert any(event == "integration.mcp.permission_denied" for event, _ in captured)

