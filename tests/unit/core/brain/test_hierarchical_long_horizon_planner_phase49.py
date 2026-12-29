from __future__ import annotations

from aria.core.brain.hierarchical_long_horizon_planner import generate_hierarchical_long_horizon_plan
from aria.core.brain.hierarchical_planning_config import HierarchicalPlanningConfig
from aria.core.brain.state import Plan, Step
from aria.core.brain.world_memory import append_transition


def _plan() -> Plan:
    return Plan(
        plan_id="p49",
        goal="Extract offers with long horizon",
        steps=[
            Step(step_id="s1", action="Navigate", capability="web.navigate", parameters={"url": "https://example.com"}),
            Step(step_id="s2", action="Agent", capability="web.agent", parameters={"instruction": "open product"}),
            Step(step_id="s3", action="Extract", capability="web.extract", parameters={"instruction": "extract offers"}),
            Step(step_id="s4", action="Wait", capability="web.wait", parameters={"seconds": 1}),
        ],
    )


def _state(sig: str, affordance: str = "search") -> dict:
    return {"domain": "web", "state_fingerprint": sig, "primary_signature": sig, "affordance_signature": affordance}


def test_hierarchical_planner_disabled_preserves_plan() -> None:
    plan = _plan()
    out = generate_hierarchical_long_horizon_plan(plan, {"current_state": _state("s0"), "world_memory": {}}, HierarchicalPlanningConfig())
    assert out["enabled"] is False
    assert out["selected_plan"].steps[0].capability == "web.navigate"
    assert out["hierarchical_levels"]["high_level"] == []


def test_hierarchical_planner_builds_levels_and_score_propagation_deterministically() -> None:
    store = None
    for _ in range(4):
        store = append_transition(
            store,
            state=_state("s0", "search"),
            action={"capability": "web.agent", "parameters": {"instruction": "open product"}},
            next_state=_state("s1", "listing"),
            diff_report={"diff_type": "web", "effect_occurred": True, "domain_hint": "web"},
            semantic_success=True,
            unified_failure_type="none",
        )
    for _ in range(2):
        store = append_transition(
            store,
            state=_state("s0", "search"),
            action={"capability": "web.navigate", "parameters": {"url": "https://example.com"}},
            next_state=_state("s0", "search"),
            diff_report={"diff_type": "web", "effect_occurred": False, "domain_hint": "web"},
            semantic_success=False,
            unified_failure_type="semantic_empty_success",
        )
    cfg = HierarchicalPlanningConfig.model_validate(
        {
            "enabled": True,
            "mode": "active",
            "long_horizon_steps": 4,
            "mid_level_step_span": 2,
            "high_level_mid_groups": 1,
            "top_n_hierarchical_paths": 4,
        }
    )
    a = generate_hierarchical_long_horizon_plan(_plan(), {"current_state": _state("s0"), "world_memory": store}, cfg)
    b = generate_hierarchical_long_horizon_plan(_plan(), {"current_state": _state("s0"), "world_memory": store}, cfg)

    assert a["enabled"] is True
    assert a["mode"] == "active"
    assert a["hierarchical_levels"]["low_level"]
    assert a["hierarchical_levels"]["mid_level"]
    assert a["hierarchical_levels"]["high_level"]
    assert isinstance(a["ranked_hierarchical_paths"], list)
    assert isinstance(a["score_propagation"], dict)
    assert isinstance(a["ranked_low_level_candidates"], list)
    assert isinstance(a["world_model_planner_api"], dict)
    assert a["world_model_planner_api"]["enabled"] is True
    assert a["score_propagation"]["best_hierarchical_path"]["path_id"] is not None
    assert a["ranked_hierarchical_paths"] == b["ranked_hierarchical_paths"]
    assert a["score_propagation"] == b["score_propagation"]

