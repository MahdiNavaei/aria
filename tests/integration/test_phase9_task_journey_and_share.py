from __future__ import annotations


def test_phase9_task_journey_and_share_contract(owner_client) -> None:
    response = owner_client.post(
        "/api/tasks/",
        json={
            "goal": "phase9 golden path",
            "domain": "job_apply",
            "auto_execute": False,
            "golden_path_journey_id": "journey-phase9-001",
        },
    )
    assert response.status_code == 200
    created = response.json()
    assert created["golden_path_journey_id"] == "journey-phase9-001"
    assert created["flag_set_version"] == "phase9-v1.0.0"
    assert created["rollout_cohort"] in {"phase9-enabled", "phase9-control"}

    task_id = created["task_id"]
    fetched = owner_client.get(f"/api/tasks/{task_id}")
    assert fetched.status_code == 200
    state = fetched.json()
    assert state["golden_path_journey_id"] == "journey-phase9-001"

    share = owner_client.get(f"/api/tasks/{task_id}/share")
    assert share.status_code == 200
    share_payload = share.json()
    assert share_payload["task_id"] == task_id
    assert share_payload["golden_path_journey_id"] == "journey-phase9-001"
    assert "share_token" in share_payload and share_payload["share_token"]
    assert "share_url" in share_payload and share_payload["share_url"].startswith("/share/")


def test_phase9_quarantine_new_runs_kill_switch(owner_client, monkeypatch) -> None:
    monkeypatch.setenv("ARIA_FLAG_PHASE9_KILL_SWITCH_QUARANTINE_NEW_RUNS", "true")
    response = owner_client.post(
        "/api/tasks/",
        json={
            "goal": "phase9 quarantine",
            "domain": "auto",
            "auto_execute": True,
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "quarantined"
    task_state = owner_client.get(f"/api/tasks/{payload['task_id']}")
    assert task_state.status_code == 200
    assert task_state.json()["quarantine_reason"] == "phase9_kill_switch_new_runs"


def test_phase9_task_share_is_bound_to_authenticated_owner(owner_client, api_principals) -> None:
    spoofed = owner_client.post(
        "/api/tasks/",
        json={
            "goal": "tenant fixture",
            "domain": "job_apply",
            "auto_execute": False,
            "user_id": "integration-other",
        },
    )
    assert spoofed.status_code == 422
    response = owner_client.post(
        "/api/tasks/", json={"goal": "tenant fixture", "domain": "job_apply", "auto_execute": False}
    )
    assert response.status_code == 200
    task_id = response.json()["task_id"]
    other = {"x-api-key": api_principals["integration-other"]}
    assert owner_client.get(f"/api/tasks/{task_id}", headers=other).status_code == 404
    assert owner_client.get(f"/api/tasks/{task_id}/share", headers=other).status_code == 404
    assert owner_client.get(f"/api/tasks/{task_id}").status_code == 200
    assert owner_client.get(f"/api/tasks/{task_id}/share").status_code == 200


def test_phase9_real_redis_owner_binding(redis_ready, api_principals, monkeypatch) -> None:
    """A real Redis-backed task must be accessible only to its authenticated owner."""
    from fastapi.testclient import TestClient

    from aria.adapters.redis import state_store as module
    from aria.api.main import app

    monkeypatch.setattr(module, "_state_store", None)
    headers = {"x-api-key": api_principals["integration-user"]}
    other = {"x-api-key": api_principals["integration-other"]}
    with TestClient(app, headers=headers) as client:
        try:
            created = client.post(
                "/api/tasks/",
                json={
                    "goal": "Redis ownership fixture",
                    "domain": "job_apply",
                    "auto_execute": False,
                },
            )
            assert created.status_code == 200
            task_id = created.json()["task_id"]
            store = module._state_store
            assert isinstance(store, module.StateStore), (
                "Redis integration must not use the in-memory fallback"
            )
            assert client.portal is not None
            state = client.portal.call(store.get_session_state, task_id)
            assert state is not None
            assert state["owner_id"] == "integration-user"
            assert client.get(f"/api/tasks/{task_id}", headers=other).status_code == 404
            assert client.get(f"/api/tasks/{task_id}/share", headers=other).status_code == 404
            assert client.get(f"/api/tasks/{task_id}").status_code == 200
            assert client.get(f"/api/tasks/{task_id}/share").status_code == 200
        finally:
            store = module._state_store
            if store is not None:
                client.portal.call(store.disconnect)
                module._state_store = None
