from __future__ import annotations

from uuid import uuid4

import pytest

import aria.core.hand.executor as hand_executor_module
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.hand.capability import CapabilityResult
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


class _FakeHandWithEvidence:
    def __init__(self) -> None:
        self.current = "https://www.linkedin.com/jobs/view/200"

    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        return CapabilityResult.ok(
            {
                "ok": True,
                "current_url": self.current,
                "redirect_chain": [
                    "https://www.linkedin.com/jobs",
                    self.current,
                ],
                "screenshot_ref": "after-shot-ref",
            },
        )

    async def get_web_current_url(self) -> str:
        return self.current


class _AllowingTrustGate:
    @staticmethod
    async def check_execution(
        capability: str, parameters: dict, context: dict
    ) -> tuple[bool, str | None]:
        _ = capability, parameters, context
        return True, None


class _AllowingPreflightChecker:
    @staticmethod
    def check(call, permission_profile):  # noqa: ANN001
        _ = call, permission_profile
        return type(
            "Preflight",
            (),
            {
                "allowed": True,
                "code": None,
                "reason": None,
                "preview": None,
                "requires_confirmation": False,
            },
        )()


@pytest.mark.asyncio
async def test_hand_executor_returns_evidence_pack_for_web_action(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_hand = _FakeHandWithEvidence()
    store = InMemoryStateStore()

    async def _fake_store():
        return store

    async def _fake_get_hand():
        return fake_hand

    async def _noop_emit(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return "evt-id"

    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr("aria.core.reliability.effect_ledger.get_state_store", _fake_store)
    monkeypatch.setattr(hand_executor_module, "get_hand", _fake_get_hand)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _noop_emit)

    executor = HandExecutor()
    executor._trust_gate = _AllowingTrustGate()  # noqa: SLF001
    executor._permission_checker = _AllowingPreflightChecker()  # noqa: SLF001

    call = CapabilityCall(
        capability="web.click",
        parameters={"text": "Details"},
        context=ExecutionContext(
            trace_id=f"trace-{uuid4().hex[:8]}",
            step_id="step-1",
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
        ),
    )

    result = await executor.execute(call)

    assert result.success is True
    assert isinstance(result.result, dict)
    evidence = result.result.get("evidence_pack")
    assert isinstance(evidence, dict)
    assert evidence.get("before_url") == "https://www.linkedin.com/jobs/view/200"
    assert evidence.get("after_url") == "https://www.linkedin.com/jobs/view/200"
    assert evidence.get("redirect_chain") == [
        "https://www.linkedin.com/jobs",
        "https://www.linkedin.com/jobs/view/200",
    ]
    assert isinstance(evidence.get("evidence_hash"), str)
