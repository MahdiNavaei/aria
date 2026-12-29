from __future__ import annotations

from types import SimpleNamespace

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.hand.capability import CapabilityResult
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import CapabilityCall, ExecutionConfig, ExecutionContext


class _HumanGateHand:
    def __init__(self) -> None:
        self.calls = 0

    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        self.calls += 1
        return CapabilityResult.fail(
            "Requires human approval",
            data={
                "safety_decision": "require_human",
                "error_code": "trust_low_requires_guard",
                "hitl_request": {
                    "request_id": f"request-{self.calls}",
                    "reason": "trust_low_requires_guard",
                    "context": {"step_id": "step-human", "capability": "ml.infer"},
                    "timeout_seconds": 300,
                },
            },
        )


class _AllowingTrustGate:
    @staticmethod
    async def check_execution(capability: str, parameters: dict, context: dict) -> tuple[bool, str | None]:
        _ = capability, parameters, context
        return True, None


class _FailingHand:
    def __init__(self) -> None:
        self.calls = 0

    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        self.calls += 1
        return CapabilityResult.fail(
            "deterministic_failure",
            data={"error_code": "deterministic_failure"},
        )


@pytest.mark.asyncio
async def test_require_human_results_are_not_cached_in_idempotency(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_hand = _HumanGateHand()
    shared_store = InMemoryStateStore()

    async def _fake_get_hand() -> _HumanGateHand:
        return fake_hand

    async def _fake_store() -> InMemoryStateStore:
        return shared_store

    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)
    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)

    executor = HandExecutor()
    executor._trust_gate = _AllowingTrustGate()  # noqa: SLF001
    executor._action_firewall = SimpleNamespace(  # noqa: SLF001
        evaluate=lambda **_kwargs: SimpleNamespace(
            policy=SimpleNamespace(
                decision=SimpleNamespace(value="allow"),
                reason_code="allow",
                remediation_hint="allow",
                evidence_refs=[],
                details={},
            ),
        ),
    )
    executor._sandbox_enforcer = SimpleNamespace(  # noqa: SLF001
        evaluate=lambda **_kwargs: SimpleNamespace(
            allowed=True,
            reason_code=None,
            remediation_hint="",
            details={},
        ),
    )
    executor._trust_registry = SimpleNamespace(  # noqa: SLF001
        resolve=lambda **_kwargs: SimpleNamespace(
            trust_score=1.0,
            tier="trusted",
            requires_confirmation=False,
            requires_judge=False,
            reason_code="allow",
        ),
        record_execution=lambda **_kwargs: None,
    )
    executor._safety_matrix = SimpleNamespace(  # noqa: SLF001
        evaluate=lambda **_kwargs: SimpleNamespace(
            allowed=True,
            require_human=False,
            two_phase_required=False,
            side_effect_level="read",
            reason=None,
            reason_code=None,
        ),
    )

    call = CapabilityCall(
        capability="ml.infer",
        parameters={"prompt": "hello"},
        context=ExecutionContext(trace_id="trace-human", step_id="step-human", session_id="session-human"),
        execution_config=ExecutionConfig(retry_count=0),
    )

    first = await executor.execute(call)
    second = await executor.execute(call)

    assert first.success is False
    assert second.success is False
    assert fake_hand.calls == 2
    assert isinstance(first.error.details, dict)
    assert first.error.details.get("safety_decision") == "require_human"
    assert isinstance(second.error.details, dict)
    assert second.error.details.get("safety_decision") == "require_human"


