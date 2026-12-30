from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.hand.capability import CapabilityResult
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


class _FakeTrustGate:
    @staticmethod
    async def check_execution(
        capability: str, parameters: dict, context: dict
    ) -> tuple[bool, str | None]:
        _ = capability, parameters, context
        return True, None


class _FakeTrustRegistry:
    @staticmethod
    def resolve(*, tool_id: str, mcp_server: str, high_risk: bool, metadata: dict | None = None):  # noqa: ANN001
        _ = tool_id, mcp_server, high_risk, metadata
        return SimpleNamespace(
            trust_score=1.0,
            tier="high",
            requires_confirmation=False,
            requires_judge=False,
            reason_code="trust_high",
        )

    @staticmethod
    def record_execution(
        *,
        tool_id: str,
        mcp_server: str,
        success: bool,
        evidence_quality: float,
        run_id: str | None,
        step_id: str | None,
    ) -> None:
        _ = tool_id, mcp_server, success, evidence_quality, run_id, step_id
        return None


class _WebHand:
    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        return CapabilityResult.ok(
            {"status": "ok", "current_url": "https://www.linkedin.com/jobs/view/42"}
        )

    async def get_web_current_url(self) -> str:
        return "https://www.linkedin.com/jobs/view/42"


def _settings_with_artifacts_dir(path: Path) -> SimpleNamespace:
    return SimpleNamespace(learning=SimpleNamespace(artifacts_dir=str(path)))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("external_target", "capability", "high_risk"),
    [
        (None, "web.navigate", True),
        ("fixture-external-tool", "web.navigate", True),
        ("fixture-external-tool", "web.extract", False),
    ],
)
async def test_hand_executor_attaches_phase_c_producer_summaries(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    external_target: str | None,
    capability: str,
    high_risk: bool,
) -> None:
    store = InMemoryStateStore()
    hand = _WebHand()

    async def _fake_store():
        return store

    async def _fake_get_hand() -> _WebHand:
        return hand

    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr("aria.core.reliability.effect_ledger.get_state_store", _fake_store)
    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)
    monkeypatch.setattr(
        "aria.core.learning.producer_instrumentation.get_settings",
        lambda: _settings_with_artifacts_dir(tmp_path / "artifacts"),
    )

    executor = HandExecutor()
    executor._trust_gate = _FakeTrustGate()  # noqa: SLF001
    registry = _FakeTrustRegistry()
    resolved = []
    original_resolve = registry.resolve

    def capture_resolve(**kwargs):
        resolved.append(kwargs)
        return original_resolve(**kwargs)

    monkeypatch.setattr(registry, "resolve", capture_resolve)
    executor._trust_registry = registry  # noqa: SLF001

    call = CapabilityCall(
        capability=capability,
        parameters={"url": "https://www.linkedin.com/jobs"}
        if capability == "web.navigate"
        else {"selector": "main"},
        context=ExecutionContext(
            trace_id="trace-phasec",
            step_id="step-phasec",
            session_id="sess-phasec",
            domain="web",
            metadata={
                "automation_mode": True,
                "goal_domain": "job_apply",
                "approved_domains": ["linkedin.com"],
                "domain_scope_source": "user_goal",
                **({"mcp_server": external_target} if external_target else {}),
            },
        ),
    )

    result = await executor.execute(call)

    assert result.success is True
    if external_target:
        assert len(resolved) == 1
        assert resolved[0]["mcp_server"] == external_target
        assert resolved[0]["high_risk"] is high_risk
    else:
        assert not resolved
    assert result.evidence_bundle_ref is not None
    assert result.decision_context_summary is not None
    assert result.root_cause_features is not None
    assert result.producer_compliance_summary is not None
    assert result.root_cause_features.failure_type == "none"
    assert result.producer_compliance_summary.compliance_score >= 0.8
    manifest_path = (
        tmp_path
        / "artifacts"
        / "evidence"
        / result.evidence_bundle_ref.created_at.strftime("%Y-%m-%d")
        / "sess-phasec"
        / "step-phasec"
        / result.evidence_bundle_ref.evidence_bundle_id
        / "manifest.json"
    )
    assert manifest_path.exists()
