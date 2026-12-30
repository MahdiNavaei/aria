"""Tests for HITLNode."""

from __future__ import annotations

import asyncio

import pytest

from aria.core.brain.state import HITLRequest, TaskStatus, create_initial_state


class FakeStateStore:
    """Fake async Redis store for HITL testing.

    Implements the same interface as the real StateStore:
    set_session_state, get_session_state, get, set, delete.
    """

    def __init__(self):
        self._data: dict = {}
        self._hitl_pending: set[str] = set()
        self._locks: set[str] = set()

    async def get(self, key):
        return self._data.get(key)

    async def set(self, key, value, **kwargs):
        self._data[key] = value

    async def delete(self, key):
        self._data.pop(key, None)

    async def set_session_state(self, key, value, **kwargs):
        self._data[key] = value

    async def get_session_state(self, key):
        return self._data.get(key)

    async def hitl_pending_add(self, session_id: str) -> None:
        self._hitl_pending.add(session_id)

    async def hitl_pending_remove(self, session_id: str) -> None:
        self._hitl_pending.discard(session_id)

    async def acquire_lock(self, name: str, ttl: int = 30) -> bool:  # noqa: ARG002
        if name in self._locks:
            return False
        self._locks.add(name)
        return True

    async def release_lock(self, name: str) -> None:
        self._locks.discard(name)


class FakePolicyWallDomainOverrideStore:
    def __init__(self) -> None:
        self.allowed: list[str] = []
        self.blocked: list[str] = []

    def add_domain_to_allowlist(self, domain_or_url: str, **_kwargs) -> bool:  # noqa: ANN003
        value = str(domain_or_url)
        self.allowed.append(value)
        return True

    def add_domain_to_blocklist(self, domain_or_url: str, **_kwargs) -> bool:  # noqa: ANN003
        value = str(domain_or_url)
        self.blocked.append(value)
        return True


