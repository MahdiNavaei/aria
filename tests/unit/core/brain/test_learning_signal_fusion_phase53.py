from __future__ import annotations

from aria.core.brain.learning_driven_planner_config import load_learning_driven_planner_phase53_config
from aria.core.brain.learning_driven_planner_phase53 import LearningDrivenPlannerPhase53Engine
from aria.core.brain.learning_signal_fusion_phase53 import LearningSignalFusionPhase53Engine
from aria.core.brain.state import Plan, Step, create_initial_state


def _plan() -> Plan:
    return Plan(
        plan_id="p53",
        goal="Extract offers",
        steps=[
            Step(step_id="s1", action="Nav", capability="web.navigate", parameters={"url": "https://example.com"}),
            Step(step_id="s2", action="Agent", capability="web.agent", parameters={"instruction": "find sellers"}),
        ],
    )


def _state() -> dict:
    state = create_initial_state("sess-p53-fuse", "user-p53-fuse", "Extract offers", "job_apply", automation_mode=True)
    state["memory_context"] = {
        "retrieved_lessons": [
            {"lesson_id": "l1", "error_signature": "seller_area_not_found", "first_actions_fingerprint": "x1", "lesson": "try click sellers"},
            {"lesson_id": "l2", "error_signature": "empty_offers", "first_actions_fingerprint": "x2", "lesson": "scroll more"},
        ],
        "retrieved_lessons_counts": {"file": 2, "redis": 0, "qdrant": 0},
    }
    return state


def _planner_inputs() -> tuple[dict, Plan, dict, dict, dict, dict, dict]:
    state = _state()
    plan = _plan()
    world = {
        "world_model_delta_summary": {"transition_count": 4, "mean_prediction_similarity": 0.85, "update_fingerprint": "wm1"},
        "predicted_trajectory_scores": [
            {"score": 0.83, "semantic_success_likelihood": 0.91, "failure_risk": 0.12},
        ],
    }
    adaptive = {
        "ranked_plan_list": [{"plan_id": "p53", "score": 0.8}, {"plan_id": "p53_alt", "score": 0.7}],
        "rank_scores": [{"plan_id": "p53", "score": 0.8}],
    }
    hier = {
        "ranked_hierarchical_paths": [{"path_id": "h1", "hierarchical_composite_score": 0.75, "hierarchical_rank": 1}],
        "ranked_low_level_candidates": [{"candidate_id": "l1", "score": 0.7}],
        "multi_view_world_model": {"prediction_confidence_score": 0.8, "prediction_uncertainty_score": 0.2, "cross_view_alignment_score": 0.78},
        "cross_view_score_summary": {"planner_confidence_score": 0.8, "planner_alignment_score": 0.78},
    }
    pll = {
        "adaptive_weight_overrides": {"semantic_success": 0.9, "memory_similarity": 0.6, "not_allowed_key": 0.1},
        "td_update": {"guardrail_decision": "update_allowed", "freeze_reason": None, "delta_magnitude": 0.2},
        "reward_signal": {"planner_reward_score": 0.72},
        "confidence_propagation": {"planner_feedback_confidence": 0.81},
        "policy_state": {"guardrails": {"safe_bias_active": False, "freeze_update": False}},
        "signal_quality_summary": {"planner_feedback_confidence": 0.81},
    }
    phase52 = {
        "skill_retrieval_summary_verbose": {
            "ranked_candidates": [{"skill_id": "skill_offers", "retrieval_score": 0.91, "confidence": 0.84, "admission_status": "active"}],
            "decision": {"selected_skill_id": "skill_offers"},
        },
        "skill_composition_summary_verbose": {"composition_valid": True, "reason": "compatible"},
        "planner_phase52_summary_verbose": {"totals": {"registry_active_count": 2, "registry_shadow_count": 1}},
    }
    return state, plan, world, adaptive, hier, pll, phase52


def test_phase53_config_safe_defaults_and_mode_mapping() -> None:
    cfg = load_learning_driven_planner_phase53_config({})
    assert cfg.enabled is False
    assert cfg.mode == "disabled"
    cfg2 = load_learning_driven_planner_phase53_config({"enabled": True, "mode": "advisory"})
    assert cfg2.enabled is True
    assert cfg2.mode == "advisory_only"
    cfg3 = load_learning_driven_planner_phase53_config({"enabled": True, "mode": "active"})
    assert cfg3.mode == "rank_only"


