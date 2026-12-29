from __future__ import annotations

from fastapi.testclient import TestClient

from aria.api.main import app


class _HitlRouteStore:
    async def hitl_pending_count(self) -> int:
        return 2

    async def hitl_pending_latest(self, limit: int = 1) -> list[str]:  # noqa: ARG002
        return ["sess-latest"]

    async def get_session_state(self, key: str):  # noqa: ANN001
        if key == "hitl:sess-latest":
            return {
                "status": "pending",
                "request": {
                    "request_id": "req-latest",
                    "reason": "manual_review",
                },
            }
        return None


def test_hitl_routes_use_scalable_pending_index(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setattr("aria.api.main.start_hitl_timeout_worker", lambda run_mode="api": None)
    monkeypatch.setattr("aria.api.main.stop_hitl_timeout_worker", lambda: None)

    async def _fake_get_state_store() -> _HitlRouteStore:
        return _HitlRouteStore()

    monkeypatch.setattr("aria.api.routes.hitl.get_state_store", _fake_get_state_store)

    with TestClient(app) as client:
        count_response = client.get("/api/hitl/pending_count")
        latest_response = client.get("/api/hitl/latest_pending")

    assert count_response.status_code == 200
    assert count_response.json()["count"] == 2
    assert latest_response.status_code == 200
    payload = latest_response.json()["pending"]
    assert payload["request_id"] == "req-latest"
    assert payload["task_id"] == "sess-latest"
