from fastapi.testclient import TestClient

from aria.api.main import app


client = TestClient(app)


def test_brain_workflow_health_and_metrics() -> None:
    health = client.get("/health/")
    assert health.status_code == 200

    metrics = client.get("/api/metrics/health")
    assert metrics.status_code == 200
