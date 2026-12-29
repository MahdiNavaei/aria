from __future__ import annotations

from uuid import uuid4

import pytest

import aria.core.hand.executor as hand_executor_module
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.hand.capability import CapabilityResult
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


class _NoopHand:
    def __init__(self) -> None:
        self.calls = 0

    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        self.calls += 1
        return CapabilityResult.ok({"ok": True})


class _AllowingTrustGate:
    @staticmethod
    async def check_execution(capability: str, parameters: dict, context: dict) -> tuple[bool, str | None]:
        _ = capability, parameters, context
        return True, None


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_phase5_unsafe_action_blocked_with_diagnostics(skip_if_not_e2e, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: ARG001
    store = InMemoryStateStore()
    hand = _NoopHand()

    async def _fake_store():
        return store

    async def _fake_get_hand():
        return hand

    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr(hand_executor_module, "get_hand", _fake_get_hand)

    executor = HandExecutor()
    executor._trust_gate = _AllowingTrustGate()  # noqa: SLF001

    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://evil.example.com"},
        context=ExecutionContext(
            trace_id=f"trace-{uuid4().hex[:8]}",
            step_id="phase5-e2e-unsafe",
            session_id=f"sess-{uuid4().hex[:8]}",
            metadata={"automation_mode": False, "phase2_approved": True},
        ),
    )

    result = await executor.execute(call)
    assert result.success is False
    assert hand.calls == 0
    assert result.error is not None
    assert result.error.code in {"SANDBOX_NETWORK_VIOLATION", "ACTION_DOMAIN_NOT_ALLOWLISTED"}
    assert isinstance(result.result, dict)
