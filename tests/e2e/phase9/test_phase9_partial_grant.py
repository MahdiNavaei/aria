from __future__ import annotations

import pytest


@pytest.mark.e2e
def test_phase9_partial_grant_state_is_limited(skip_if_not_e2e, phase9_client) -> None:  # noqa: ARG001
    client, _user, admin, _other = phase9_client
    response = client.post(
        "/api/integrations/mcp/connect",
        headers=admin,
        json={"granted_scopes": ["mcp:read"], "requested_feature": "tool_execute"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["state"] == "limited"
    assert payload["reauth_required"] is True
    assert "mcp:execute" in payload["missing_scopes"]
