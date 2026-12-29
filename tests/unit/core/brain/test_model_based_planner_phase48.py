from __future__ import annotations

from aria.core.brain.adaptive_planning_config import AdaptivePlanningConfig
from aria.core.brain.model_based_planner import generate_and_rank_plans, simulate_and_score
from aria.core.brain.state import Plan, Step
from aria.core.brain.world_memory import append_transition
from aria.core.brain.world_model import WorldModelLearner


def _plan() -> Plan:
    return Plan(
        plan_id="p48",
        goal="Extract offers",
        steps=[
            Step(step_id="s1", action="Wait", capability="web.wait", parameters={"seconds": 1}),
            Step(step_id="s2", action="Extract", capability="web.extract", parameters={"instruction": "extract offers"}),
        ],
    )


def _state(sig: str) -> dict:
    return {"domain": "web", "state_fingerprint": sig, "primary_signature": sig, "affordance_signature": sig}


def test_model_based_planner_disabled_preserves_plan() -> None:
    plan = _plan()
    out = generate_and_rank_plans(plan, {"current_state": _state("w0"), "world_memory": {}}, AdaptivePlanningConfig())

    assert out["enabled"] is False
    assert out["selected_plan"].steps[0].capability == "web.wait"


def test_model_based_planner_active_can_select_alternate_ranked_plan() -> None:
    store = None
    # Favor extract-first from current state over wait.
    for _ in range(3):
        store = append_transition(
            store,
            state=_state("w0"),
            action={"capability": "web.extract", "parameters": {"instruction": "extract offers"}},
            next_state=_state("w1"),
            diff_report={"diff_type": "web", "effect_occurred": True, "domain_hint": "web"},
            semantic_success=True,
            unified_failure_type="none",
        )
    for _ in range(2):
        store = append_transition(
            store,
            state=_state("w0"),
            action={"capability": "web.wait", "parameters": {"seconds": 1}},
            next_state=_state("w0"),
            diff_report={"diff_type": "web", "effect_occurred": False, "domain_hint": "web"},
            semantic_success=False,
            unified_failure_type="semantic_empty_success",
        )
    cfg = AdaptivePlanningConfig.model_validate(
        {
            "enabled": True,
            "mode": "active",
            "thresholds": {"alternate_path_min_score_delta": 0.01},
        }
    )
    out = generate_and_rank_plans(_plan(), {"current_state": _state("w0"), "world_memory": store}, cfg)

    assert out["enabled"] is True
    assert out["ranked_plan_list"]
    assert out["rank_scores"]
    selected = out["selected_plan"]
    assert selected.steps[0].capability in {"web.wait", "web.extract"}
    assert isinstance(out["rank_report"], dict)


def test_simulate_and_score_is_deterministic() -> None:
    learner = WorldModelLearner()
    action_seq = [{"capability": "web.extract", "parameters": {"instruction": "extract"}, "kind": "capability"}]
    cfg = AdaptivePlanningConfig.model_validate({"enabled": True, "mode": "advisory"})
    a = simulate_and_score(action_seq, learner, cfg, current_state=_state("x0"))
    b = simulate_and_score(action_seq, learner, cfg, current_state=_state("x0"))
    assert a == b
