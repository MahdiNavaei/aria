from __future__ import annotations

from fastapi.testclient import TestClient

from aria.api.main import app
from aria.core.config import get_feature_flag_manager


def test_phase9_task_journey_and_share_contract() -> None:
    client = TestClient(app)
    response = client.post(
        "/api/tasks/",
        json={
            "goal": "phase9 golden path",
            "domain": "job_apply",
            "auto_execute": False,
            "user_id": "phase9-user",
            "golden_path_journey_id": "journey-phase9-001",
        },
    )
    assert response.status_code == 200
    created = response.json()
    assert created["golden_path_journey_id"] == "journey-phase9-001"
    assert created["flag_set_version"] == "phase9-v1.0.0"
    assert created["rollout_cohort"] in {"phase9-enabled", "phase9-control"}

    task_id = created["task_id"]
    fetched = client.get(f"/api/tasks/{task_id}")
    assert fetched.status_code == 200
    state = fetched.json()
    assert state["golden_path_journey_id"] == "journey-phase9-001"

    share = client.get(f"/api/tasks/{task_id}/share")
    assert share.status_code == 200
    share_payload = share.json()
    assert share_payload["task_id"] == task_id
    assert share_payload["golden_path_journey_id"] == "journey-phase9-001"
    assert "share_token" in share_payload and share_payload["share_token"]
    assert "share_url" in share_payload and share_payload["share_url"].startswith("/share/")


def test_phase9_quarantine_new_runs_kill_switch() -> None:
    client = TestClient(app)
    manager = get_feature_flag_manager()
    manager.set_flag("PHASE9_KILL_SWITCH_QUARANTINE_NEW_RUNS", enabled=True, rollout_percent=100)
    try:
        response = client.post(
            "/api/tasks/",
            json={
                "goal": "phase9 quarantine",
                "domain": "auto",
                "auto_execute": True,
                "user_id": "phase9-quarantine-user",
            },
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "quarantined"
        task_state = client.get(f"/api/tasks/{payload['task_id']}")
        assert task_state.status_code == 200
        assert task_state.json()["quarantine_reason"] == "phase9_kill_switch_new_runs"
    finally:
        manager.set_flag("PHASE9_KILL_SWITCH_QUARANTINE_NEW_RUNS", enabled=False, rollout_percent=100)