@pytest.fixture
def hitl_state():
    state = create_initial_state(
        session_id="test_hitl",
        user_id="user1",
        goal="Test HITL",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.WAITING_HUMAN
    state["hitl_request"] = HITLRequest(
        request_id="req_001",
        reason="captcha",
        context={"action": "click_submit"},
        timeout_seconds=5,
    )
    return state


@pytest.mark.asyncio
async def test_hitl_node_timeout(hitl_state, monkeypatch):
    """HITL timeout must persist expired state and emit timeout signal."""
    from aria.core.brain.nodes.hitl import HITLNode
    from aria.models.events import EventType

    store = FakeStateStore()
    emitted: list[str] = []

    async def factory():
        return store

    async def _capture_emit(event_type, _payload):
        emitted.append(getattr(event_type, "value", str(event_type)))
        return "evt-id"

    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", factory)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _capture_emit)

    hitl = HITLNode(poll_interval=0.05)
    # Short timeout
    hitl_state["hitl_request"] = HITLRequest(
        request_id="req_timeout",
        reason="captcha",
        context={},
        timeout_seconds=0,
    )

    result = await hitl(hitl_state)
    assert result.get("task_status") == TaskStatus.FAILED
    assert result.get("hitl_response", {}).get("status") == "timeout"

    hitl_key = f"hitl:{hitl_state['session_id']}"
    persisted = await store.get_session_state(hitl_key)
    assert persisted is not None
    assert persisted.get("status") == "expired"
    assert persisted.get("decision_state") == "expired"
    assert hitl_state["session_id"] not in store._hitl_pending
    assert EventType.HITL_EXPIRED.value in emitted


@pytest.mark.asyncio
async def test_hitl_node_approve_resumes_execution(hitl_state, monkeypatch):
    """Approve decision should resume graph execution deterministically."""
    from aria.core.brain.nodes.hitl import HITLNode

    store = FakeStateStore()

    async def factory():
        return store

    async def _approved(*_args, **_kwargs):
        return {"action": "approve"}

    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", factory)
    monkeypatch.setattr("aria.core.brain.nodes.hitl.HITLNode._wait_for_response", _approved)

    hitl = HITLNode()
    result = await hitl(hitl_state)

    assert result.get("task_status") == TaskStatus.EXECUTING
    assert result.get("hitl_request") is None
    assert result.get("hitl_response", {}).get("action") == "approve"
    assert result.get("hitl_response", {}).get("_hitl_reason") == "captcha"
    directive = result.get("resume_directive") or {}
    assert directive.get("target") == "executor"
    assert directive.get("nonce")
    assert "error" not in result


@pytest.mark.asyncio
async def test_hitl_node_reject_transitions_to_cancelled(hitl_state, monkeypatch):
    """Reject decision must terminate HITL path and avoid resume."""
    from aria.core.brain.nodes.hitl import HITLNode

    store = FakeStateStore()

    async def factory():
        return store

    async def _rejected(*_args, **_kwargs):
        return {"action": "reject", "reason": "dangerous action"}

    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", factory)
    monkeypatch.setattr("aria.core.brain.nodes.hitl.HITLNode._wait_for_response", _rejected)

    hitl = HITLNode()
    result = await hitl(hitl_state)

    assert result.get("task_status") == TaskStatus.CANCELLED
    assert result.get("hitl_request") is None
    assert result.get("hitl_response", {}).get("action") == "reject"
    assert result.get("error") == "dangerous action"


@pytest.mark.asyncio
async def test_hitl_node_cancel_transitions_to_cancelled(hitl_state, monkeypatch):
    """Explicit cancel action should terminate HITL path without using reject aliasing."""
    from aria.core.brain.nodes.hitl import HITLNode

    store = FakeStateStore()

    async def factory():
        return store

    async def _cancelled(*_args, **_kwargs):
        return {"action": "cancel", "reason": "user_cancelled_domain_review"}

    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", factory)
    monkeypatch.setattr("aria.core.brain.nodes.hitl.HITLNode._wait_for_response", _cancelled)

    hitl = HITLNode()
    result = await hitl(hitl_state)

    assert result.get("task_status") == TaskStatus.CANCELLED
    assert result.get("hitl_request") is None
    assert result.get("hitl_response", {}).get("action") == "cancel"
    assert result.get("error") == "user_cancelled_domain_review"


@pytest.mark.asyncio
async def test_hitl_node_approve_at_last_second_before_timeout(hitl_state, monkeypatch):
    """Approval just before timeout should still be accepted once."""
    from aria.core.brain.nodes.hitl import HITLNode, submit_hitl_response

    store = FakeStateStore()

    async def factory():
        return store

    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", factory)

    hitl_state["hitl_request"] = HITLRequest(
        request_id="req_last_second",
        reason="review",
        context={},
        timeout_seconds=1,
    )
    hitl = HITLNode(poll_interval=0.05)

    run_task = asyncio.create_task(hitl(hitl_state))
    await asyncio.sleep(0.9)
    applied = await submit_hitl_response(
        hitl_state["session_id"],
        {"action": "approve", "request_id": "req_last_second"},
    )
    result = await run_task

    assert applied is True
    assert result.get("task_status") == TaskStatus.EXECUTING
    assert result.get("hitl_response", {}).get("action") == "approve"


@pytest.mark.asyncio
async def test_submit_hitl_response_ignores_non_pending(monkeypatch):
    """Late HITL responses must be ignored once request is expired."""
    from aria.core.brain.nodes.hitl import submit_hitl_response

    store = FakeStateStore()
    store._data["hitl:s1"] = {
        "request": {"request_id": "r1"},
        "status": "expired",
        "expired_at": 123.0,
    }
    store._hitl_pending.add("s1")

    async def factory():
        return store

    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", factory)

    applied = await submit_hitl_response("s1", {"action": "approve"})

    persisted = await store.get_session_state("hitl:s1")
    assert persisted is not None
    assert applied is False
    assert persisted.get("status") == "expired"
    assert "response" not in persisted
    assert "s1" in store._hitl_pending


@pytest.mark.asyncio
async def test_submit_hitl_response_idempotent_on_double_click(monkeypatch):
    """Only first pending response should apply; second click must be ignored."""
    from aria.core.brain.nodes.hitl import submit_hitl_response

    store = FakeStateStore()
    store._data["hitl:s2"] = {
        "request": {"request_id": "r2"},
        "status": "pending",
    }
    store._hitl_pending.add("s2")

    async def factory():
        return store

    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", factory)

    first = await submit_hitl_response("s2", {"action": "approve", "request_id": "r2"})
    second = await submit_hitl_response("s2", {"action": "approve", "request_id": "r2"})

    persisted = await store.get_session_state("hitl:s2")
    assert persisted is not None
    assert first is True
    assert second is False
    assert persisted.get("status") == "responded"
    assert persisted.get("decision_state") == "approved"
    assert persisted.get("response", {}).get("action") == "approve"
    assert "s2" not in store._hitl_pending


@pytest.mark.asyncio
async def test_submit_hitl_response_rejects_request_id_mismatch(monkeypatch):
    """Response must be rejected when request_id does not match pending HITL request."""
    from aria.core.brain.nodes.hitl import submit_hitl_response

    store = FakeStateStore()
    store._data["hitl:s3"] = {
        "request": {"request_id": "r3"},
        "status": "pending",
        "decision_state": "waiting",
    }
    store._hitl_pending.add("s3")

    async def factory():
        return store

    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", factory)

    applied = await submit_hitl_response("s3", {"action": "approve", "request_id": "wrong"})

    persisted = await store.get_session_state("hitl:s3")
    assert applied is False
    assert persisted is not None
    assert persisted.get("status") == "pending"
    assert "response" not in persisted


@pytest.mark.asyncio
async def test_submit_hitl_response_race_only_one_wins(monkeypatch):
    """Concurrent approve/reject writes must resolve to exactly one applied response."""
    from aria.core.brain.nodes.hitl import submit_hitl_response

    store = FakeStateStore()
    store._data["hitl:s4"] = {
        "request": {"request_id": "r4"},
        "status": "pending",
        "decision_state": "waiting",
    }
    store._hitl_pending.add("s4")

    async def factory():
        return store

    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", factory)

    approve_task = asyncio.create_task(
        submit_hitl_response("s4", {"action": "approve", "request_id": "r4"}),
    )
    reject_task = asyncio.create_task(
        submit_hitl_response("s4", {"action": "reject", "request_id": "r4"}),
    )
    approve_ok, reject_ok = await asyncio.gather(approve_task, reject_task)

    persisted = await store.get_session_state("hitl:s4")
    assert persisted is not None
    assert sorted([approve_ok, reject_ok]) == [False, True]
    assert persisted.get("status") == "responded"
    assert persisted.get("decision_state") in {"approved", "rejected"}


@pytest.mark.asyncio
async def test_submit_hitl_response_policy_domain_approve_adds_runtime_allowlist(monkeypatch):
    from aria.core.brain.nodes.hitl import submit_hitl_response

    store = FakeStateStore()
    store._data["hitl:s5"] = {
        "request": {
            "request_id": "r5",
            "reason": "policy_wall_domain_not_allowlisted",
            "context": {
                "policy_wall_decision_kind": "domain_allowlist_review",
                "domain": "digikala.com",
            },
        },
        "status": "pending",
        "decision_state": "waiting",
    }
    fake_policy_store = FakePolicyWallDomainOverrideStore()

    async def factory():
        return store

    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", factory)
    monkeypatch.setattr(
        "aria.core.brain.nodes.hitl.get_policy_wall_domain_override_store",
        lambda: fake_policy_store,
    )

    applied = await submit_hitl_response(
        "s5",
        {
            "action": "approve",
            "request_id": "r5",
            "policy_wall_domain_action": "add_to_allowlist",
            "domain": "digikala.com",
        },
    )
    assert applied is True
    assert fake_policy_store.allowed == ["digikala.com"]
    assert fake_policy_store.blocked == []


@pytest.mark.asyncio
async def test_submit_hitl_response_policy_domain_block_or_cancel(monkeypatch):
    from aria.core.brain.nodes.hitl import submit_hitl_response

    fake_policy_store = FakePolicyWallDomainOverrideStore()

    async def _run_case(session_id: str, request_id: str, action_flag: str) -> bool:
        store = FakeStateStore()
        store._data[f"hitl:{session_id}"] = {
            "request": {
                "request_id": request_id,
                "reason": "policy_wall_domain_not_allowlisted",
                "context": {
                    "policy_wall_decision_kind": "domain_allowlist_review",
                    "domain": "example.net",
                },
            },
            "status": "pending",
            "decision_state": "waiting",
        }

        async def factory():
            return store

        monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", factory)
        monkeypatch.setattr(
            "aria.core.brain.nodes.hitl.get_policy_wall_domain_override_store",
            lambda: fake_policy_store,
        )
        return await submit_hitl_response(
            session_id,
            {
                "action": "reject",
                "request_id": request_id,
                "policy_wall_domain_action": action_flag,
                "domain": "example.net",
            },
        )

    applied_block = await _run_case("s6", "r6", "block")
    applied_cancel = await _run_case("s7", "r7", "cancel")
    assert applied_block is True
    assert applied_cancel is True
    assert fake_policy_store.blocked == ["example.net"]
    assert fake_policy_store.allowed == []


@pytest.mark.asyncio
async def test_submit_hitl_response_policy_domain_explicit_cancel_action(monkeypatch):
    from aria.core.brain.nodes.hitl import submit_hitl_response

    store = FakeStateStore()
    store._data["hitl:s8"] = {
        "request": {
            "request_id": "r8",
            "reason": "policy_wall_domain_not_allowlisted",
            "context": {
                "policy_wall_decision_kind": "domain_allowlist_review",
                "domain": "example.org",
            },
        },
        "status": "pending",
        "decision_state": "waiting",
    }
    fake_policy_store = FakePolicyWallDomainOverrideStore()

    async def factory():
        return store

    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", factory)
    monkeypatch.setattr(
        "aria.core.brain.nodes.hitl.get_policy_wall_domain_override_store",
        lambda: fake_policy_store,
    )

    applied = await submit_hitl_response(
        "s8",
        {
            "action": "cancel",
            "request_id": "r8",
            "policy_wall_domain_action": "cancel",
            "domain": "example.org",
        },
    )
    assert applied is True
    persisted = store._data["hitl:s8"]
    assert persisted.get("decision_state") == "cancelled"
    assert fake_policy_store.blocked == []
    assert fake_policy_store.allowed == []


@pytest.mark.asyncio
async def test_submit_hitl_response_policy_domain_defaults_approve_to_allowlist(monkeypatch):
    from aria.core.brain.nodes.hitl import submit_hitl_response

    store = FakeStateStore()
    store._data["hitl:s9"] = {
        "request": {
            "request_id": "r9",
            "reason": "policy_wall_domain_not_allowlisted",
            "context": {
                "policy_wall_decision_kind": "domain_allowlist_review",
                "domain": "digikala.com",
            },
        },
        "status": "pending",
        "decision_state": "waiting",
    }
    fake_policy_store = FakePolicyWallDomainOverrideStore()

    async def factory():
        return store

    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", factory)
    monkeypatch.setattr(
        "aria.core.brain.nodes.hitl.get_policy_wall_domain_override_store",
        lambda: fake_policy_store,
    )

    applied = await submit_hitl_response(
        "s9",
        {
            "action": "approve",
            "request_id": "r9",
        },
    )
    assert applied is True
    assert fake_policy_store.allowed == ["digikala.com"]
    assert fake_policy_store.blocked == []


@pytest.mark.asyncio
async def test_submit_hitl_response_policy_domain_defaults_reject_to_block(monkeypatch):
    from aria.core.brain.nodes.hitl import submit_hitl_response

    store = FakeStateStore()
    store._data["hitl:s10"] = {
        "request": {
            "request_id": "r10",
            "reason": "policy_wall_domain_not_allowlisted",
            "context": {
                "policy_wall_decision_kind": "domain_allowlist_review",
                "domain": "example.net",
            },
        },
        "status": "pending",
        "decision_state": "waiting",
    }
    fake_policy_store = FakePolicyWallDomainOverrideStore()

    async def factory():
        return store

    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", factory)
    monkeypatch.setattr(
        "aria.core.brain.nodes.hitl.get_policy_wall_domain_override_store",
        lambda: fake_policy_store,
    )

    applied = await submit_hitl_response(
        "s10",
        {
            "action": "reject",
            "request_id": "r10",
        },
    )
    assert applied is True
    assert fake_policy_store.blocked == ["example.net"]
    assert fake_policy_store.allowed == []


@pytest.mark.asyncio
async def test_domain_hitl_binds_pending_host_and_owner(monkeypatch, tmp_path):
    from aria.core.brain.nodes.hitl import submit_hitl_response
    from aria.core.policy_wall import domain_override_store as domains

    base = domains.PolicyWallDomainOverrideStore(tmp_path / "domain_overrides.json")
    monkeypatch.setattr(domains, "_STORE", base)
    store = FakeStateStore()
    store._data["task-owned"] = {"owner_id": "alice"}
    store._data["hitl:task-owned"] = {
        "request": {"request_id": "review-1", "context": {
            "policy_wall_decision_kind": "domain_allowlist_review", "domain": "approved.example",
            "runtime_url": "https://approved.example/job",
        }}, "status": "pending", "decision_state": "waiting",
    }

    async def factory():
        return store

    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", factory)
    valid = {"action": "approve", "request_id": "review-1"}
    assert not await submit_hitl_response("task-owned", valid)
    assert not await submit_hitl_response("task-owned", valid, principal_id="bob")
    assert not await submit_hitl_response("task-owned", {**valid, "domain": "wrong.example"}, principal_id="alice")
    assert not await submit_hitl_response("task-owned", {**valid, "policy_wall_domain_action": "block"}, principal_id="alice")
    assert not await submit_hitl_response("task-owned", {**valid, "request_id": "wrong"}, principal_id="alice")
    assert store._data["hitl:task-owned"]["status"] == "pending"
    assert await submit_hitl_response("task-owned", valid, principal_id="alice")
    assert domains.get_policy_wall_domain_override_store(principal_id="alice").snapshot().allow_domains == ["approved.example"]
    assert domains.get_policy_wall_domain_override_store(principal_id="bob").snapshot().allow_domains == []
    assert base.snapshot().allow_domains == []


async def test_owned_generic_hitl_rejects_wrong_owner_and_sanitizes_binding(monkeypatch):
    from unittest.mock import AsyncMock

    from aria.adapters.redis.state_store import InMemoryStateStore
    from aria.core.brain.nodes.hitl import submit_hitl_response

    store = InMemoryStateStore()
    await store.set_session_state("owned-generic", {"owner_id": "alice"})
    await store.set_session_state("hitl:owned-generic", {
        "owner_id": "alice", "status": "pending", "decision_state": "waiting",
        "request": {"request_id": "unique-request", "reason": "review", "context": {
            "step_id": "real-step", "capability": "web.click",
        }},
    })
    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", AsyncMock(return_value=store))
    response = {"action": "approve", "request_id": "unique-request", "_hitl_step_id": "forged-step",
                "_hitl_capability": "web.upload", "_hitl_reason": "forged-reason", "_hitl_nonce": "forged-nonce",
                "phase2_approved": True, "principal_id": "alice", "step_id": "evil-step", "fencing_token": 9999}
    assert not await submit_hitl_response("owned-generic", response)
    assert not await submit_hitl_response("owned-generic", response, principal_id="bob")
    assert not await submit_hitl_response("owned-generic", {**response, "request_id": "stale"}, principal_id="alice")
    assert await submit_hitl_response("owned-generic", response, principal_id="alice")
    persisted = await store.get_session_state("hitl:owned-generic")
    assert persisted["response"] == {"action": "approve", "request_id": "unique-request", "_hitl_reason": "review",
                                     "_hitl_step_id": "real-step", "_hitl_capability": "web.click"}
    assert not await submit_hitl_response("owned-generic", response, principal_id="alice")


async def test_scoped_hitl_publishes_unique_persisted_request_before_response(monkeypatch):
    from unittest.mock import AsyncMock

    from aria.adapters.redis.state_store import InMemoryStateStore
    from aria.core.brain.nodes.hitl import HITLNode, submit_hitl_response
    from aria.core.task_scope import task_runtime_scope
    from aria.models.events import EventType

    store = InMemoryStateStore()
    await store.set_session_state("live-review", {"owner_id": "alice"})
    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", AsyncMock(return_value=store))
    issued = []
    node = HITLNode(poll_interval=0.01)

    async def on_event(event_type, payload):
        if event_type == EventType.HUMAN_ACTION_RECEIVED:
            record = await store.get_session_state("hitl:live-review")
            assert record["owner_id"] == "alice" and record["request"] == payload
            issued.append(payload["request_id"])
            assert payload["request_id"] != "old-deterministic-id"
            assert not await submit_hitl_response("live-review", {"action": "approve", "request_id": "old-deterministic-id"})
            assert await submit_hitl_response("live-review", {"action": "approve", "request_id": payload["request_id"],
                "_hitl_step_id": "fake", "_hitl_nonce": "fake"})

    monkeypatch.setattr(node, "_emit_event", on_event)
    async with task_runtime_scope("live-review", "alice"):
        for _ in range(2):
            state = create_initial_state(session_id="live-review", user_id="alice", goal="Test", domain="jobs")
            state["hitl_request"] = HITLRequest(request_id="old-deterministic-id", reason="review",
                context={"step_id": "actual-step", "capability": "web.click"}, timeout_seconds=3)
            update = await node(state)
            assert update["task_status"] == TaskStatus.EXECUTING
            assert update["hitl_response"]["_hitl_step_id"] == "actual-step"
            assert update["resume_directive"]["nonce"] == issued[-1]
        assert len(set(issued)) == 2


async def test_scoped_hitl_poll_cannot_resume_replacement_request(monkeypatch):
    from unittest.mock import AsyncMock

    from aria.adapters.redis.state_store import InMemoryStateStore
    from aria.core.brain.nodes.hitl import HITLNode
    from aria.core.task_scope import task_runtime_scope

    store = InMemoryStateStore()
    await store.set_session_state("hitl:owned-poll", {"owner_id": "alice", "status": "responded",
        "decision_state": "approved", "request": {"request_id": "new"},
        "response": {"action": "approve", "request_id": "new"}})
    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", AsyncMock(return_value=store))
    async with task_runtime_scope("owned-poll", "alice"):
        assert await HITLNode(poll_interval=0.01)._wait_for_response("owned-poll", "old", 1) is None
