from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from aria.api.main import app


@pytest.mark.e2e
def test_phase9_golden_path_success(skip_if_not_e2e) -> None:  # noqa: ARG001
    client = TestClient(app)
    journey_id = "journey-e2e-success-001"

    created = client.post(
        "/api/tasks/",
        json={
            "goal": "phase9 success",
            "domain": "job_apply",
            "auto_execute": False,
            "user_id": "e2e-user",
            "golden_path_journey_id": journey_id,
        },
    )
    assert created.status_code == 200
    payload = created.json()
    assert payload["golden_path_journey_id"] == journey_id
    task_id = payload["task_id"]

    state = client.get(f"/api/tasks/{task_id}")
    assert state.status_code == 200
    assert state.json()["status"] in {"created", "running", "completed"}

    share = client.get(f"/api/tasks/{task_id}/share")
    assert share.status_code == 200
    share_payload = share.json()
    assert share_payload["golden_path_journey_id"] == journey_id
    assert share_payload["share_url"].startswith("/share/")
    assert share_payload["share_token"]
