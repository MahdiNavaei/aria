from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from aria.api.main import app


@pytest.fixture(autouse=True)
def _isolated_integration_states(monkeypatch):
    from aria.api.routes import integrations

    monkeypatch.setattr(integrations, "_INTEGRATION_STATES", {})


def test_phase9_permissions_incremental_partial_and_reauth_flow(admin_client) -> None:
    integration_id = "mcp"

    connect_partial = admin_client.post(
        f"/api/integrations/{integration_id}/connect",
        json={
            "granted_scopes": ["mcp:read"],
            "requested_feature": "tool_execute",
        },
    )
    assert connect_partial.status_code == 200
    assert connect_partial.headers["Cache-Control"].startswith("no-store")
    partial_payload = connect_partial.json()
    assert partial_payload["state"] == "limited"
    assert "mcp:execute" in partial_payload["missing_scopes"]
    assert partial_payload["reauth_required"] is True

    states = admin_client.get("/api/integrations/states")
    assert states.status_code == 200
    integrations = states.json()["integrations"]
    assert any(item["integration_id"] == integration_id for item in integrations)

    reauth_full = admin_client.post(
        f"/api/integrations/{integration_id}/reauth",
        json={
            "granted_scopes": ["mcp:read", "mcp:execute"],
            "requested_feature": "tool_execute",
        },
    )
    assert reauth_full.status_code == 200
    assert reauth_full.headers["Cache-Control"].startswith("no-store")
    full_payload = reauth_full.json()
    assert full_payload["state"] == "connected"
    assert full_payload["missing_scopes"] == []
    assert full_payload["reauth_required"] is False

    revoked = admin_client.post(f"/api/integrations/{integration_id}/revoke")
    assert revoked.status_code == 200
    revoked_payload = revoked.json()
    assert revoked_payload["state"] == "revoked"
    assert revoked_payload["reauth_required"] is True


def test_phase9_permissions_expire_requires_existing_integration(admin_client) -> None:
    response = admin_client.post("/api/integrations/non-existing/expire")
    assert response.status_code == 404


def test_phase9_permissions_reject_unauthenticated_and_nonadmin(api_principals) -> None:
    client = TestClient(app)
    try:
        assert client.get("/api/integrations/states").status_code == 401
        headers = {"x-api-key": api_principals["integration-user"]}
        assert client.get("/api/integrations/states", headers=headers).status_code == 403
        assert client.post("/api/integrations/mcp/revoke", headers=headers).status_code == 403
    finally:
        client.close()
