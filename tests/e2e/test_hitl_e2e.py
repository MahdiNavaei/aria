import asyncio

import pytest

import aria.core.brain.nodes.hitl as hitl_module
from aria.core.brain.nodes.hitl import HITLNode, submit_hitl_response
from aria.core.brain.state import HITLRequest, TaskStatus, create_initial_state
from aria.models.events import EventType


class FakeStateStore:
    def __init__(self, *, auto_response: dict | None = None) -> None:
        self.data = {}
        self.auto_response = auto_response

    async def set_session_state(self, key: str, state: dict) -> None:
        self.data[key] = state

    async def get_session_state(self, key: str):
        current = self.data.get(key)
        if current and current.get("status") == "pending" and self.auto_response is not None:
            return {"status": "responded", "response": dict(self.auto_response)}
        return current

    async def hitl_pending_add(self, session_id: str) -> None:
        _ = session_id

    async def hitl_pending_remove(self, session_id: str) -> None:
        _ = session_id


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_hitl_flow_returns_execution(
    monkeypatch: pytest.MonkeyPatch,
    docker_services,
) -> None:
    store = FakeStateStore(auto_response={"action": "approve"})

    async def fake_get_state_store():
        return store

    monkeypatch.setattr(hitl_module, "get_state_store", fake_get_state_store)

    state = create_initial_state(
        session_id="sess-1",
        user_id="user-1",
        goal="Test",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.WAITING_HUMAN
    state["hitl_request"] = HITLRequest(
        request_id="req-1",
        reason="captcha",
        context={"url": "https://example.com"},
        options=["approve", "reject"],
    )

    node = HITLNode(poll_interval=0.1)
    update = await node(state)

    assert update["task_status"] == TaskStatus.EXECUTING
    assert update["hitl_request"] is None


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_hitl_reject_flow_returns_cancelled(
    monkeypatch: pytest.MonkeyPatch,
    docker_services,
) -> None:
    store = FakeStateStore(auto_response={"action": "reject", "reason": "user rejected"})

    async def fake_get_state_store():
        return store

    monkeypatch.setattr(hitl_module, "get_state_store", fake_get_state_store)

    state = create_initial_state(
        session_id="sess-reject",
        user_id="user-1",
        goal="Test reject",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.WAITING_HUMAN
    state["hitl_request"] = HITLRequest(
        request_id="req-reject",
        reason="risk",
        context={"url": "https://example.com"},
        options=["approve", "reject"],
    )

    node = HITLNode(poll_interval=0.1)
    update = await node(state)

    assert update["task_status"] == TaskStatus.CANCELLED
    assert update["hitl_request"] is None
    assert update["error"] == "user rejected"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_hitl_timeout_expire_emits_event_and_fails(
    monkeypatch: pytest.MonkeyPatch,
    docker_services,
) -> None:
    store = FakeStateStore(auto_response=None)
    emitted: list[str] = []

    async def fake_get_state_store():
        return store

    async def _capture_emit(event_type, _payload):
        emitted.append(getattr(event_type, "value", str(event_type)))
        return "evt"

    monkeypatch.setattr(hitl_module, "get_state_store", fake_get_state_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _capture_emit)

    state = create_initial_state(
        session_id="sess-timeout",
        user_id="user-1",
        goal="Test timeout",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.WAITING_HUMAN
    state["hitl_request"] = HITLRequest(
        request_id="req-timeout",
        reason="risk",
        context={"url": "https://example.com"},
        options=["approve", "reject"],
        timeout_seconds=0,
    )

    node = HITLNode(poll_interval=0.05)
    update = await node(state)

    assert update["task_status"] == TaskStatus.FAILED
    assert update["hitl_response"]["status"] == "timeout"
    assert EventType.HITL_EXPIRED.value in emitted


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_hitl_double_click_approve_is_idempotent(
    monkeypatch: pytest.MonkeyPatch,
    docker_services,
) -> None:
    store = FakeStateStore()
    store.data["hitl:sess-double"] = {"status": "pending", "request": {"request_id": "req-double"}}

    async def fake_get_state_store():
        return store

    monkeypatch.setattr(hitl_module, "get_state_store", fake_get_state_store)

    first = await submit_hitl_response("sess-double", {"action": "approve", "request_id": "req-double"})
    second = await submit_hitl_response("sess-double", {"action": "approve", "request_id": "req-double"})

    assert first is True
    assert second is False


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_hitl_concurrency_isolation_for_five_sessions(
    monkeypatch: pytest.MonkeyPatch,
    docker_services,
) -> None:
    store = FakeStateStore(auto_response={"action": "approve"})

    async def fake_get_state_store():
        return store

    monkeypatch.setattr(hitl_module, "get_state_store", fake_get_state_store)

    async def _run(session_index: int) -> dict:
        state = create_initial_state(
            session_id=f"sess-con-{session_index}",
            user_id=f"user-{session_index}",
            goal="Concurrent HITL",
            domain="job_apply",
        )
        state["task_status"] = TaskStatus.WAITING_HUMAN
        state["hitl_request"] = HITLRequest(
            request_id=f"req-con-{session_index}",
            reason="risk",
            context={"index": session_index},
            options=["approve", "reject"],
        )
        node = HITLNode(poll_interval=0.05)
        return await node(state)

    results = await asyncio.gather(*[_run(i) for i in range(5)])
    assert len(results) == 5
    assert all(result["task_status"] == TaskStatus.EXECUTING for result in results)
