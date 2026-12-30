def test_brain_workflow_health_and_metrics(admin_client) -> None:
    health = admin_client.get("/health/")
    assert health.status_code == 200

    metrics = admin_client.get("/api/metrics/health")
    assert metrics.status_code == 200
