from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from aria.api.main import app


@pytest.mark.e2e
def test_phase9_partial_grant_state_is_limited(skip_if_not_e2e) -> None:  # noqa: ARG001
    client = TestClient(app)
    response = client.post(
        "/api/integrations/mcp/connect",
        json={"granted_scopes": ["mcp:read"], "requested_feature": "tool_execute"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["state"] == "limited"
    assert payload["reauth_required"] is True
    assert "mcp:execute" in payload["missing_scopes"]
