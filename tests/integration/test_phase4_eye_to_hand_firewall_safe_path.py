from __future__ import annotations

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.hand.capability import CapabilityResult
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


class _NeverExecuteHand:
    def __init__(self) -> None:
        self.calls = 0

    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        self.calls += 1
        return CapabilityResult.ok({"status": "ok"})


@pytest.mark.asyncio
async def test_phase4_eye_to_hand_firewall_safe_path(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()
    hand = _NeverExecuteHand()

    async def _fake_store() -> InMemoryStateStore:
        return store

    async def _fake_get_hand() -> _NeverExecuteHand:
        return hand

    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)

    executor = HandExecutor()

    blocked_call = CapabilityCall(
        capability="cursor.run_command",
        parameters={"command": "rm -rf /", "workspace_root": "D:/Projects/WorkFinder"},
        context=ExecutionContext(trace_id="t-phase4", step_id="s-phase4", session_id="sess-phase4"),
    )

    blocked = await executor.execute(blocked_call)

    assert blocked.success is False
    assert blocked.error is not None
    assert blocked.error.details is not None
    assert blocked.error.details.get("error_code") == "action_unsafe_command"
    assert hand.calls == 0

