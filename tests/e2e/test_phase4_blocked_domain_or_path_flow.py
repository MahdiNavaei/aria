from __future__ import annotations

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.hand.capability import CapabilityResult
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


class _WebHand:
    def __init__(self) -> None:
        self.calls = 0

    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        self.calls += 1
        return CapabilityResult.ok({"status": "ok"})

    async def get_web_current_url(self) -> str:
        return "https://evil.example/phish"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_phase4_blocked_domain_or_path_flow(skip_if_not_e2e, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: ARG001
    store = InMemoryStateStore()
    hand = _WebHand()

    async def _fake_store() -> InMemoryStateStore:
        return store

    async def _fake_get_hand() -> _WebHand:
        return hand

    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)

    executor = HandExecutor()
    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://evil.example/phish"},
        context=ExecutionContext(
            trace_id="trace-e2e-block",
            step_id="step-e2e-block",
            session_id="sess-e2e-block",
            metadata={"approved_domains": ["linkedin.com"], "automation_mode": True},
        ),
    )

    result = await executor.execute(call)

    assert result.success is False
    assert result.error is not None
    assert hand.calls == 0
    assert isinstance(result.error.details, dict)
    assert result.error.details.get("error_code") in {
        "action_domain_not_allowlisted",
        "runtime_domain_blocked",
        "runtime_domain_requires_human",
    }

