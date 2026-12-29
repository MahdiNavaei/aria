"""Governance tests for non-functional guarantees."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

import aria.core.safety.safety_gate as safety_gate_module
from aria.core.safety.captcha_handler import CaptchaDetection
from aria.core.safety.domain_policy import DomainAction, DomainCheckResult
from aria.core.safety.pii_handler import PIIHandler
from aria.core.safety.rate_limiter import RateLimitResult
from aria.core.safety.risk_detector import RiskAction, RiskAssessment, RiskLevel
from aria.core.safety.safety_gate import SafetyDecision, SafetyGate
from aria.decay.quarantine import get_quarantine_manager
from aria.decay.relearning import get_relearning_gate
from aria.decay.schema import KnowledgeCategory, KnowledgeState, KnowledgeUnit
from aria.ui.contract.validator import UIContractValidator


def _skill(*, skill_id: str, state: KnowledgeState, confidence: float = 1.0) -> KnowledgeUnit:
    return KnowledgeUnit(
        knowledge_id=skill_id,
        category=KnowledgeCategory.SKILL,
        state=state,
        confidence=confidence,
    )


class _DummyDomainPolicy:
    def __init__(self, result: DomainCheckResult) -> None:
        self._result = result

    def check(self, url: str, domain_context: str = "job_apply") -> DomainCheckResult:
        _ = url, domain_context
        return self._result


class _DummyRiskDetector:
    def __init__(self, assessment: RiskAssessment) -> None:
        self._assessment = assessment

    def assess(self, capability: str, context: dict) -> RiskAssessment:
        _ = capability, context
        return self._assessment

    def record_action(self, capability: str, context: dict) -> None:
        _ = capability, context


class _DummyRateLimiter:
    def __init__(self, result: RateLimitResult) -> None:
        self._result = result

    async def check(self, user_id: str, action: str = "default") -> RateLimitResult:
        _ = user_id, action
        return self._result

    async def consume(
        self,
        user_id: str,
        action: str = "default",
        cost: int = 1,
    ) -> RateLimitResult:
        _ = user_id, action, cost
        return self._result


class _DummyCaptchaHandler:
    async def detect_captcha(self, **kwargs) -> CaptchaDetection:
        _ = kwargs
        return CaptchaDetection(
            detected=False,
            captcha_type=None,
            confidence=0.0,
            element_info=None,
            screenshot_ref=None,
        )

    async def handle_captcha(self, detection, session_id: str, context: dict) -> dict:
        _ = detection, session_id, context
        return {}


def test_forgotten_knowledge_cannot_execute() -> None:
    """GOV-01: Forgotten knowledge cannot execute automatically."""
    skill = _skill(skill_id="skill-001", state=KnowledgeState.FORGOTTEN)
    quarantine_manager = get_quarantine_manager()
    assert quarantine_manager.is_auto_executable(skill) is False


def test_quarantined_skill_cannot_auto_run() -> None:
    """GOV-02: Quarantined skills cannot auto-run but can use HITL."""
    skill = _skill(skill_id="skill-002", state=KnowledgeState.QUARANTINED, confidence=0.3)
    quarantine_manager = get_quarantine_manager()
    assert quarantine_manager.is_auto_executable(skill) is False
    assert quarantine_manager.allow_hitl_execution(skill) is True


def test_ui_cannot_override_trust() -> None:
    """GOV-03: UI cannot override trust levels."""
    validator = UIContractValidator()
    result = validator.validate_action(
        action_type="force_trust_level",
        payload={"trust_level": 0.95},
        context={"source": "ui"},
    )
    assert result.allowed is False
    assert "forbidden" in (result.reason or "").lower()


def test_ui_cannot_execute_tools() -> None:
    """GOV-04: UI cannot execute tools directly."""
    validator = UIContractValidator()
    result = validator.validate_action(
        action_type="execute_tools",
        payload={"tool": "click", "target": "submit_button"},
        context={"source": "ui"},
    )
    assert result.allowed is False


def test_relearning_never_inherits_confidence() -> None:
    """GOV-05: Re-learning must start from minimum confidence."""
    gate = get_relearning_gate()
    skill = _skill(skill_id="skill-003", state=KnowledgeState.FORGOTTEN, confidence=0.8)
    skill = gate.start_relearning(skill)
    assert skill.confidence == gate.MIN_CONFIDENCE


@pytest.mark.asyncio
async def test_policy_blocks_never_bypassed(monkeypatch: pytest.MonkeyPatch) -> None:
    """GOV-06: Policy blocks remain blocking decisions."""
    blocked = DomainCheckResult(
        allowed=False,
        action=DomainAction.BLOCK,
        reason="policy_block",
        domain="blocked.example.com",
        matched_rule="blocked.example.com",
    )
    low_risk = RiskAssessment(
        level=RiskLevel.LOW,
        action=RiskAction.ALLOW,
        reason="ok",
        capability="web.navigate",
        factors=[],
        evidence_required=False,
    )
    rate_ok = RateLimitResult(
        allowed=True,
        limit=10,
        remaining=10,
        reset_at=datetime.now(UTC),
        retry_after=None,
    )

    monkeypatch.setattr(
        safety_gate_module,
        "get_domain_policy",
        lambda: _DummyDomainPolicy(blocked),
    )
    monkeypatch.setattr(
        safety_gate_module,
        "get_risk_detector",
        lambda: _DummyRiskDetector(low_risk),
    )
    monkeypatch.setattr(
        safety_gate_module,
        "get_rate_limiter",
        lambda: _DummyRateLimiter(rate_ok),
    )
    monkeypatch.setattr(safety_gate_module, "get_captcha_handler", lambda: _DummyCaptchaHandler())
    monkeypatch.setattr(safety_gate_module, "get_pii_handler", lambda: PIIHandler())

    gate = SafetyGate()
    result = await gate.pre_check(
        capability="web.navigate",
        parameters={"url": "https://blocked.example.com"},
        context={"user_id": "u-1", "session_id": "s-1"},
    )
    assert result.decision == SafetyDecision.BLOCK
    assert result.reason == "policy_block"
