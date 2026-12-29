from fastapi.testclient import TestClient

from aria.api.main import app


client = TestClient(app)


def test_job_apply_workflow_jobs_endpoint() -> None:
    response = client.get("/api/jobs/?limit=5")
    assert response.status_code == 200

    payload = response.json()
    assert isinstance(payload, (list, dict))
