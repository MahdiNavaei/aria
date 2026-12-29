from __future__ import annotations

from fastapi.testclient import TestClient

from aria.api.main import app

client = TestClient(app)


def test_data_governance_export_summary_endpoint() -> None:
    response = client.get("/api/data-governance/export-summary")
    assert response.status_code == 200
    payload = response.json()
    assert "artifacts" in payload
    assert "user_context" in payload
    assert "jobs" in payload


def test_data_governance_reset_skills_endpoint() -> None:
    response = client.post("/api/data-governance/reset-skills", json={})
    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert "deleted_paths" in payload


def test_data_governance_revoke_access_endpoint() -> None:
    response = client.post("/api/data-governance/revoke-access", json={})
    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert "revoked_count" in payload
