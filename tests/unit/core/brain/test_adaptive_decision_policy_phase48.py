from __future__ import annotations

from aria.core.brain.adaptive_decision_policy import evaluate_plan_candidates
from aria.core.brain.adaptive_planning_config import AdaptivePlanningConfig


def _cfg(**kwargs) -> AdaptivePlanningConfig:
    base = {"enabled": True, "mode": "active"}
    base.update(kwargs)
    return AdaptivePlanningConfig.model_validate(base)


def test_adaptive_policy_ranks_by_weighted_signals_deterministically() -> None:
    candidates = [
        {"candidate_id": "current", "is_current": True, "capability": "web.wait", "action_sequence": [{"capability": "web.wait", "parameters": {}}]},
        {"candidate_id": "alt", "capability": "web.extract", "action_sequence": [{"capability": "web.extract", "parameters": {}}]},
    ]
    predictive = {
        "candidate_predictions": [
            {
                "candidate_id": "current",
                "semantic_success_likelihood": 0.6,
                "unified_failure_risk": 0.4,
                "structural_drift_risk": 0.3,
                "environment_effect_score": 0.2,
                "observable_effect_confidence": 0.2,
                "observable_state_diff_significance": 0.5,
            },
            {
                "candidate_id": "alt",
                "semantic_success_likelihood": 0.9,
                "unified_failure_risk": 0.1,
                "structural_drift_risk": 0.2,
                "environment_effect_score": 0.8,
                "observable_effect_confidence": 0.8,
                "observable_state_diff_significance": 0.2,
            },
        ]
    }
    report = evaluate_plan_candidates(candidates, predictive, {}, _cfg())

    assert report.enabled is True
    assert report.ranked_candidates[0].candidate_id == "alt"
    assert report.selected_action in {"simulate_alternative_path", "commit_current_step"}


def test_adaptive_policy_threshold_conflict_prefers_wait_human_then_abort() -> None:
    candidates = [{"candidate_id": "current", "is_current": True, "capability": "web.extract", "action_sequence": [{"capability": "web.extract"}]}]
    predictive_wait = {
        "candidate_predictions": [
            {
                "candidate_id": "current",
                "semantic_success_likelihood": 0.9,
                "unified_failure_risk": 0.92,
                "structural_drift_risk": 0.1,
                "environment_effect_score": 0.8,
            }
        ]
    }
    report_wait = evaluate_plan_candidates(candidates, predictive_wait, {}, _cfg())
    assert report_wait.selected_action == "wait_for_human_approval"

    predictive_abort = {
        "candidate_predictions": [
            {
                "candidate_id": "current",
                "semantic_success_likelihood": 0.9,
                "unified_failure_risk": 0.995,
                "structural_drift_risk": 0.1,
                "environment_effect_score": 0.8,
            }
        ]
    }
    report_abort = evaluate_plan_candidates(candidates, predictive_abort, {}, _cfg())
    assert report_abort.selected_action == "abort_task"


def test_adaptive_policy_uses_history_statistics_for_memory_similarity_and_risk() -> None:
    candidates = [
        {"candidate_id": "current", "is_current": True, "capability": "web.click", "action_sequence": [{"capability": "web.click"}]},
        {"candidate_id": "alt", "capability": "web.extract", "action_sequence": [{"capability": "web.extract"}]},
    ]
    predictive = {"candidate_predictions": []}
    history = {
        "transitions": [
            {"action": {"capability": "web.extract"}, "semantic_success": True},
            {"action": {"capability": "web.extract"}, "semantic_success": True},
            {"action": {"capability": "web.click"}, "semantic_success": False},
            {"action": {"capability": "web.click"}, "semantic_success": False},
        ]
    }
    report = evaluate_plan_candidates(candidates, predictive, history, _cfg())

    assert report.ranked_candidates[0].candidate_id == "alt"
    by_id = {c.candidate_id: c for c in report.ranked_candidates}
    assert by_id["alt"].memory_similarity > by_id["current"].memory_similarity
    assert by_id["current"].unified_failure_risk >= 0.5


def test_adaptive_policy_disabled_is_backward_compatible() -> None:
    report = evaluate_plan_candidates([], {}, {}, AdaptivePlanningConfig())
    assert report.enabled is False
    assert report.mode == "disabled"
    assert report.selected_action == "commit_current_step"


def test_adaptive_policy_ranking_is_reproducible() -> None:
    cfg = _cfg()
    candidates = [
        {"candidate_id": "c1", "is_current": True, "capability": "web.wait", "action_sequence": [{"capability": "web.wait"}]},
        {"candidate_id": "c2", "capability": "web.extract", "action_sequence": [{"capability": "web.extract"}]},
    ]
    predictive = {
        "candidate_predictions": [
            {"candidate_id": "c1", "semantic_success_likelihood": 0.5, "unified_failure_risk": 0.3},
            {"candidate_id": "c2", "semantic_success_likelihood": 0.7, "unified_failure_risk": 0.3},
        ]
    }
    a = evaluate_plan_candidates(candidates, predictive, {}, cfg).model_dump(mode="json")
    b = evaluate_plan_candidates(candidates, predictive, {}, cfg).model_dump(mode="json")
    assert a == b
