from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.brain.nodes.hitl import HITLNode, submit_hitl_response
from aria.core.brain.state import HITLRequest, TaskStatus, create_initial_state
from aria.core.hand.guards.scoped_action_approval import REVIEW_KIND, get_scoped_action_approvals
from aria.core.task_scope import task_runtime_scope
from aria.models.events import EventType


async def test_real_owned_hitl_approval_is_once_and_exact(monkeypatch):
    store = InMemoryStateStore()
    await store.set_session_state("review-scope", {"owner_id": "alice"})
    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", AsyncMock(return_value=store))
    async with task_runtime_scope("review-scope", "alice"):
        approvals = get_scoped_action_approvals()
        params = {"selector": "#view", "text": "Details"}
        context = await approvals.issue(step_id="step-1", capability="web.click",
            observed_url="https://www.example.com/jobs?id=1", parameters=params)
        state = create_initial_state(session_id="review-scope", user_id="alice", goal="Test", domain="jobs")
        state["hitl_request"] = HITLRequest(request_id="old", reason=REVIEW_KIND, context=context, timeout_seconds=10)
        node = HITLNode(poll_interval=0.01)

        async def event(event_type, payload):
            if event_type == EventType.HUMAN_ACTION_RECEIVED:
                request_id = payload["request_id"]
                assert not await submit_hitl_response("review-scope", {"action": "correct", "request_id": request_id})
                assert not await submit_hitl_response("review-scope", {"action": "approve", "request_id": request_id}, principal_id="bob")
                assert await submit_hitl_response("review-scope", {"action": "approve", "request_id": request_id})

        monkeypatch.setattr(node, "_emit_event", event)
        update = await node(state)
        assert update["task_status"] == TaskStatus.EXECUTING
        request_id = update["resume_directive"]["nonce"]
        kwargs = dict(request_id=request_id, step_id="step-1", capability="web.click",
                      observed_url="https://www.example.com/jobs?id=1", parameters=params)
        assert await approvals.ready(store, **kwargs)
        assert await approvals.ready(store, **kwargs)
        assert not await approvals.ready(store, **{**kwargs, "request_id": "old"})
        assert not await approvals.ready(store, **{**kwargs, "step_id": "other"})
        assert not await approvals.ready(store, **{**kwargs, "parameters": {"text": "changed"}})
        assert "scoped_action_consumed" not in await store.get_session_state("hitl:review-scope")
        assert not await approvals.consume(store, **{**kwargs, "request_id": "old"})
        assert not await approvals.consume(store, **{**kwargs, "step_id": "step-2"})
        assert not await approvals.consume(store, **{**kwargs, "capability": "web.fill"})
        assert not await approvals.consume(store, **{**kwargs, "parameters": {"selector": "#delete", "text": "Details"}})
        assert not await approvals.consume(store, **{**kwargs, "observed_url": "https://example.com/jobs?id=1"})
        assert not await approvals.consume(store, **{**kwargs, "observed_url": "https://www.example.com/jobs?id=2"})
        # Parameter mutation after the initial issue is detected; JSON key order is irrelevant.
        params["text"] = "Changed"
        assert not await approvals.consume(store, **kwargs)
        params["text"] = "Details"
        results = await asyncio.gather(approvals.consume(store, **kwargs), approvals.consume(store, **kwargs))
        assert sorted(results) == [False, True]
        assert not await approvals.ready(store, **kwargs)
        record = await store.get_session_state("hitl:review-scope")
        assert record["scoped_action_consumed"] == request_id
        assert not await store.consume_scoped_action_approval("review-scope", request_id, "alice", context["scoped_action_binding"])
    assert not await approvals.consume(store, **kwargs)


async def test_unissued_challenge_and_invalid_destinations_fail_closed(monkeypatch):
    store = InMemoryStateStore()
    await store.set_session_state("fake-review", {"owner_id": "alice"})
    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", AsyncMock(return_value=store))
    async with task_runtime_scope("fake-review", "alice"):
        approvals = get_scoped_action_approvals()
        for capability, url in (("web.agent", "https://example.com"), ("web.upload", "https://example.com"),
                                ("web.click", "about:blank"), ("web.click", "https://localhost"),
                                ("web.click", "example.com"), ("web.click", "https://example.com:bad")):
            with pytest.raises(ValueError):
                await approvals.issue(step_id="x", capability=capability, observed_url=url, parameters={})
        context = await approvals.issue(step_id="x", capability="web.fill", observed_url="https://example.com", parameters={"text": "A"})
        context["scoped_action_binding"]["parameters_sha256"] = "forged"
        state = create_initial_state(session_id="fake-review", user_id="alice", goal="Test", domain="jobs")
        state["hitl_request"] = HITLRequest(request_id="fake", reason=REVIEW_KIND, context=context, timeout_seconds=1)
        assert (await HITLNode()(state))["task_status"] == TaskStatus.FAILED
        assert await store.get_session_state("hitl:fake-review") is None


async def test_atomic_store_refuses_expiry_and_wrong_owner():
    from time import time

    store = InMemoryStateStore()
    await store.set_session_state("grant", {"owner_id": "alice"})
    async with task_runtime_scope("grant", "alice"):
        approvals = get_scoped_action_approvals()
        ctx = await approvals.issue(step_id="x", capability="web.select", observed_url="https://example.com", parameters={"value": "a"})
        binding = ctx["scoped_action_binding"]
        record = {"owner_id": "alice", "status": "responded", "decision_state": "approved", "expires_at": time() - 1,
                  "request": {"request_id": "r", "reason": REVIEW_KIND, "context": ctx},
                  "response": {"action": "approve", "request_id": "r"}}
        await store.set_session_state("hitl:grant", record)
        assert not await store.consume_scoped_action_approval("grant", "r", "alice", binding)
        for invalid_expiry in (float("inf"), float("nan"), "1e99", True):
            record["expires_at"] = invalid_expiry
            await store.set_session_state("hitl:grant", record)
            assert not await approvals.ready(store, request_id="r", step_id="x", capability="web.select",
                                             observed_url="https://example.com", parameters={"value": "a"})
            assert not await store.consume_scoped_action_approval("grant", "r", "alice", binding)
        record["expires_at"] = time() + 30
        await store.set_session_state("hitl:grant", record)
        assert not await store.consume_scoped_action_approval("grant", "r", "bob", binding)
        assert not await store.consume_scoped_action_approval("grant", "r", "alice", {**binding, "step_id": "forged"})
        assert await store.consume_scoped_action_approval("grant", "r", "alice", binding)
