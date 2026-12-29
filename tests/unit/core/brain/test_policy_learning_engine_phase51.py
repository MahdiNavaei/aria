from __future__ import annotations

import json

from aria.core.brain.policy_learning_config import PolicyLearningConfig
from aria.core.brain.policy_learning_engine import PolicyLearningEngine


def _state() -> dict:
    return {
        "user_preferences": {},
        "memory_context": {},
        "execution_history": [],
    }


def test_policy_learning_engine_preplan_disabled_returns_noop() -> None:
    engine = PolicyLearningEngine(PolicyLearningConfig(enabled=False, mode="disabled"))
    out = engine.prepare_preplan_context(state=_state(), retrieved_lessons=[])
    assert out["enabled"] is False
    assert out["reason"] == "planner_policy_learning_disabled"


def test_policy_learning_engine_preplan_teacher_lessons_adjust_weights() -> None:
    engine = PolicyLearningEngine(PolicyLearningConfig(enabled=True, mode="advisory"))
    state = _state()
    lessons = [
        {"feedback_id": "f1", "decision": "promote", "confidence": 0.9, "learning_weight": 0.95},
        {"feedback_id": "f2", "decision": "reject", "confidence": 0.8, "learning_weight": 0.2},
    ]
    out = engine.prepare_preplan_context(state=state, retrieved_lessons=lessons)
    assert out["enabled"] is True
    assert isinstance(out["adaptive_weight_overrides"], dict)
    assert out["teacher_feedback_summary"]["item_count"] >= 2
    assert out["td_update"]["update_applied"] in {True, False}


def test_policy_learning_engine_reads_qlora_runs_file(tmp_path) -> None:
    runs = [
        {"run_id": "r1", "status": "promoted", "eval_score": 0.9, "updated_at": "2026-02-24T10:00:00Z"},
        {"run_id": "r2", "status": "failed", "eval_score": 0.1, "updated_at": "2026-02-24T09:00:00Z"},
    ]
    p = tmp_path / "runs.json"
    p.write_text(json.dumps(runs), encoding="utf-8")
    engine = PolicyLearningEngine(PolicyLearningConfig(enabled=True, mode="advisory", qlora_runs_path=str(p)))
    state = _state()
    out = engine.prepare_preplan_context(state=state, retrieved_lessons=[])
    q = out["qlora_feedback_summary"]
    assert q["run_count"] == 2
    assert q["status_counts"]["promoted"] == 1
    assert q["status_counts"]["failed"] == 1


def test_policy_learning_engine_finalize_planner_cycle_produces_policy_ranked_paths() -> None:
    engine = PolicyLearningEngine(PolicyLearningConfig(enabled=True, mode="advisory"))
    pre = engine.prepare_preplan_context(
        state=_state(),
        retrieved_lessons=[{"feedback_id": "t1", "decision": "promote", "confidence": 0.8}],
    )
    adaptive = {
        "rank_report": {"top_score": 2.0, "current_score": 1.0},
        "ranked_plan_list": [
            {"candidate_id": "candidate_current", "rank": 1, "capability": "web.navigate"},
            {"candidate_id": "candidate_seq_1", "rank": 2, "capability": "web.agent"},
        ],
    }
    hierarchical = {
        "score_propagation": {"best_hierarchical_path": {"hierarchical_composite_score": 0.7}},
        "cross_view_summary": {
            "top_cross_view_final_score": 0.6,
            "top_cross_view_alignment_score": 0.9,
            "top_prediction_confidence_score": 0.7,
        },
        "cross_view_ranked_paths": [
            {
                "path_id": "p1",
                "cross_view_rank": 1,
                "semantic_success_likelihood": 0.8,
                "unified_failure_risk": 0.1,
                "cross_view_alignment_score": 0.9,
                "prediction_confidence_score": 0.7,
                "environment_effect_score": 0.6,
            }
        ],
    }
    wm = {"world_model_delta_summary": {"mean_prediction_similarity": 0.85}}
    out = engine.finalize_planner_cycle(
        state=_state(),
        plan={"goal": "x"},
        world_model_advisory=wm,
        adaptive_decision=adaptive,
        hierarchical_planning=hierarchical,
        preplan_context=pre,
    )
    assert out["simulation_feedback_summary"]["cross_view_alignment_score"] == 0.9
    assert out["policy_ranked_paths"]
    assert out["policy_recommendation"]["selected_path_id"] == "p1"


