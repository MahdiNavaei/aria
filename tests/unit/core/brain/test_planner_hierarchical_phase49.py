from __future__ import annotations

import pytest

from aria.core.brain.nodes.planner import PlannerNode
from aria.core.brain.state import TaskStatus, create_initial_state
from aria.core.brain.world_memory import append_transition


def _base_state(goal: str):
    state = create_initial_state("sess-p49", "user-p49", goal, "job_apply", automation_mode=True)
    state["task_status"] = TaskStatus.PLANNING
    state["current_observation"] = {"page_url": "https://example.com", "visible_ui_refs": ["search"]}
    return state


@pytest.mark.asyncio
async def test_planner_hierarchical_disabled_preserves_plan(monkeypatch: pytest.MonkeyPatch) -> None:
    planner = PlannerNode()

    async def _emit(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    import aria.core.brain.nodes.planner as planner_module  # noqa: PLC0415

    monkeypatch.setattr(planner_module.EventEmitter, "emit", _emit)
    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    update = await planner(state)

    hier = (update.get("memory_context") or {}).get("hierarchical_planning")
    assert isinstance(hier, dict)
    assert hier["enabled"] is False
    assert update["plan"].steps[0].capability == "web.navigate"


@pytest.mark.asyncio
async def test_planner_hierarchical_active_records_levels_and_api(monkeypatch: pytest.MonkeyPatch) -> None:
    planner = PlannerNode()

    async def _emit(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    import aria.core.brain.nodes.planner as planner_module  # noqa: PLC0415

    monkeypatch.setattr(planner_module.EventEmitter, "emit", _emit)

    store = None
    for _ in range(4):
        store = append_transition(
            store,
            state={"domain": "web", "state_fingerprint": "s0", "primary_signature": "s0", "affordance_signature": "search"},
            action={"capability": "web.agent", "parameters": {"instruction": "search and open product"}},
            next_state={"domain": "web", "state_fingerprint": "s1", "primary_signature": "s1", "affordance_signature": "listing"},
            diff_report={"diff_type": "web", "effect_occurred": True, "domain_hint": "web"},
            semantic_success=True,
            unified_failure_type="none",
        )

    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["memory_context"] = {"world_memory": store}
    state["user_preferences"]["hierarchical_long_horizon_planning"] = {
        "enabled": True,
        "mode": "active",
        "long_horizon_steps": 6,
        "mid_level_step_span": 2,
        "high_level_mid_groups": 1,
    }
    update = await planner(state)

    hier = (update.get("memory_context") or {}).get("hierarchical_planning")
    assert isinstance(hier, dict)
    assert hier["enabled"] is True
    assert isinstance(hier.get("hierarchical_levels"), dict)
    assert isinstance(hier["hierarchical_levels"].get("high_level"), list)
    assert isinstance(hier.get("ranked_hierarchical_paths"), list)
    assert isinstance(hier.get("ranked_low_level_candidates"), list)
    assert isinstance(hier.get("score_propagation"), dict)
    assert isinstance(hier.get("world_model_planner_api"), dict)
    assert hier["world_model_planner_api"]["enabled"] is True
    assert update["plan"] is not None

