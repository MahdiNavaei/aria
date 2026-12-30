from aria.config import get_settings


def test_job_apply_workflow_jobs_endpoint(owner_client, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(get_settings().job_apply, "jobs_dir", str(tmp_path / "jobs"))
    response = owner_client.get("/api/jobs/?limit=5")
    assert response.status_code == 200

    payload = response.json()
    assert isinstance(payload, (list, dict))
