from __future__ import annotations

from uuid import uuid4

import pytest

import aria.core.hand.executor as hand_executor_module
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.config import settings as settings_module
from aria.core.hand.capability import CapabilityResult
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


class _RecordingHand:
    def __init__(self) -> None:
        self.contexts: list[dict] = []

    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters
        self.contexts.append(dict(context))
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
async def test_phase5_remote_runner_isolation_and_evidence(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()
    hand = _RecordingHand()

    async def _fake_store():
        return store

    async def _fake_get_hand():
        return hand

    original_get_settings = settings_module.get_settings

    def _fake_settings():
        settings = original_get_settings()
        settings.tooling_execution.remote_runner.enabled = True
        settings.tooling_execution.remote_runner.require_mtls = False
        settings.tooling_execution.remote_runner.allowed_runner_identities = ["local.inproc"]
        settings.tooling_execution.remote_runner.delegate_capabilities = ["web.extract"]
        settings.tooling_execution.remote_runner.endpoint = "local://phase5-test"
        # This test isolates remote-runner delegation and evidence behavior.
        settings.tooling_execution.trust.enabled = False
        return settings

    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr(hand_executor_module, "get_hand", _fake_get_hand)
    monkeypatch.setattr("aria.core.hand.remote_runner.get_settings", _fake_settings)
    monkeypatch.setattr("aria.core.hand.remote_runner._GATEWAY", None)
    monkeypatch.setattr("aria.core.hand.executor.get_settings", _fake_settings)

    executor = HandExecutor()
    executor._trust_gate = _AllowingTrustGate()  # noqa: SLF001
    executor._permission_checker = _AllowingPreflightChecker()  # noqa: SLF001

    call = CapabilityCall(
        capability="web.extract",
        parameters={"url": "https://linkedin.com/jobs", "selector": "main"},
        context=ExecutionContext(
            trace_id=f"trace-{uuid4().hex[:8]}",
            step_id="step-phase5-remote",
            session_id=f"sess-{uuid4().hex[:8]}",
            routing_decision_id="secret-routing-id",
            metadata={"phase2_approved": True, "automation_mode": False},
        ),
        confirmation_token="confirm-123",
    )

    result = await executor.execute(call)

    assert result.success is True
    assert hand.contexts, "expected hand execution context"
    assert "routing_decision_id" not in hand.contexts[0]
    assert isinstance(result.result, dict)
    remote = result.result.get("remote_runner")
    assert isinstance(remote, dict)
    assert isinstance(remote.get("remote_run_id"), str)
    evidence = result.result.get("evidence_pack")
    assert isinstance(evidence, dict)
    artifacts = evidence.get("artifacts")
    assert isinstance(artifacts, list)
    assert any(item.get("ref_type") == "remote_run" for item in artifacts if isinstance(item, dict))
