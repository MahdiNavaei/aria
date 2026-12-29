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


class _AllowingPreflightChecker:
    @staticmethod
    def check(call, permission_profile):  # noqa: ANN001
        _ = call, permission_profile
        return type(
            "Preflight",
            (),
            {"allowed": True, "code": None, "reason": None, "preview": None, "requires_confirmation": False},
        )()


@pytest.mark.asyncio
async def test_phase5_sandbox_block_returns_evidence(monkeypatch: pytest.MonkeyPatch) -> None:
    hand = _NoopHand()
    store = InMemoryStateStore()

    async def _fake_store():
        return store

    async def _fake_get_hand():
        return hand

    async def _noop_emit(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return "evt-id"

    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr(hand_executor_module, "get_hand", _fake_get_hand)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _noop_emit)

    executor = HandExecutor()
    executor._trust_gate = _AllowingTrustGate()  # noqa: SLF001
    executor._permission_checker = _AllowingPreflightChecker()  # noqa: SLF001

    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://evil.example.com"},
        context=ExecutionContext(
            trace_id=f"trace-{uuid4().hex[:8]}",
            step_id="step-phase5-sandbox",
            session_id=f"sess-{uuid4().hex[:8]}",
            metadata={"automation_mode": False, "phase2_approved": True},
        ),
    )

    result = await executor.execute(call)

    assert result.success is False
    assert hand.calls == 0
    assert result.error is not None
    assert result.error.code == "SANDBOX_NETWORK_VIOLATION"
    assert isinstance(result.result, dict)
    evidence = result.result.get("evidence_pack")
    assert isinstance(evidence, dict)
    assert isinstance(evidence.get("evidence_hash"), str)
