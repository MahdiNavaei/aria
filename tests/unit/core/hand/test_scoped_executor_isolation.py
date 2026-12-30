"""Regression tests at the actual executor cache boundary."""
from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import (
    CapabilityCall,
    ExecutionConfig,
    ExecutionContext,
    ExecutionResult,
)
from aria.core.task_scope import current_task_scope, task_runtime_scope


def _call(session: str, *, key: str = "same-client-key", text: str = "same", step: str = "same-step") -> CapabilityCall:
    return CapabilityCall(
        capability="web.extract", parameters={"text": text}, idempotency_key=key,
        context=ExecutionContext(session_id=session, step_id=step, trace_id="same-trace",
                                 metadata={"tenant_id": "forged-owner", "phase2_approved": True}),
        execution_config=ExecutionConfig(retry_count=0), confirmation_token="forged-token",
    )


async def test_real_shared_idempotency_cannot_return_other_scope_result(monkeypatch):
    store = InMemoryStateStore()
    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", AsyncMock(return_value=store))
    monkeypatch.setattr("aria.core.hand.executor.emit_hand_execution_shadow", lambda **kw: None)
    observed = []

    async def perform(call, *, idempotency_key):
        scope = current_task_scope()
        observed.append((scope.user_id if scope else "cli", call.parameters["text"], idempotency_key))
        result = ExecutionResult(call_id=call.call_id, success=True, status="completed",
                                 result={"private_result": observed[-1][:2]})
        result.mark_completed(success=True)
        return result

    def make_executor():
        executor = HandExecutor()
        monkeypatch.setattr(executor, "_execute_with_retries", perform)
        monkeypatch.setattr(executor, "_emit_completed", AsyncMock())
        monkeypatch.setattr(executor, "_attach_producer_instrumentation", lambda call, result: result)
        return executor

    # Force the same attacker-controlled idempotency key and same other inputs.
    async def run(owner, session):
        async with task_runtime_scope(session, owner):
            executor = make_executor()
            call = _call(session)
            result = await executor.execute(call)
            assert result.success and result.result["private_result"][0] == owner
            again = await executor.execute(call)
            assert again.result["private_result"][0] == owner
            assert again.result["idempotency_cache_hit"] is True
            changed = await executor.execute(_call(session, text="changed"))
            assert changed.result["private_result"][1] == "changed"
            changed_step = await executor.execute(_call(session, step="different-step"))
            assert changed_step.success
            assert not (await executor.execute(_call("foreign-session"))).success
            assert executor._tenant_id(call, {"user_id": "forged-owner"}) != "forged-owner"
            assert executor._is_phase2_approved(call) is False
            return executor, executor._execution_idempotency_key(call), executor._tenant_id(call, {})

    a, b = await asyncio.gather(run("alice", "session-a"), run("bob", "session-b"))
    assert a[1] != b[1] and a[2] != b[2]
    assert len(observed) == 6
    # Fresh executor within a subsequent scope cannot reuse retained Alice's cache.
    async with task_runtime_scope("session-a", "alice"):
        assert not (await a[0].execute(_call("session-a"))).success
        fresh = make_executor()
        result = await fresh.execute(_call("session-a"))
        assert result.success and result.result["private_result"][0] == "alice"
        assert result.result["idempotency_cache_hit"] is True
        assert len(observed) == 6
    async with task_runtime_scope("session-a", "bob"):
        # Even a session identifier reused by a different principal is distinct.
        fresh = make_executor()
        result = await fresh.execute(_call("session-a"))
        assert result.success and result.result["private_result"][0] == "bob"
        assert len(observed) == 7
    assert not (await a[0].execute(_call("session-a"))).success
    cli = make_executor()
    cli_result = await cli.execute(_call("session-a", key=a[1]))
    assert cli_result.success and cli_result.result["private_result"][0] == "cli"
    assert len(observed) == 8
    assert observed[-1][2] != a[1]


async def test_scoped_side_effect_cannot_enable_legacy_retry_or_confirmation():
    async with task_runtime_scope("scope-retry", "alice"):
        executor = HandExecutor()
        call = CapabilityCall(capability="web.fill", parameters={"selector": "Name", "value": "text"},
                              context=ExecutionContext(session_id="scope-retry", metadata={
                                  "allow_side_effect_retry": True, "phase2_approved": True,
                                  "allow_single_phase_submit": True, "judge_approved": True,
                              }), execution_config=ExecutionConfig(retry_count=4), confirmation_token="forged")
        assert executor._resolve_retry_attempts(call) == 1
        assert not executor._is_phase2_approved(call)
        assert not executor._has_confirmation_signal(call, call.context.metadata)
