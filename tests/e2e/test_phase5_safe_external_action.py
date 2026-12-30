from __future__ import annotations

from uuid import uuid4

import pytest

import aria.core.hand.executor as hand_executor_module
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.hand.capability import CapabilityResult
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


class _SafeWebHand:
    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        return CapabilityResult.ok({"current_url": "https://www.linkedin.com/jobs/view/42", "ok": True})

    async def get_web_current_url(self) -> str:
        return "https://www.linkedin.com/jobs/view/42"


class _AllowingTrustGate:
    @staticmethod
    async def check_execution(capability: str, parameters: dict, context: dict) -> tuple[bool, str | None]:
        _ = capability, parameters, context
        return True, None


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_phase5_safe_external_action(skip_if_not_e2e, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: ARG001
    store = InMemoryStateStore()

    async def _fake_store():
        return store

    async def _fake_get_hand():
        return _SafeWebHand()

    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr(hand_executor_module, "get_hand", _fake_get_hand)

    executor = HandExecutor()
    executor._trust_gate = _AllowingTrustGate()  # noqa: SLF001

    call = CapabilityCall(
        capability="web.click",
        parameters={"text": "Apply"},
        context=ExecutionContext(
            trace_id=f"trace-{uuid4().hex[:8]}",
            step_id="phase5-e2e-safe",
            session_id=f"sess-{uuid4().hex[:8]}",
            metadata={
                "automation_mode": True,
                "phase2_approved": True,
                "judge_approved": True,
                "approved_domains": ["linkedin.com"],
                "domain_scope_source": "user_goal",
            },
        ),
    )

    result = await executor.execute(call)
    assert result.success is True
    assert isinstance(result.result, dict)
    assert isinstance(result.result.get("evidence_pack"), dict)
