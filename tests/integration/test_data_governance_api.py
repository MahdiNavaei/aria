from __future__ import annotations

import pytest

from aria.config import get_settings


@pytest.fixture(autouse=True)
def _isolated_governance_paths(tmp_path, monkeypatch):
    from aria.api.routes import data_governance
    from aria.core.security.secrets import SecretsManager

    settings = get_settings()
    monkeypatch.setattr(settings.learning, "artifacts_dir", str(tmp_path / "artifacts"))
    monkeypatch.setattr(settings.user_context, "storage_path", str(tmp_path / "users"))
    monkeypatch.setattr(settings.job_apply, "jobs_dir", str(tmp_path / "jobs"))
    manager = SecretsManager(str(tmp_path / "secrets.json"))
    monkeypatch.setattr(data_governance, "get_secrets_manager", lambda: manager)


def test_data_governance_export_summary_endpoint(admin_client) -> None:
    response = admin_client.get("/api/data-governance/export-summary")
    assert response.status_code == 200
    payload = response.json()
    assert "artifacts" in payload
    assert "user_context" in payload
    assert "jobs" in payload


def test_data_governance_reset_skills_endpoint(admin_client) -> None:
    response = admin_client.post("/api/data-governance/reset-skills", json={})
    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert "deleted_paths" in payload


def test_data_governance_revoke_access_endpoint(admin_client) -> None:
    response = admin_client.post("/api/data-governance/revoke-access", json={})
    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert "revoked_count" in payload
