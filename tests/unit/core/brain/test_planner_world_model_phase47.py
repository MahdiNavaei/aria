from __future__ import annotations

import pytest

from aria.core.brain.nodes.planner import PlannerNode
from aria.core.brain.state import TaskStatus, create_initial_state


@pytest.mark.asyncio
async def test_planner_adds_world_model_advisory_without_changing_template_plan(monkeypatch: pytest.MonkeyPatch) -> None:
    planner = PlannerNode()

    async def _emit(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    import aria.core.brain.nodes.planner as planner_module  # noqa: PLC0415

    monkeypatch.setattr(planner_module.EventEmitter, "emit", _emit)

    state = create_initial_state(
        "sess-phase47-planner",
        "user-phase47-planner",
        "Open https://digikala.com and extract seller offers into excel output file",
        "job_apply",
        automation_mode=True,
    )
    state["task_status"] = TaskStatus.PLANNING
    state["memory_context"] = {
        "world_memory": {
            "transitions": [
                {
                    "domain": "web",
                    "pre_state": {"domain": "web", "state_fingerprint": "s0", "affordance_signature": "a"},
                    "action": {"kind": "capability", "capability": "web.navigate", "parameters_fingerprint": "p"},
                    "post_state": {"domain": "web", "state_fingerprint": "s1", "affordance_signature": "b"},
                    "state_diff_report": {"diff_type": "web", "effect_occurred": True, "domain_hint": "web"},
                    "semantic_success": True,
                    "unified_failure_type": "none",
                }
            ]
        }
    }
    state["current_observation"] = {"page_url": "https://digikala.com", "visible_ui_refs": ["search"]}

    update = await planner(state)

    assert update["task_status"] == TaskStatus.EXECUTING
    assert update["plan"] is not None
    advisory = (update.get("memory_context") or {}).get("world_model_advisory")
    assert isinstance(advisory, dict)
    assert advisory["enabled"] is True
    assert advisory["advisory_only"] is True
    assert isinstance(advisory.get("predicted_trajectory_scores"), list)
    assert isinstance(advisory.get("world_model_delta_summary"), dict)
