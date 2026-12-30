from __future__ import annotations

import asyncio
from types import SimpleNamespace
from uuid import uuid4

import pytest

import aria.core.hand.executor as hand_executor_module
from aria.core.hand.capability import CapabilityResult
from aria.core.hand.executor import HandExecutor
from aria.core.safety import DomainAction
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


class _FakeHand:
    def __init__(self) -> None:
        self.calls = 0

    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        self.calls += 1
        await asyncio.sleep(0.2)
        return CapabilityResult.ok({"ok": True})

    async def get_web_current_url(self) -> str:
        return "https://www.linkedin.com/jobs/view/1"


class _AllowingTrustGate:
    @staticmethod
    async def check_execution(
        capability: str, parameters: dict, context: dict
    ) -> tuple[bool, str | None]:
        _ = capability, parameters, context
        return True, None


class _AllowingPolicy:
    @staticmethod
    def check(url: str, domain_context: str):  # noqa: ANN001
        _ = url, domain_context
        return SimpleNamespace(
            allowed=True,
            action=DomainAction.ALLOW,
            reason="allowed",
            domain="linkedin.com",
            matched_rule="*.linkedin.com",
        )


class _AllowingPreflightChecker:
    @staticmethod
    def check(call, permission_profile):  # noqa: ANN001
        _ = call, permission_profile
        return SimpleNamespace(
            allowed=True,
            code=None,
            reason=None,
            preview=None,
            requires_confirmation=False,
        )


@pytest.mark.asyncio
async def test_shared_idempotency_prevents_duplicate_side_effect_across_workers(
    redis_ready: bool,  # noqa: ARG001
    state_store,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_hand = _FakeHand()

    async def _fake_get_hand() -> _FakeHand:
        return fake_hand

    async def _shared_store():
        return state_store

    async def _noop_emit(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return "evt-id"

    monkeypatch.setattr(hand_executor_module, "get_hand", _fake_get_hand)
    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _shared_store)
    monkeypatch.setattr("aria.core.reliability.effect_ledger.get_state_store", _shared_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _noop_emit)

    trace = f"trace-{uuid4().hex[:8]}"
    base_context = ExecutionContext(
        trace_id=trace,
        step_id="step-1",
        attempt=1,
        session_id=f"sess-{uuid4().hex[:8]}",
        domain="job_apply",
        metadata={
            "goal_domain": "job_apply",
            "approved_domains": ["linkedin.com"],
            "domain_scope_source": "user_goal",
            "judge_approved": True,
            "automation_mode": True,
            "phase2_approved": True,
        },
    )

    def _executor() -> HandExecutor:
        inst = HandExecutor()
        inst._trust_gate = _AllowingTrustGate()  # noqa: SLF001
        inst._domain_policy = _AllowingPolicy()  # noqa: SLF001
        inst._permission_checker = _AllowingPreflightChecker()  # noqa: SLF001
        return inst

    call_1 = CapabilityCall(
        capability="web.click",
        parameters={"text": "Details"},
        context=base_context.model_copy(deep=True),
    )
    call_2 = CapabilityCall(
        capability="web.click",
        parameters={"text": "Details"},
        context=base_context.model_copy(deep=True),
    )

    worker_a = _executor()
    worker_b = _executor()
    res_a, res_b = await asyncio.gather(worker_a.execute(call_1), worker_b.execute(call_2))

    assert fake_hand.calls == 1
    assert res_a.success is True or res_b.success is True
    assert any(
        (
            (isinstance(res.result, dict) and bool(res.result.get("idempotency_cache_hit")))
            or res.status == "duplicate_prevented"
        )
        for res in (res_a, res_b)
    )

    # Simulate process restart by creating a fresh executor instance: result must still
    # come from shared idempotency record, not by re-running the side effect.
    worker_c = _executor()
    call_3 = CapabilityCall(
        capability="web.click",
        parameters={"text": "Details"},
        context=base_context.model_copy(deep=True),
    )
    res_c = await worker_c.execute(call_3)

    assert fake_hand.calls == 1
    assert isinstance(res_c.result, dict)
    assert res_c.result.get("idempotency_cache_hit") is True
