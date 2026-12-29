from __future__ import annotations

from contextlib import asynccontextmanager

import pytest

import aria.core.hand.executor as hand_executor_module
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.hand.capability import CapabilityResult
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import CapabilityCall, ExecutionConfig, ExecutionContext


class _FakeHand:
    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        return CapabilityResult.ok({"status": "ok"})


class _AllowTrustGate:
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


class _RecordingReliabilityGuard:
    def __init__(self) -> None:
        self.called = False
        self.parameters = None
        self.scope = None

    async def initialize(self) -> bool:
        return True

    @asynccontextmanager
    async def reliable_action(self, *_args, **kwargs):  # noqa: ANN002, ANN003
        self.called = True
        self.parameters = kwargs.get("parameters")
        self.scope = kwargs.get("scope")
        yield {"success": True}


@pytest.mark.asyncio
async def test_desktop_stabilization_guard_is_invoked(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()
    fake_hand = _FakeHand()
    reliability = _RecordingReliabilityGuard()

    async def _fake_store():
        return store

    async def _fake_get_hand():
        return fake_hand

    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr(hand_executor_module, "get_hand", _fake_get_hand)
    monkeypatch.setattr(
        hand_executor_module,
        "is_feature_enabled",
        lambda flag: flag == "FEATURE_WINDOWS_RELIABILITY_GUARD",
    )
    async def _noop_emit(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return "evt-id"

    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _noop_emit)

    executor = HandExecutor()
    executor._trust_gate = _AllowTrustGate()  # noqa: SLF001
    executor._permission_checker = _AllowingPreflightChecker()  # noqa: SLF001
    executor._reliability_guard = reliability  # noqa: SLF001

    call = CapabilityCall(
        capability="desktop.window.maximize",
        parameters={
            "window_pid": 1234,
        },
        context=ExecutionContext(
            trace_id="t-1",
            step_id="s-1",
            session_id="sess-1",
            metadata={"automation_mode": True},
        ),
        execution_config=ExecutionConfig(windows_reliability_enabled=True),
    )

    result = await executor.execute(call)
    assert result.success is True
    assert reliability.called is True
    assert reliability.parameters == {"window_pid": 1234}
    assert reliability.scope == {"window_pid": 1234}
