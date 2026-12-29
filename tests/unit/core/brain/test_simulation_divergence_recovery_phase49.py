from __future__ import annotations

from aria.core.brain.hierarchical_planning_config import HierarchicalPlanningConfig
from aria.core.brain.simulation_divergence_recovery import (
    decide_recovery_strategy,
    evaluate_simulation_divergence,
    update_incremental_world_model_loop,
)


def test_divergence_evaluator_detects_confident_mismatch() -> None:
    report = evaluate_simulation_divergence(
        predicted_trajectory_scores=[
            {
                "path_id": "p1",
                "hierarchical_rank": 1,
                "semantic_success_likelihood": 0.95,
                "unified_failure_risk": 0.05,
                "environment_effect_score": 0.9,
                "structural_drift_risk": 0.1,
            }
        ],
        semantic_success=False,
        unified_failure_type="external_block",
        state_diff_report={"effect_occurred": False, "significance_score": 0.8},
        world_model_delta_summary={"mean_prediction_similarity": 0.9},
        hierarchical_planning_summary={"mode": "active", "score_propagation": {"best_hierarchical_path": {"path_id": "p1"}}},
    )
    assert report["prediction_valid"] is True
    assert report["divergence_score"] > 0.5
    assert report["divergence_severity"] in {"medium", "high", "critical"}


def test_recovery_strategy_thresholds_and_invalid_prediction_fallback() -> None:
    cfg = HierarchicalPlanningConfig.model_validate(
        {
            "enabled": True,
            "mode": "active",
            "enable_executor_divergence_recovery": True,
            "recovery_enforcement_mode": "active",
            "recovery_thresholds": {
                "retry_with_alternative_divergence": 0.4,
                "replan_divergence": 0.6,
                "wait_human_divergence": 0.8,
                "abort_divergence": 0.95,
            },
        }
    )
    invalid = decide_recovery_strategy(
        divergence_report={"prediction_valid": False, "divergence_score": 0.7, "prediction_confidence": 0.1},
        config=cfg,
        automation_mode=True,
        has_alternative_path=True,
    )
    assert invalid["selected_recovery_action"] == "replan"

    high = decide_recovery_strategy(
        divergence_report={"prediction_valid": True, "divergence_score": 0.82, "prediction_confidence": 0.9},
        config=cfg,
        automation_mode=False,
        has_alternative_path=True,
    )
    assert high["selected_recovery_action"] == "wait_for_human_approval"

    abort = decide_recovery_strategy(
        divergence_report={"prediction_valid": True, "divergence_score": 0.99, "prediction_confidence": 0.9},
        config=cfg,
        automation_mode=True,
        has_alternative_path=True,
    )
    assert abort["selected_recovery_action"] == "abort_task"


def test_incremental_world_model_loop_updates_streak_and_means() -> None:
    s1 = update_incremental_world_model_loop(
        None,
        world_model_delta_summary={"transition_count": 5, "mean_prediction_similarity": 0.7, "recent_prediction_similarity": 0.8},
        divergence_report={"divergence_score": 0.2},
    )
    s2 = update_incremental_world_model_loop(
        s1,
        world_model_delta_summary={"transition_count": 6, "mean_prediction_similarity": 0.6, "recent_prediction_similarity": 0.5},
        divergence_report={"divergence_score": 0.6},
    )
    assert s1["update_count"] == 1
    assert s2["update_count"] == 2
    assert s2["last_transition_count"] == 6
    assert s2["divergence_streak"] == 1
    assert s2["mean_divergence"] > s1["mean_divergence"]