@pytest.mark.asyncio
async def test_effect_reservation_released_for_require_human_result(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_hand = _HumanGateHand()
    shared_store = InMemoryStateStore()

    async def _fake_get_hand() -> _HumanGateHand:
        return fake_hand

    async def _fake_store() -> InMemoryStateStore:
        return shared_store

    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)
    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr("aria.core.reliability.effect_ledger.get_state_store", _fake_store)

    executor = HandExecutor()
    executor._trust_gate = _AllowingTrustGate()  # noqa: SLF001
    executor._action_firewall = SimpleNamespace(  # noqa: SLF001
        evaluate=lambda **_kwargs: SimpleNamespace(
            policy=SimpleNamespace(
                decision=SimpleNamespace(value="allow"),
                reason_code="allow",
                remediation_hint="allow",
                evidence_refs=[],
                details={},
            ),
        ),
    )
    executor._sandbox_enforcer = SimpleNamespace(  # noqa: SLF001
        evaluate=lambda **_kwargs: SimpleNamespace(
            allowed=True,
            reason_code=None,
            remediation_hint="",
            details={},
        ),
    )
    executor._trust_registry = SimpleNamespace(  # noqa: SLF001
        resolve=lambda **_kwargs: SimpleNamespace(
            trust_score=1.0,
            tier="trusted",
            requires_confirmation=False,
            requires_judge=False,
            reason_code="allow",
        ),
        record_execution=lambda **_kwargs: None,
    )
    executor._safety_matrix = SimpleNamespace(  # noqa: SLF001
        evaluate=lambda **_kwargs: SimpleNamespace(
            allowed=True,
            require_human=False,
            two_phase_required=False,
            side_effect_level="write",
            reason=None,
            reason_code=None,
        ),
    )

    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://example.com"},
        context=ExecutionContext(trace_id="trace-nav", step_id="step-nav", session_id="session-nav"),
        execution_config=ExecutionConfig(retry_count=0),
    )

    first = await executor.execute(call)
    second = await executor.execute(call)

    assert first.success is False
    assert second.success is False
    # Regression: second attempt must reach Hand again (no stale effect_in_progress lock).
    assert fake_hand.calls == 2
    assert second.error is not None
    assert second.error.code != "EFFECT_ALREADY_IN_PROGRESS"


@pytest.mark.asyncio
async def test_failed_results_are_not_cached_in_idempotency(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_hand = _FailingHand()
    shared_store = InMemoryStateStore()

    async def _fake_get_hand() -> _FailingHand:
        return fake_hand

    async def _fake_store() -> InMemoryStateStore:
        return shared_store

    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)
    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)

    executor = HandExecutor()
    executor._trust_gate = _AllowingTrustGate()  # noqa: SLF001
    executor._action_firewall = SimpleNamespace(  # noqa: SLF001
        evaluate=lambda **_kwargs: SimpleNamespace(
            policy=SimpleNamespace(
                decision=SimpleNamespace(value="allow"),
                reason_code="allow",
                remediation_hint="allow",
                evidence_refs=[],
                details={},
            ),
        ),
    )
    executor._sandbox_enforcer = SimpleNamespace(  # noqa: SLF001
        evaluate=lambda **_kwargs: SimpleNamespace(
            allowed=True,
            reason_code=None,
            remediation_hint="",
            details={},
        ),
    )
    executor._trust_registry = SimpleNamespace(  # noqa: SLF001
        resolve=lambda **_kwargs: SimpleNamespace(
            trust_score=1.0,
            tier="trusted",
            requires_confirmation=False,
            requires_judge=False,
            reason_code="allow",
        ),
        record_execution=lambda **_kwargs: None,
    )
    executor._safety_matrix = SimpleNamespace(  # noqa: SLF001
        evaluate=lambda **_kwargs: SimpleNamespace(
            allowed=True,
            require_human=False,
            two_phase_required=False,
            side_effect_level="read",
            reason=None,
            reason_code=None,
        ),
    )

    call = CapabilityCall(
        capability="ml.infer",
        parameters={"prompt": "hello"},
        context=ExecutionContext(trace_id="trace-fail", step_id="step-fail", session_id="session-fail"),
        execution_config=ExecutionConfig(retry_count=0),
    )

    first = await executor.execute(call)
    second = await executor.execute(call)

    assert first.success is False
    assert second.success is False
    assert fake_hand.calls == 2
