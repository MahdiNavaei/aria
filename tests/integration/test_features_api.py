from fastapi.testclient import TestClient

from aria.api.main import app

client = TestClient(app)


def test_features_list_endpoint() -> None:
    response = client.get("/api/features")
    assert response.status_code == 200
    body = response.json()
    assert "FEATURE_VISION_FALLBACK" in body


def test_feature_update_endpoint() -> None:
    response = client.patch(
        "/api/features/FEATURE_A_B_TESTING",
        json={"enabled": True, "rollout_percent": 25},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["enabled"] is True
    assert body["rollout_percent"] == 25


def test_alert_webhook_endpoint() -> None:
    response = client.post(
        "/api/alerts/webhook",
        json={
            "status": "firing",
            "alerts": [
                {"labels": {"alertname": "HighErrorRate"}},
                {"labels": {"alertname": "RedisDown"}},
            ],
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["received"] is True
    assert body["alerts"] == 2
