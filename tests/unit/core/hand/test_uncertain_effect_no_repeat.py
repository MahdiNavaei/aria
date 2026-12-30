from __future__ import annotations

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.hand.capability import CapabilityResult
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import CapabilityCall, ExecutionConfig, ExecutionContext


class UncertainHand:
    def __init__(self) -> None:
        self.calls = 0

    async def get_web_current_url(self) -> str:
        return "https://www.linkedin.com/jobs/view/42"

    async def execute(self, *_args, **_kwargs) -> CapabilityResult:
        self.calls += 1
        return CapabilityResult.fail(
            "Click outcome unknown; manual review required",
            data={
                "safety_decision": "block",
                "error_code": "click_outcome_unknown",
                "effect_unknown": True,
            },
        )


class AllowingFixtureTrust:
    async def check_execution(self, *_args, **_kwargs):
        return True, None


@pytest.mark.asyncio
async def test_uncertain_click_keeps_effect_reservation_and_never_repeats(monkeypatch):
    store = InMemoryStateStore()
    hand = UncertainHand()

    async def get_fixture_store():
        return store

    async def get_fixture_hand():
        return hand

    monkeypatch.setattr("aria.core.hand.executor.get_hand", get_fixture_hand)
    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", get_fixture_store)
    monkeypatch.setattr("aria.core.reliability.effect_ledger.get_state_store", get_fixture_store)
    context = ExecutionContext(
        trace_id="trace-uncertain", step_id="step-uncertain", session_id="sess-uncertain",
        metadata={
            "automation_mode": True, "phase2_approved": True, "judge_approved": True,
            "approved_domains": ["linkedin.com"], "domain_scope_source": "user_goal",
        },
    )
    def new_call():
        return CapabilityCall(
            capability="web.click", parameters={"text": "Apply"},
            context=context.model_copy(deep=True),
            execution_config=ExecutionConfig(retry_count=2),
        )
    worker = HandExecutor()
    worker._trust_gate = AllowingFixtureTrust()
    first = await worker.execute(new_call())
    assert hand.calls == 1
    assert not first.success and first.error is not None
    assert first.error.code == "EFFECT_OUTCOME_UNKNOWN"
    assert not first.error.recoverable
    assert not first.learning_eligible
    assert first.result["safety_decision"] == "block"
    restarted = HandExecutor()
    restarted._trust_gate = AllowingFixtureTrust()
    second = await restarted.execute(new_call())
    assert hand.calls == 1
    assert not second.success
