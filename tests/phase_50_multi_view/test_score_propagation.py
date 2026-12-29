from __future__ import annotations

from aria.world_model.scoring_utils import aggregate_cross_view_score, degrade_to_local_view, rank_cross_view_candidates, use_single_view_simulation


# Score Propagation category (5 tests)

def test_score_propagation_aggregate_returns_expected_keys() -> None:
    out = aggregate_cross_view_score(
        local_view_score=0.8,
        global_view_score=0.7,
        cross_view_alignment_score=0.9,
        prediction_confidence_score=0.75,
        worst_case_outcome_score=0.6,
        average_prediction_outcome_score=0.7,
    )
    assert "final_score" in out and "weights" in out and "score_fingerprint" in out


def test_score_propagation_high_alignment_increases_final_score() -> None:
    low = aggregate_cross_view_score(local_view_score=0.7, global_view_score=0.7, cross_view_alignment_score=0.2, prediction_confidence_score=0.9, worst_case_outcome_score=0.7, average_prediction_outcome_score=0.7)
    high = aggregate_cross_view_score(local_view_score=0.7, global_view_score=0.7, cross_view_alignment_score=0.9, prediction_confidence_score=0.9, worst_case_outcome_score=0.7, average_prediction_outcome_score=0.7)
    assert high["final_score"] > low["final_score"]


def test_score_propagation_low_confidence_penalizes_score() -> None:
    low_conf = aggregate_cross_view_score(local_view_score=0.8, global_view_score=0.8, cross_view_alignment_score=0.8, prediction_confidence_score=0.1, worst_case_outcome_score=0.8, average_prediction_outcome_score=0.8)
    high_conf = aggregate_cross_view_score(local_view_score=0.8, global_view_score=0.8, cross_view_alignment_score=0.8, prediction_confidence_score=0.9, worst_case_outcome_score=0.8, average_prediction_outcome_score=0.8)
    assert high_conf["final_score"] > low_conf["final_score"]


def test_score_propagation_degrade_to_local_view_fallback_applies() -> None:
    base = aggregate_cross_view_score(local_view_score=0.66, global_view_score=0.2, cross_view_alignment_score=0.1, prediction_confidence_score=0.9, worst_case_outcome_score=0.2, average_prediction_outcome_score=0.3)
    degraded = degrade_to_local_view(base, threshold=0.3, reason="cross_view_alignment_below_threshold")
    assert degraded["fallback_applied"] == "degrade_to_local_view"
    assert degraded["final_score"] == degraded["local_view_score"]


def test_score_propagation_ranker_orders_by_cross_view_score_then_stability() -> None:
    rows = [
        {"path_id": "b", "cross_view_final_score": 0.7, "cross_view_alignment_score": 0.6, "prediction_confidence_score": 0.6, "hierarchical_composite_score": 0.9},
        {"path_id": "a", "cross_view_final_score": 0.8, "cross_view_alignment_score": 0.5, "prediction_confidence_score": 0.5, "hierarchical_composite_score": 0.1},
    ]
    ranked = rank_cross_view_candidates(rows)
    assert ranked[0]["path_id"] == "a"
    sim = use_single_view_simulation({"predicted_trajectories_per_view": {"local_agent": {"future_state_vectors": []}}, "telemetry_events": []}, selected_view_id="local_agent", threshold=0.9, reason="prediction_confidence_low")
    assert sim["single_view_mode"] is True
