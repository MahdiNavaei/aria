"""Integration tests for task HITL route idempotency behavior."""

from __future__ import annotations

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from aria.api.routes.tasks import HITLResponse, submit_hitl as submit_hitl_route

from aria.api.main import app

client = TestClient(app)


def test_task_hitl_route_returns_ignored_for_non_pending(monkeypatch) -> None:  # noqa: ANN001
    async def _fake_submit_hitl_response(_task_id: str, _response: dict) -> bool:
        return False

    async def _fake_state_store():
        return None

    monkeypatch.setattr("aria.api.routes.tasks.submit_hitl_response", _fake_submit_hitl_response)
    monkeypatch.setattr("aria.api.routes.tasks._safe_state_store", _fake_state_store)

    response = client.post("/api/tasks/task-ignore/hitl", json={"action": "approve"})
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ignored"
    assert body["action"] == "approve"


def test_task_hitl_route_returns_accepted_for_pending(monkeypatch) -> None:  # noqa: ANN001
    async def _fake_submit_hitl_response(_task_id: str, _response: dict) -> bool:
        return True

    async def _fake_state_store():
        return None

    monkeypatch.setattr("aria.api.routes.tasks.submit_hitl_response", _fake_submit_hitl_response)
    monkeypatch.setattr("aria.api.routes.tasks._safe_state_store", _fake_state_store)

    response = client.post("/api/tasks/task-accept/hitl", json={"action": "reject", "reason": "no"})
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "accepted"
    assert body["action"] == "reject"


def test_task_hitl_route_surfaces_request_id_mismatch_details(monkeypatch) -> None:  # noqa: ANN001
    async def _fake_submit_hitl_response(_task_id: str, _response: dict) -> bool:
        return False

    class _FakeStore:
        async def get_session_state(self, key: str) -> dict:
            if key == "hitl:task-mismatch":
                return {
                    "status": "pending",
                    "request": {"request_id": "expected-123"},
                }
            return {}

    async def _fake_state_store():
        return _FakeStore()

    monkeypatch.setattr("aria.api.routes.tasks.submit_hitl_response", _fake_submit_hitl_response)
    monkeypatch.setattr("aria.api.routes.tasks._safe_state_store", _fake_state_store)

    response = client.post(
        "/api/tasks/task-mismatch/hitl",
        json={"action": "approve", "request_id": "incoming-999"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ignored"
    assert body["reason"] == "request_id_mismatch"
    assert body["expected_request_id"] == "expected-123"


@pytest.mark.asyncio
async def test_task_hitl_route_preserves_request_binding_conflict_status(monkeypatch) -> None:  # noqa: ANN001
    class _FakeStore:
        async def get_session_state(self, key: str) -> dict:
            if key == "hitl:task-mismatch":
                return {"status": "pending", "request": {"request_id": "expected-123"}}
            return {}

    async def _fake_state_store():
        return _FakeStore()

    monkeypatch.setattr("aria.api.routes.tasks._safe_state_store", _fake_state_store)
    with pytest.raises(HTTPException) as rejected:
        await submit_hitl_route(
            "task-mismatch",
            HITLResponse(action="approve", request_id="incoming-999"),
        )
    assert rejected.value.status_code == 409
    assert rejected.value.detail == "approval_request_binding_required"
