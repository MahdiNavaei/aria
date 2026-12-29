from __future__ import annotations

import pytest

import aria.core.brain.nodes.planner as planner_module
from aria.core.brain.nodes.planner import PlannerNode
from aria.core.brain.state import TaskStatus, create_initial_state


def _base_state() -> dict:
    state = create_initial_state(
        "sess-p53-plan",
        "user-p53-plan",
        "Open https://digikala.com and extract seller offers into excel output file",
        "job_apply",
        automation_mode=True,
    )
    state["task_status"] = TaskStatus.PLANNING
    state["current_observation"] = {"page_url": "https://www.digikala.com", "visible_ui_refs": ["search", "offers"]}
    return state


@pytest.mark.asyncio
async def test_planner_phase53_disabled_adds_safe_disabled_context_without_plan_change(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _emit(*_a, **_k):
        return None

    monkeypatch.setattr(planner_module.EventEmitter, "emit", _emit)
    planner = PlannerNode()
    state = _base_state()
    update = await planner(state)
    memory = update["memory_context"]
    assert update["task_status"] == TaskStatus.EXECUTING
    assert update["plan"].steps[0].capability == "web.navigate"
    assert memory["learning_driven_planning_phase53"]["enabled"] is False
    assert memory["learning_signal_fusion_phase53"]["enabled"] is False


@pytest.mark.asyncio
async def test_planner_phase53_advisory_only_logs_signals_but_no_decision_change(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _emit(*_a, **_k):
        return None

    monkeypatch.setattr(planner_module.EventEmitter, "emit", _emit)
    planner = PlannerNode()
    state = _base_state()
    state["user_preferences"]["learning_driven_planner_phase53"] = {"enabled": True, "mode": "advisory_only"}
    update = await planner(state)
    memory = update["memory_context"]
    summary = memory["learning_driven_planning_phase53"]
    assert summary["enabled"] is True
    assert summary["mode"] == "advisory_only"
    assert summary["decision"]["selected_action"] == "advisory_log_only"
    assert summary["decision"]["decision_changed"] is False
    assert isinstance(memory["decision_justification_record_phase53"], dict)
    assert isinstance(memory["shadow_mode_divergence_report_phase53"], dict)


@pytest.mark.asyncio
async def test_planner_phase53_rank_only_is_deterministic_and_non_structural(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _emit(*_a, **_k):
        return None

    monkeypatch.setattr(planner_module.EventEmitter, "emit", _emit)
    planner = PlannerNode()
    state1 = _base_state()
    state1["user_preferences"]["learning_driven_planner_phase53"] = {"enabled": True, "mode": "rank_only"}
    state2 = _base_state()
    state2["user_preferences"]["learning_driven_planner_phase53"] = {"enabled": True, "mode": "rank_only"}

    update1 = await planner(state1)
    update2 = await planner(state2)
    s1 = update1["memory_context"]["learning_driven_planning_phase53"]
    s2 = update2["memory_context"]["learning_driven_planning_phase53"]
    assert update1["plan"].steps[0].capability == update2["plan"].steps[0].capability == "web.navigate"
    assert s1["decision"]["selected_action"] == "rank_candidates_only"
    assert s1 == s2


@pytest.mark.asyncio
async def test_planner_phase53_selective_apply_respects_policy_gating_freeze(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _emit(*_a, **_k):
        return None

    monkeypatch.setattr(planner_module.EventEmitter, "emit", _emit)
    planner = PlannerNode()

    def _finalize_policy_learning(*_a, **_k):
        return {
            "adaptive_weight_overrides": {"semantic_success": 0.8, "memory_similarity": 0.8},
            "td_update": {"guardrail_decision": "update_allowed", "freeze_reason": None, "delta_magnitude": 0.95},
            "confidence_propagation": {"planner_feedback_confidence": 0.15},
            "policy_state": {"guardrails": {"safe_bias_active": True, "freeze_update": False}},
            "reward_signal": {"planner_reward_score": 0.9},
        }

    monkeypatch.setattr(planner, "_finalize_policy_learning_planner_context", _finalize_policy_learning)
    state = _base_state()
    state["user_preferences"]["learning_driven_planner_phase53"] = {"enabled": True, "mode": "selective_apply", "strict_mode": True}
    update = await planner(state)
    policy_summary = update["memory_context"]["policy_application_phase53"]
    planning_summary = update["memory_context"]["learning_driven_planning_phase53"]
    assert policy_summary["decision"]["applied"] is False
    assert policy_summary["decision"]["freeze_reason"]
    assert planning_summary["decision"]["decision_changed"] is False

