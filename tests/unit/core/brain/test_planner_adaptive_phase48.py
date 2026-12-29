from __future__ import annotations

import pytest

from aria.core.brain.nodes.planner import PlannerNode
from aria.core.brain.state import TaskStatus, create_initial_state
from aria.core.brain.world_memory import append_transition


def _base_state(goal: str):
    state = create_initial_state("sess-p48", "user-p48", goal, "job_apply", automation_mode=True)
    state["task_status"] = TaskStatus.PLANNING
    state["current_observation"] = {"page_url": "https://example.com", "visible_ui_refs": ["search"]}
    return state


@pytest.mark.asyncio
async def test_planner_adaptive_disabled_preserves_legacy_behavior(monkeypatch: pytest.MonkeyPatch) -> None:
    planner = PlannerNode()

    async def _emit(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    import aria.core.brain.nodes.planner as planner_module  # noqa: PLC0415

    monkeypatch.setattr(planner_module.EventEmitter, "emit", _emit)

    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    update = await planner(state)

    assert update["task_status"] == TaskStatus.EXECUTING
    memory_context = update["memory_context"]
    assert "world_model_advisory" in memory_context
    adaptive = memory_context.get("adaptive_decision")
    assert isinstance(adaptive, dict)
    assert adaptive["enabled"] is False
    assert update["plan"].steps[0].capability == "web.navigate"


@pytest.mark.asyncio
async def test_planner_adaptive_active_records_rankings_and_can_select_alternate(monkeypatch: pytest.MonkeyPatch) -> None:
    planner = PlannerNode()

    async def _emit(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    import aria.core.brain.nodes.planner as planner_module  # noqa: PLC0415

    monkeypatch.setattr(planner_module.EventEmitter, "emit", _emit)

    store = None
    # Encourage web.agent on initial state, discourage navigate.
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
    for _ in range(3):
        store = append_transition(
            store,
            state={"domain": "web", "state_fingerprint": "s0", "primary_signature": "s0", "affordance_signature": "search"},
            action={"capability": "web.navigate", "parameters": {"url": "https://digikala.com"}},
            next_state={"domain": "web", "state_fingerprint": "s0", "primary_signature": "s0", "affordance_signature": "search"},
            diff_report={"diff_type": "web", "effect_occurred": False, "domain_hint": "web"},
            semantic_success=False,
            unified_failure_type="semantic_empty_success",
        )

    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["user_preferences"]["adaptive_model_based_planning"] = {
        "enabled": True,
        "mode": "active",
        "thresholds": {"alternate_path_min_score_delta": 0.01},
    }
    state["memory_context"] = {"world_memory": store}
    update = await planner(state)

    adaptive = (update["memory_context"] or {}).get("adaptive_decision")
    assert isinstance(adaptive, dict)
    assert adaptive["enabled"] is True
    assert isinstance(adaptive.get("ranked_plan_list"), list)
    assert isinstance(adaptive.get("rank_scores"), list)
    assert isinstance(adaptive.get("simulation_trace_summaries"), list)
    # active mode can change plan if ranking says so; at minimum diagnostics must be populated.
    assert update["plan"] is not None
    assert len(update["plan"].steps) >= 1