def test_policy_learning_engine_divergence_guard_can_freeze_updates() -> None:
    cfg = PolicyLearningConfig(
        enabled=True,
        mode="advisory",
        thresholds={
            "min_feedback_confidence_for_update": 0.9,
            "divergence_guard_threshold": 0.8,
            "freeze_update_if_low_confidence_and_high_divergence": True,
        },
    )
    engine = PolicyLearningEngine(cfg)
    prev = engine._default_policy_state()  # noqa: SLF001
    updated, td = engine._update_policy_weights(  # noqa: SLF001
        policy_state=prev,
        reward_score=0.2,
        feedback_confidence=0.1,
        divergence_risk=0.95,
        simulation_context={"simulation_reward_score": 0.1},
        teacher_summary={},
        qlora_summary={},
        runtime_summary={},
    )
    assert td["update_applied"] is False
    assert td["freeze_reason"] == "low_confidence_high_divergence_guard"
    assert updated["guardrails"]["freeze_update"] is True


def test_policy_learning_engine_finalize_execution_feedback_updates_state() -> None:
    engine = PolicyLearningEngine(PolicyLearningConfig(enabled=True, mode="advisory"))
    pre = engine.prepare_preplan_context(state=_state(), retrieved_lessons=[])
    planner = engine.finalize_planner_cycle(
        state=_state(),
        plan={"goal": "x"},
        world_model_advisory={"world_model_delta_summary": {"mean_prediction_similarity": 0.5}},
        adaptive_decision={},
        hierarchical_planning={},
        preplan_context=pre,
    )
    payload = {
        "semantic_success": True,
        "semantic_score": 1.0,
        "unified_failure_type": "none",
        "state_diff_report": {"effect_occurred": True},
        "simulation_divergence_summary": {"divergence_score": 0.1},
        "multi_view_prediction_summary": {"prediction_confidence_score": 0.6, "cross_view_alignment_score": 0.8},
    }
    out = engine.finalize_execution_feedback(
        state=_state(),
        capability="web.extract",
        execution_result_payload=payload,
        existing_summary=planner,
    )
    assert out["executor_feedback_summary"]["capability"] == "web.extract"
    assert isinstance(out["policy_state"]["adaptive_weight_overrides"], dict)
    assert "executor_td_update" in out


def test_policy_learning_engine_deterministic_fingerprint_same_inputs() -> None:
    engine = PolicyLearningEngine(PolicyLearningConfig(enabled=True, mode="advisory"))
    s = _state()
    pre1 = engine.prepare_preplan_context(state=s, retrieved_lessons=[])
    pre2 = engine.prepare_preplan_context(state=s, retrieved_lessons=[])
    assert pre1["policy_state"]["policy_state_fingerprint"] == pre2["policy_state"]["policy_state_fingerprint"]


def test_policy_learning_engine_safe_bias_activates_on_high_divergence() -> None:
    engine = PolicyLearningEngine(PolicyLearningConfig(enabled=True, mode="advisory"))
    pre = engine.prepare_preplan_context(state=_state(), retrieved_lessons=[])
    out = engine.finalize_planner_cycle(
        state=_state(),
        plan={"goal": "x"},
        world_model_advisory={"world_model_delta_summary": {"mean_prediction_similarity": 0.1}},
        adaptive_decision={"rank_report": {"top_score": 0.1, "current_score": 0.1}},
        hierarchical_planning={
            "cross_view_summary": {
                "top_cross_view_final_score": 0.1,
                "top_cross_view_alignment_score": 0.0,
                "top_prediction_confidence_score": 0.0,
            }
        },
        preplan_context=pre,
    )
    assert out["policy_state"]["guardrails"]["safe_bias_active"] is True
