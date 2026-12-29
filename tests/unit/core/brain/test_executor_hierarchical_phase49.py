from __future__ import annotations

import pytest

import aria.core.brain.nodes.executor as executor_module
from aria.core.brain.nodes.executor import ExecutorNode
from aria.core.brain.state import Plan, Step, TaskStatus, create_initial_state
from aria.core.schemas.execution import ExecutionResult


class _CaptureHandExecutor:
    def __init__(self, response: ExecutionResult) -> None:
        self._response = response
        self.last_call = None

    async def execute(self, call):  # noqa: ANN001
        self.last_call = call
        return self._response


class _UnexpectedHandExecutor:
    def __init__(self) -> None:
        self.called = False

    async def execute(self, call):  # noqa: ANN001
        self.called = True
        raise AssertionError("Hand executor should not be called")


@pytest.mark.asyncio
async def test_executor_phase49_attaches_hierarchy_and_divergence_summaries(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _trust_ok(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return True, None

    async def _no_policies(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    from aria.core.trust.integration import TrustGate  # noqa: PLC0415
    from aria.core.brain.world_memory import append_transition  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)
    node = ExecutorNode()
    monkeypatch.setattr(node, "_evaluate_policies", _no_policies)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    response = ExecutionResult(
        call_id="call-p49-ok",
        success=True,
        status="completed",
        result={"offers": [{"seller": "A"}]},
        observation={"visible_ui_refs": ["offers"]},
    )
    response.mark_completed(success=True)
    hand = _CaptureHandExecutor(response)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)

    store = None
    for _ in range(3):
        store = append_transition(
            store,
            state={"domain": "web", "state_fingerprint": "s0", "primary_signature": "s0", "affordance_signature": "search"},
            action={"capability": "web.extract", "parameters": {"instruction": "extract offers"}},
            next_state={"domain": "web", "state_fingerprint": "s1", "primary_signature": "s1", "affordance_signature": "offers"},
            diff_report={"diff_type": "web", "effect_occurred": True, "domain_hint": "web"},
            semantic_success=True,
            unified_failure_type="none",
        )

    step = Step(step_id="s-p49", action="Extract", capability="web.extract", parameters={"instruction": "extract offers"}, max_retries=1)
    plan = Plan(plan_id="p-p49", goal="Extract offers", steps=[step])
    state = create_initial_state("sess-p49-exec", "user-p49-exec", "Extract offers", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "visible_ui_refs": ["offers"]}
    state["memory_context"] = {
        "world_memory": store,
        "hierarchical_planning": {
            "enabled": True,
            "mode": "advisory",
            "ranked_hierarchical_paths": [{"path_id": "hp1", "hierarchical_rank": 1, "hierarchical_composite_score": 0.9}],
            "ranked_low_level_candidates": [{"candidate_id": "hp1", "action_sequence": [{"capability": "web.extract", "parameters": {"instruction": "extract offers"}}]}],
            "score_propagation": {"best_hierarchical_path": {"path_id": "hp1"}},
            "world_model_planner_api": {"interface_version": "phase49.hierarchical.world_model_planner_api.v1"},
        },
    }
    state["user_preferences"]["hierarchical_long_horizon_planning"] = {"enabled": True, "mode": "advisory"}

    update = await node(state)

    assert update["task_status"] == TaskStatus.COMPLETED
    last = update["last_result"]
    assert isinstance(last.get("hierarchical_planning_summary"), dict)
    assert isinstance(last.get("simulation_divergence_summary"), dict)
    assert "recovery_strategy" in last["simulation_divergence_summary"]
    ctx = state.get("memory_context") or {}
    assert isinstance(ctx.get("world_model_incremental_update_loop"), dict)
    assert isinstance(ctx.get("hierarchical_runtime"), dict)
    assert isinstance(state["execution_history"][-1].hierarchical_planning_summary, dict)
    assert isinstance(state["execution_history"][-1].simulation_divergence_summary, dict)


@pytest.mark.asyncio
async def test_executor_phase49_active_recovery_hint_can_trigger_pre_execution_replan(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _trust_ok(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return True, None

    async def _no_policies(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    from aria.core.trust.integration import TrustGate  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)
    node = ExecutorNode()
    monkeypatch.setattr(node, "_evaluate_policies", _no_policies)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)
    hand = _UnexpectedHandExecutor()
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)

    step = Step(step_id="s-p49-replan", action="Wait", capability="web.wait", parameters={"seconds": 1}, max_retries=1)
    plan = Plan(plan_id="p-p49-replan", goal="Wait", steps=[step])
    state = create_initial_state("sess-p49-replan", "user-p49-replan", "Wait", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["plan_attempts"] = 1
    state["max_plan_attempts"] = 3
    state["current_observation"] = {"state": "ready"}
    state["memory_context"] = {
        "hierarchical_recovery_hint": {
            "pending": True,
            "selected_recovery_action": "replan",
            "advisory_only": False,
            "step_id": "prev",
            "divergence_score": 0.92,
        }
    }
    state["user_preferences"]["hierarchical_long_horizon_planning"] = {
        "enabled": True,
        "mode": "active",
        "enable_executor_divergence_recovery": True,
        "recovery_enforcement_mode": "active",
    }

    update = await node(state)

    assert update["plan"] is None
    assert update["task_status"] == TaskStatus.EXECUTING
    assert update["error_code"] == "adaptive_policy_replan"
    assert hand.called is False