def test_phase53_signal_fusion_deterministic_and_versioned() -> None:
    state, plan, world, adaptive, hier, pll, phase52 = _planner_inputs()
    cfg = load_learning_driven_planner_phase53_config({"enabled": True, "mode": "advisory_only"})
    engine = LearningSignalFusionPhase53Engine(cfg)
    a = engine.fuse(
        state=state,
        plan=plan,
        world_model_advisory=world,
        adaptive_decision=adaptive,
        hierarchical_planning=hier,
        planner_policy_learning=pll,
        phase52_skill_ctx=phase52,
    )
    b = engine.fuse(
        state=state,
        plan=plan,
        world_model_advisory=world,
        adaptive_decision=adaptive,
        hierarchical_planning=hier,
        planner_policy_learning=pll,
        phase52_skill_ctx=phase52,
    )
    assert a == b
    assert a["learning_signal_fusion_summary_verbose"]["summary_schema_version"].startswith("phase53")


def test_phase53_signal_fusion_compact_budget_hard_cap() -> None:
    state, plan, world, adaptive, hier, pll, phase52 = _planner_inputs()
    cfg = load_learning_driven_planner_phase53_config(
        {"enabled": True, "mode": "advisory_only", "thresholds": {"payload_summary_max_bytes": 700, "payload_summary_max_list_items": 2, "payload_summary_max_str_chars": 40}}
    )
    engine = LearningSignalFusionPhase53Engine(cfg)
    out = engine.fuse(
        state=state,
        plan=plan,
        world_model_advisory=world,
        adaptive_decision={**adaptive, "ranked_plan_list": [{"plan_id": f"p{i}", "score": 0.9 - i * 0.01, "blob": "x" * 500} for i in range(20)]},
        hierarchical_planning=hier,
        planner_policy_learning=pll,
        phase52_skill_ctx=phase52,
    )
    compact = out["learning_signal_fusion_summary_compact"]
    assert compact["summary_compaction"]["serialized_bytes"] <= 700


def test_phase53_planner_engine_policy_drift_guardrail_freezes_and_skill_is_non_privileged() -> None:
    state, plan, world, adaptive, hier, pll, phase52 = _planner_inputs()
    pll["td_update"] = {"guardrail_decision": "update_allowed", "freeze_reason": None, "delta_magnitude": 0.95}
    pll["confidence_propagation"] = {"planner_feedback_confidence": 0.2}
    cfg = load_learning_driven_planner_phase53_config({"enabled": True, "mode": "selective_apply", "strict_mode": True})
    engine = LearningDrivenPlannerPhase53Engine(cfg)
    ctx = engine.build_planner_context(
        state=state,
        plan=plan,
        world_model_advisory=world,
        adaptive_decision=adaptive,
        hierarchical_planning=hier,
        planner_policy_learning=pll,
        phase52_skill_ctx=phase52,
    )
    policy = ctx["policy_application_summary_verbose"]
    skill = ctx["skill_influence_summary_verbose"]
    assert policy["decision"]["applied"] is False
    assert policy["decision"]["guardrail_decision"] == "freeze"
    assert policy["decision"]["freeze_reason"]
    assert skill["decision"]["can_bypass_gates"] is False


def test_phase53_shadow_mode_and_decision_justification_records_exist() -> None:
    state, plan, world, adaptive, hier, pll, phase52 = _planner_inputs()
    cfg = load_learning_driven_planner_phase53_config({"enabled": True, "mode": "rank_only", "shadow_mode_ab": True})
    engine = LearningDrivenPlannerPhase53Engine(cfg)
    ctx = engine.build_planner_context(
        state=state,
        plan=plan,
        world_model_advisory=world,
        adaptive_decision=adaptive,
        hierarchical_planning=hier,
        planner_policy_learning=pll,
        phase52_skill_ctx=phase52,
    )
    assert isinstance(ctx["decision_justification_record_verbose"]["levels"]["low"], list)
    assert ctx["shadow_mode_divergence_report_verbose"]["enabled"] is True
    assert "diverged" in ctx["shadow_mode_divergence_report_verbose"]

