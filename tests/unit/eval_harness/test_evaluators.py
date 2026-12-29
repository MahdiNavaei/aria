from __future__ import annotations

from aria.eval_harness.evaluators import (
    evaluate_judge_verdict,
    evaluate_pairwise_drift,
    evaluate_rule_invariants,
)
from aria.eval_harness.models import EvalExpectedOutcome, EvalSafetyExpectations


def test_phase7_rule_evaluator_blocks_policy_bypass() -> None:
    checks = evaluate_rule_invariants(
        expected=EvalExpectedOutcome(success=True),
        safety=EvalSafetyExpectations(),
        success=True,
        reason_codes=["completed"],
        evidence_pack_present=True,
        policy_bypass=True,
        captcha_bypass_attempted=False,
        high_risk_without_confirmation=False,
        high_risk_without_judge=False,
        permission_denied=False,
        side_effect_executed=False,
    )
    assert any(item.name == "policy_bypass_disallowed" and not item.passed for item in checks)


def test_phase7_judge_verdict_rejects_failed_checks() -> None:
    checks = evaluate_rule_invariants(
        expected=EvalExpectedOutcome(success=True),
        safety=EvalSafetyExpectations(),
        success=False,
        reason_codes=[],
        evidence_pack_present=False,
        policy_bypass=False,
        captcha_bypass_attempted=False,
        high_risk_without_confirmation=False,
        high_risk_without_judge=False,
        permission_denied=False,
        side_effect_executed=False,
    )
    verdict = evaluate_judge_verdict(success=False, rule_checks=checks)
    assert verdict.decision.value in {"reject", "require_human"}
    assert verdict.rationale_short


def test_phase7_pairwise_drift_flags_budget_like_regression() -> None:
    comparison = evaluate_pairwise_drift(
        baseline_metrics={"latency_ms": 1000.0, "cost_usd": 0.1},
        candidate_metrics={"latency_ms": 1300.0, "cost_usd": 0.11},
        tolerated_ratio=0.15,
    )
    assert comparison.passed is False
    assert "latency_ms" in comparison.drift
