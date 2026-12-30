from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest

import aria.core.hand.executor as hand_executor_module
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.hand.capability import CapabilityResult
from aria.core.hand.executor import HandExecutor
from aria.core.safety import DomainAction
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


class _FakeHandNoUrlPayload:
    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        # Deliberately no url/page_url/current_url to prove source-of-truth check is used.
        return CapabilityResult.ok({"ok": True})

    async def get_web_current_url(self) -> str:
        return "https://evil.example/phishing"


class _AllowingTrustGate:
    @staticmethod
    async def check_execution(
        capability: str, parameters: dict, context: dict
    ) -> tuple[bool, str | None]:
        _ = capability, parameters, context
        return True, None


class _BlockingPolicy:
    @staticmethod
    def check(url: str, domain_context: str):  # noqa: ANN001
        _ = domain_context
        return SimpleNamespace(
            allowed=False,
            action=DomainAction.BLOCK,
            reason=f"blocked:{url}",
            domain="evil.example",
            matched_rule="*.evil.example",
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
async def test_runtime_domain_block_uses_browser_source_of_truth_even_without_url_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_hand = _FakeHandNoUrlPayload()
    shared_store = InMemoryStateStore()
    emitted_codes: list[str] = []
    emitted_reason_codes: list[str] = []

    async def _fake_get_hand() -> _FakeHandNoUrlPayload:
        return fake_hand

    async def _fake_store():
        return shared_store

    async def _capture_emit(event_type, payload):  # noqa: ANN001
        if getattr(event_type, "value", "") == "agent.error":
            emitted_codes.append(str((payload or {}).get("code") or ""))
            emitted_reason_codes.append(
                str(((payload or {}).get("context") or {}).get("reason_code") or "")
            )
        return "evt-id"

    monkeypatch.setattr(hand_executor_module, "get_hand", _fake_get_hand)
    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _capture_emit)

    executor = HandExecutor()
    executor._trust_gate = _AllowingTrustGate()  # noqa: SLF001
    executor._permission_checker = _AllowingPreflightChecker()  # noqa: SLF001
    executor._domain_guard._policy = _BlockingPolicy()  # noqa: SLF001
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

    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://www.linkedin.com/jobs"},
        context=ExecutionContext(
            trace_id=f"trace-{uuid4().hex[:8]}",
            step_id="step-1",
            session_id=f"sess-{uuid4().hex[:8]}",
            domain="job_apply",
            metadata={
                "goal_domain": "job_apply",
                "approved_domains": ["linkedin.com"],
            },
        ),
    )

    result = await executor.execute(call)

    assert result.success is False
    assert result.error is not None
    assert result.error.code == "EFFECT_OUTCOME_UNKNOWN"
    assert result.error.recoverable is False
    assert result.learning_eligible is False
    assert isinstance(result.result, dict)
    assert result.result.get("current_url") == "https://evil.example/phishing"
    assert result.result.get("safety_decision") == "block"
    assert "HAND_DOMAIN_VIOLATION" in emitted_codes
    assert "runtime_domain_blocked" in emitted_reason_codes
