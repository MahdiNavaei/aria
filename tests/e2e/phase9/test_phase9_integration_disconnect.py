from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from aria.api.main import app


@pytest.mark.e2e
def test_phase9_integration_disconnect_reconnect_flow(skip_if_not_e2e) -> None:  # noqa: ARG001
    client = TestClient(app)
    integration_id = "mcp"

    connect = client.post(
        f"/api/integrations/{integration_id}/connect",
        json={"granted_scopes": ["mcp:read", "mcp:execute"], "requested_feature": "tool_execute"},
    )
    assert connect.status_code == 200
    assert connect.json()["state"] == "connected"

    expired = client.post(f"/api/integrations/{integration_id}/expire")
    assert expired.status_code == 200
    assert expired.json()["state"] == "expired"
    assert expired.json()["reauth_required"] is True

    reauth = client.post(
        f"/api/integrations/{integration_id}/reauth",
        json={"granted_scopes": ["mcp:read", "mcp:execute"], "requested_feature": "tool_execute"},
    )
    assert reauth.status_code == 200
    assert reauth.json()["state"] == "connected"
