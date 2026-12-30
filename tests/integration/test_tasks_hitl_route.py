"""Integration tests for task HITL route idempotency behavior."""

from __future__ import annotations

import asyncio

import pytest
from fastapi import HTTPException

from aria.api.routes.tasks import HITLResponse
from aria.api.routes.tasks import submit_hitl as submit_hitl_route


def test_task_hitl_route_returns_ignored_for_non_pending(
    owner_client, owner_state_store, monkeypatch
) -> None:  # noqa: ANN001
    async def _fake_submit_hitl_response(_task_id: str, _response: dict) -> bool:
        return False

    async def _fake_state_store():
        return None

    monkeypatch.setattr("aria.api.routes.tasks.submit_hitl_response", _fake_submit_hitl_response)
    monkeypatch.setattr("aria.api.routes.tasks._safe_state_store", _fake_state_store)

    asyncio.run(
        owner_state_store.set_session_state("task-ignore", {"owner_id": "integration-user"})
    )
    response = owner_client.post("/api/tasks/task-ignore/hitl", json={"action": "reject"})
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ignored"
    assert body["action"] == "reject"


def test_task_hitl_route_returns_accepted_for_pending(
    owner_client, owner_state_store, monkeypatch
) -> None:  # noqa: ANN001
    async def _fake_submit_hitl_response(_task_id: str, _response: dict) -> bool:
        return True

    async def _fake_state_store():
        return None

    monkeypatch.setattr("aria.api.routes.tasks.submit_hitl_response", _fake_submit_hitl_response)
    monkeypatch.setattr("aria.api.routes.tasks._safe_state_store", _fake_state_store)

    asyncio.run(
        owner_state_store.set_session_state("task-accept", {"owner_id": "integration-user"})
    )
    response = owner_client.post(
        "/api/tasks/task-accept/hitl", json={"action": "reject", "reason": "no"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "accepted"
    assert body["action"] == "reject"


def test_task_hitl_route_rejects_stale_request_id(
    owner_client, owner_state_store, monkeypatch
) -> None:  # noqa: ANN001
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

    asyncio.run(
        owner_state_store.set_session_state("task-mismatch", {"owner_id": "integration-user"})
    )
    response = owner_client.post(
        "/api/tasks/task-mismatch/hitl",
        json={"action": "approve", "request_id": "incoming-999"},
    )
    assert response.status_code == 409
    assert response.json()["detail"] == "approval_request_binding_required"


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


def test_task_hitl_approval_requires_exact_owner_and_request(
    owner_client, owner_state_store, api_principals, monkeypatch
):
    async def seed():
        await owner_state_store.set_session_state(
            "task-owned", {"owner_id": "integration-user", "status": "blocked"}
        )
        await owner_state_store.set_session_state(
            "hitl:task-owned", {"status": "pending", "request": {"request_id": "pending-fixture"}}
        )

    asyncio.run(seed())
    calls = []

    async def apply(task_id, response):
        calls.append((task_id, response["request_id"]))
        return True

    monkeypatch.setattr("aria.api.routes.tasks.submit_hitl_response", apply)
    path = "/api/tasks/task-owned/hitl"
    request = {"action": "approve", "request_id": "pending-fixture"}
    other = {"x-api-key": api_principals["integration-other"]}
    assert owner_client.post(path, json=request, headers=other).status_code == 404
    assert owner_client.post(path, json={"action": "approve"}).status_code == 409
    assert (
        owner_client.post(path, json={"action": "approve", "request_id": "stale"}).status_code
        == 409
    )
    assert calls == []
    answer = owner_client.post(path, json=request)
    assert answer.status_code == 200 and answer.json()["status"] == "accepted"
    assert calls == [("task-owned", "pending-fixture")]
