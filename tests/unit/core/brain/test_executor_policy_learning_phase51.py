from __future__ import annotations

import pytest

import aria.core.brain.nodes.executor as executor_module
from aria.core.brain.nodes.executor import ExecutorNode
from aria.core.brain.executor_core import DomainGuardResult
from aria.core.brain.state import Plan, Step, TaskStatus, create_initial_state
from aria.core.schemas.execution import ExecutionResult


class _CaptureHandExecutor:
    def __init__(self, response: ExecutionResult) -> None:
        self._response = response

    async def execute(self, call):  # noqa: ANN001
        return self._response


def _enabled_state() -> dict:
    state = create_initial_state("sess-p51-exec", "user-p51-exec", "Extract offers", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["user_preferences"]["planner_policy_learning"] = {"enabled": True, "mode": "advisory"}
    state["user_preferences"]["hierarchical_long_horizon_planning"] = {"enabled": True, "mode": "advisory"}
    state["user_preferences"]["multi_view_world_model"] = {"enabled": True, "mode": "advisory"}
    return state


@pytest.mark.asyncio
async def test_executor_phase51_attaches_planner_policy_learning_summary(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _trust_ok(*_a, **_k):
        return True, None

    async def _no_policies(*_a, **_k):
        return None

    from aria.core.trust.integration import TrustGate

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)
    node = ExecutorNode()
    monkeypatch.setattr(node, "_evaluate_policies", _no_policies)
    monkeypatch.setattr(node._core, "enforce_runtime_destination", lambda **_k: DomainGuardResult(allowed=True))
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    resp = ExecutionResult(
        call_id="c51",
        success=True,
        status="completed",
        result={"offers": [{"seller": "A"}]},
        observation={"visible_ui_refs": ["offers"], "current_url": "https://example.com"},
    )
    resp.mark_completed(success=True)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: _CaptureHandExecutor(resp))

    step = Step(step_id="s1", action="Extract", capability="web.extract", parameters={"instruction": "extract offers"}, max_retries=1)
    plan = Plan(plan_id="p1", goal="Extract offers", steps=[step])
    state = _enabled_state()
    state["plan"] = plan
    state["current_observation"] = {"visible_ui_refs": ["offers"], "page_url": "https://example.com"}
    state["memory_context"] = {
        "planner_policy_learning": {
            "enabled": True,
            "mode": "advisory",
            "policy_state": {
                "adaptive_weight_overrides": {
                    "semantic_success": 1.0,
                    "unified_failure_risk": 1.0,
                    "predicted_effect_value": 0.4,
                    "structural_drift_stability": 0.4,
                    "observable_effect_confidence": 0.3,
                    "observable_state_diff_significance": 0.2,
                    "memory_similarity": 0.3,
                }
            },
            "reward_signal": {"planner_reward_score": 0.6},
            "confidence_propagation": {"planner_feedback_confidence": 0.6},
        },
        "hierarchical_planning": {"enabled": True, "mode": "advisory", "multi_view_world_model": {"enabled": True, "mode": "advisory"}},
    }

    update = await node(state)
    last = update["last_result"]
    assert isinstance(last.get("planner_policy_learning_summary"), dict)
    assert isinstance(((state.get("memory_context") or {}).get("planner_policy_learning")), dict)
    assert "executor_feedback_summary" in ((state.get("memory_context") or {}).get("planner_policy_learning") or {})


def test_executor_phase51_payload_merge_and_parseback_contract() -> None:
    r = ExecutionResult(call_id="c52", success=True)
    r.planner_policy_learning_summary = {"reward_signal": {"planner_reward_score": 0.7}}
    merged = ExecutorNode._merge_semantic_fields_into_payload(payload={"ok": True}, execution_result=r)
    assert merged["planner_policy_learning_summary"]["reward_signal"]["planner_reward_score"] == 0.7

    class _DummyResult:
        error = None

    synthetic = ExecutorNode._execution_result_from_payload_for_replay(_DummyResult(), merged) if hasattr(ExecutorNode, "_execution_result_from_payload_for_replay") else None
    if synthetic is not None:
        assert getattr(synthetic, "planner_policy_learning_summary", None)


def test_executor_phase51_execution_result_defaults_optional() -> None:
    r = ExecutionResult(call_id="c53", success=True)
    assert r.planner_policy_learning_summary is None


def test_executor_phase51_execution_record_contract_field_exists() -> None:
    from datetime import UTC, datetime
    from aria.core.brain.state import ExecutionRecord

    rec = ExecutionRecord(step_id="s", capability="web.wait", parameters={}, started_at=datetime.now(UTC))
    assert hasattr(rec, "planner_policy_learning_summary")
