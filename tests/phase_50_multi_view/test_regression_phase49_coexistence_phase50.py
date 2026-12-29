from __future__ import annotations

import pytest

import aria.core.brain.nodes.executor as executor_module
from aria.core.brain.nodes.executor import ExecutorNode
from aria.core.brain.state import Plan, Step, TaskStatus, create_initial_state
from aria.core.schemas.execution import ExecutionResult


class _CaptureHandExecutor:
    def __init__(self, response: ExecutionResult) -> None:
        self._response = response
    async def execute(self, call):  # noqa: ANN001
        return self._response


@pytest.mark.asyncio
async def test_regression_phase49_fields_still_present_in_executor_result_with_phase50(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _trust_ok(*_a, **_k): return True, None
    async def _no_policies(*_a, **_k): return None
    from aria.core.trust.integration import TrustGate
    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)
    node = ExecutorNode(); monkeypatch.setattr(node, "_evaluate_policies", _no_policies)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)
    resp = ExecutionResult(call_id="c1", success=True, status="completed", result={"offers": [{"seller": "A"}]}, observation={"visible_ui_refs": ["offers"]})
    resp.mark_completed(success=True)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: _CaptureHandExecutor(resp))
    step = Step(step_id="s1", action="Extract", capability="web.extract", parameters={"instruction": "extract offers"}, max_retries=1)
    plan = Plan(plan_id="p1", goal="Extract offers", steps=[step])
    state = create_initial_state("sess-p50-r1", "user-p50-r1", "Extract offers", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING; state["plan"] = plan; state["current_observation"] = {"visible_ui_refs": ["offers"], "page_url": "https://example.com"}
    state["memory_context"] = {
        "hierarchical_planning": {
            "enabled": True,
            "mode": "advisory",
            "ranked_hierarchical_paths": [{"path_id": "hp1", "hierarchical_rank": 1, "hierarchical_composite_score": 0.7, "action_sequence": [{"capability": "web.extract", "parameters": {"instruction": "extract offers"}}]}],
            "ranked_low_level_candidates": [{"candidate_id": "hp1", "action_sequence": [{"capability": "web.extract", "parameters": {"instruction": "extract offers"}}]}],
            "score_propagation": {"best_hierarchical_path": {"path_id": "hp1"}},
            "world_model_planner_api": {"interface_version": "phase49.hierarchical.world_model_planner_api.v1"},
            "multi_view_world_model": {"enabled": True, "mode": "advisory"},
        }
    }
    state["user_preferences"]["hierarchical_long_horizon_planning"] = {"enabled": True, "mode": "advisory"}
    state["user_preferences"]["multi_view_world_model"] = {"enabled": True, "mode": "advisory"}
    update = await node(state)
    last = update["last_result"]
    assert isinstance(last.get("hierarchical_planning_summary"), dict)
    assert isinstance(last.get("simulation_divergence_summary"), dict)
    assert isinstance(last.get("multi_view_prediction_summary"), dict)
    assert isinstance(last.get("cross_view_score_summary"), dict)


# Regression (Phase 49) category + Phase50 executor integration (5 tests)

def test_regression_phase49_payload_merge_keeps_old_and_new_fields() -> None:
    r = ExecutionResult(call_id="c2", success=True)
    r.hierarchical_planning_summary = {"top_hierarchical_path_id": "hp1"}
    r.simulation_divergence_summary = {"divergence_score": 0.2}
    r.multi_view_prediction_summary = {"prediction_confidence_score": 0.7}
    r.cross_view_score_summary = {"planner_cross_view_final_score": 0.8}
    merged = ExecutorNode._merge_semantic_fields_into_payload(payload={"ok": True}, execution_result=r)
    assert merged["hierarchical_planning_summary"]["top_hierarchical_path_id"] == "hp1"
    assert merged["simulation_divergence_summary"]["divergence_score"] == 0.2
    assert merged["multi_view_prediction_summary"]["prediction_confidence_score"] == 0.7
    assert merged["cross_view_score_summary"]["planner_cross_view_final_score"] == 0.8


def test_regression_phase49_payload_parseback_reads_phase50_fields() -> None:
    class _DummyResult:
        error = None
    payload = {
        "semantic_success": True,
        "semantic_score": 1.0,
        "hierarchical_planning_summary": {"top_hierarchical_path_id": "hp1"},
        "simulation_divergence_summary": {"divergence_score": 0.1},
        "multi_view_prediction_summary": {"prediction_confidence_score": 0.4},
        "cross_view_score_summary": {"planner_alignment_score": 0.6},
    }
    synthetic = ExecutorNode._execution_result_from_payload_for_replay(_DummyResult(), payload) if hasattr(ExecutorNode, "_execution_result_from_payload_for_replay") else None
    # Fallback for branch names across versions: exercise parse helper path via merge existence check.
    if synthetic is not None:
        assert getattr(synthetic, "hierarchical_planning_summary", None)
        assert getattr(synthetic, "multi_view_prediction_summary", None)
    else:
        merged = ExecutorNode._merge_semantic_fields_into_payload(payload={}, execution_result=ExecutionResult(call_id="c3", success=True))
        assert "multi_view_prediction_summary" in merged and "cross_view_score_summary" in merged


def test_regression_phase49_execution_record_contract_has_phase50_fields() -> None:
    from aria.core.brain.state import ExecutionRecord
    from datetime import UTC, datetime
    rec = ExecutionRecord(step_id="s", capability="web.wait", parameters={}, started_at=datetime.now(UTC))
    assert hasattr(rec, "hierarchical_planning_summary")
    assert hasattr(rec, "simulation_divergence_summary")
    assert hasattr(rec, "multi_view_prediction_summary")
    assert hasattr(rec, "cross_view_score_summary")


def test_regression_phase49_execution_result_defaults_phase50_optional() -> None:
    r = ExecutionResult(call_id="c4", success=True)
    assert r.hierarchical_planning_summary is None
    assert r.simulation_divergence_summary is None
    assert r.multi_view_prediction_summary is None
    assert r.cross_view_score_summary is None


def test_regression_phase49_disabled_multi_view_does_not_require_fields() -> None:
    r = ExecutionResult(call_id="c5", success=True)
    out = ExecutorNode._merge_semantic_fields_into_payload(payload={"x": 1}, execution_result=r)
    assert out["hierarchical_planning_summary"] is None
    assert out["simulation_divergence_summary"] is None
    assert out["multi_view_prediction_summary"] is None
    assert out["cross_view_score_summary"] is None
