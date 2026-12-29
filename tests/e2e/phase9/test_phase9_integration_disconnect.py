from __future__ import annotations

import pytest


@pytest.mark.e2e
def test_phase9_integration_disconnect_reconnect_flow(skip_if_not_e2e, phase9_client) -> None:  # noqa: ARG001
    client, user, admin, _other = phase9_client
    integration_id = "mcp"

    assert client.post(f"/api/integrations/{integration_id}/connect", headers=user, json={}).status_code == 403
    connect = client.post(
        f"/api/integrations/{integration_id}/connect",
        headers=admin,
        json={"granted_scopes": ["mcp:read", "mcp:execute"], "requested_feature": "tool_execute"},
    )
    assert connect.status_code == 200
    assert connect.json()["state"] == "connected"

    expired = client.post(f"/api/integrations/{integration_id}/expire", headers=admin)
    assert expired.status_code == 200
    assert expired.json()["state"] == "expired"
    assert expired.json()["reauth_required"] is True

    reauth = client.post(
        f"/api/integrations/{integration_id}/reauth",
        headers=admin,
        json={"granted_scopes": ["mcp:read", "mcp:execute"], "requested_feature": "tool_execute"},
    )
    assert reauth.status_code == 200
    assert reauth.json()["state"] == "connected"
