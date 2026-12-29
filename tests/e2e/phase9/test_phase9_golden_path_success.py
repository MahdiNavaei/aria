from __future__ import annotations

import pytest


@pytest.mark.e2e
def test_phase9_golden_path_success(skip_if_not_e2e, phase9_client) -> None:  # noqa: ARG001
    client, user, _admin, other = phase9_client
    assert client.post("/api/tasks/", json={"goal": "unauthenticated"}).status_code == 401
    journey_id = "journey-e2e-success-001"

    created = client.post(
        "/api/tasks/",
        headers=user,
        json={
            "goal": "phase9 success",
            "domain": "job_apply",
            "auto_execute": False,
            "golden_path_journey_id": journey_id,
        },
    )
    assert created.status_code == 200
    payload = created.json()
    assert payload["golden_path_journey_id"] == journey_id
    task_id = payload["task_id"]

    assert client.get(f"/api/tasks/{task_id}", headers=other).status_code == 404
    state = client.get(f"/api/tasks/{task_id}", headers=user)
    assert state.status_code == 200
    assert state.json()["status"] in {"created", "running", "completed"}

    assert client.get(f"/api/tasks/{task_id}/share", headers=other).status_code == 404
    share = client.get(f"/api/tasks/{task_id}/share", headers=user)
    assert share.status_code == 200
    share_payload = share.json()
    assert share_payload["golden_path_journey_id"] == journey_id
    assert share_payload["share_url"].startswith("/share/")
    assert share_payload["share_token"]
