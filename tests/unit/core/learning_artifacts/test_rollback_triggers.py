from __future__ import annotations

from aria.core.learning_artifacts.rollout import evaluate_rollback_triggers


def test_phase6_rollback_trigger_evaluation() -> None:
    decision = evaluate_rollback_triggers(
        {
            "error_rate": 0.5,
            "regret_rate": 0.3,
            "safety_incident_rate": 0.1,
            "latency_increase_ratio": 0.4,
            "cost_increase_ratio": 0.5,
            "eval_regression_failures": 2,
        },
    )
    assert decision.should_rollback is True
    assert "error_rate_spike" in decision.reasons
    assert "eval_regression" in decision.reasons

