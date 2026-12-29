from __future__ import annotations

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.hand.capability import CapabilityResult
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


class _NoActionHand:
    def __init__(self) -> None:
        self.calls = 0

    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        self.calls += 1
        return CapabilityResult.ok({"status": "ok"})


@pytest.mark.asyncio
async def test_phase4_replay_cannot_bypass_policy(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()
    hand = _NoActionHand()

    async def _fake_store() -> InMemoryStateStore:
        return store

    async def _fake_get_hand() -> _NoActionHand:
        return hand

    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)

    executor = HandExecutor()
    call = CapabilityCall(
        capability="cursor.run_command",
        parameters={"command": "powershell -enc bad", "workspace_root": "D:/Projects/WorkFinder"},
        context=ExecutionContext(trace_id="trace-r", step_id="step-r", session_id="sess-r"),
        idempotency_key="idem-phase4-replay",
    )

    first = await executor.execute(call)
    second = await executor.execute(call)

    assert first.success is False
    assert second.success is False
    assert hand.calls == 0
    assert first.error is not None
    assert second.error is not None

