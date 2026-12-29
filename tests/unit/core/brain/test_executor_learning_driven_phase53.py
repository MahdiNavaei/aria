from __future__ import annotations

import pytest

import aria.core.brain.nodes.executor as executor_module
from aria.core.brain.executor_core import DomainGuardResult
from aria.core.brain.nodes.executor import ExecutorNode
from aria.core.brain.state import ExecutionRecord, Plan, Step, TaskStatus, create_initial_state
from aria.core.schemas.execution import ExecutionResult


class _CaptureHandExecutor:
    def __init__(self, response: ExecutionResult) -> None:
        self._response = response

    async def execute(self, _call):
        return self._response


def _enabled_state() -> dict:
    state = create_initial_state("sess-p53-exec", "user-p53-exec", "Extract offers", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["user_preferences"]["learning_driven_planner_phase53"] = {
        "enabled": True,
        "mode": "rank_only",
        "thresholds": {"payload_summary_max_bytes": 1000, "payload_summary_max_list_items": 3, "payload_summary_max_str_chars": 72},
    }
    state["user_preferences"]["planner_policy_learning"] = {"enabled": True, "mode": "advisory"}
    state["memory_context"] = {
        "learning_signal_fusion_phase53": {"summary_schema_version": "phase53.summary.v1", "enabled": True, "mode": "rank_only", "summary_fingerprint": "f1"},
        "learning_driven_planning_phase53": {
            "summary_schema_version": "phase53.summary.v1",
            "enabled": True,
            "mode": "rank_only",
            "decision": {"selected_action": "rank_candidates_only", "decision_changed": False},
            "summary_fingerprint": "p1",
        },
        "policy_application_phase53": {
            "summary_schema_version": "phase53.summary.v1",
            "enabled": True,
            "mode": "rank_only",
            "decision": {"applied": False, "reason": "rollout_mode_rank_only_no_policy_apply", "guardrail_decision": "update_allowed", "freeze_reason": None},
            "summary_fingerprint": "pa1",
        },
        "skill_influence_phase53": {
            "summary_schema_version": "phase53.summary.v1",
            "enabled": True,
            "mode": "rank_only",
            "decision": {"skill_selected": True, "selected_skill_id": "skill1", "binding_result": "fallback_to_legacy_planning", "can_bypass_gates": False},
            "summary_fingerprint": "si1",
        },
        "world_model_influence_phase53": {
            "summary_schema_version": "phase53.summary.v1",
            "enabled": True,
            "mode": "rank_only",
            "decision": {"used": True, "reason": "world_model_influence_used_for_ranking"},
            "summary_fingerprint": "wi1",
        },
    }
    return state


@pytest.mark.asyncio
async def test_executor_phase53_attaches_summaries_and_runtime_context(monkeypatch: pytest.MonkeyPatch) -> None:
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
        call_id="c53",
        success=True,
        status="completed",
        result={"offers": [{"seller": "A"}], "semantic_success": True, "semantic_score": 1.0},
        observation={"visible_ui_refs": ["offers"], "current_url": "https://example.com"},
    )
    resp.mark_completed(success=True)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: _CaptureHandExecutor(resp))

    state = _enabled_state()
    step = Step(step_id="s1", action="Extract", capability="web.extract", parameters={"instruction": "extract offers"}, max_retries=1)
    state["plan"] = Plan(plan_id="p53", goal="Extract offers", steps=[step])
    state["current_observation"] = {"visible_ui_refs": ["offers"], "page_url": "https://example.com"}

    update = await node(state)
    last = update["last_result"]
    for field in (
        "learning_signal_fusion_summary",
        "learning_driven_planning_summary",
        "policy_application_summary",
        "skill_influence_summary",
        "world_model_influence_summary",
        "go_no_go_readiness_summary",
    ):
        assert isinstance(last.get(field), dict), field
    assert ((last.get("skill_influence_summary") or {}).get("decision") or {}).get("can_bypass_gates") is False
    runtime = ((state.get("memory_context") or {}).get("learning_driven_planner_phase53_runtime")) or {}
    assert runtime.get("capability") == "web.extract"


def test_executor_phase53_payload_merge_and_parseback_contract() -> None:
    result = ExecutionResult(call_id="c53-merge", success=True)
    result.learning_signal_fusion_summary = {"summary_schema_version": "phase53.summary.v1", "enabled": True}
    result.learning_driven_planning_summary = {"decision": {"selected_action": "rank_candidates_only"}}
    result.policy_application_summary = {"decision": {"applied": False, "freeze_reason": "low_quality"}}
    result.skill_influence_summary = {"decision": {"selected_skill_id": "skill1", "can_bypass_gates": False}}
    result.world_model_influence_summary = {"decision": {"used": True}}
    result.go_no_go_readiness_summary = {"decision": {"go_no_go": "go"}}
    merged = ExecutorNode._merge_semantic_fields_into_payload(payload={"ok": True}, execution_result=result)
    assert merged["learning_driven_planning_summary"]["decision"]["selected_action"] == "rank_candidates_only"
    assert merged["policy_application_summary"]["decision"]["freeze_reason"] == "low_quality"

    class _Dummy:
        error = None

    if hasattr(ExecutorNode, "_execution_result_from_payload_for_replay"):
        synthetic = ExecutorNode._execution_result_from_payload_for_replay(_Dummy(), {**merged, "learning_signal_fusion_summary": {"unknown_future": [1, 2, 3], "enabled": True}})  # type: ignore[attr-defined]
        assert getattr(synthetic, "learning_signal_fusion_summary", None)
        assert getattr(synthetic, "go_no_go_readiness_summary", None)


def test_executor_phase53_execution_record_contract_fields_exist() -> None:
    from datetime import UTC, datetime

    rec = ExecutionRecord(step_id="s", capability="web.wait", parameters={}, started_at=datetime.now(UTC))
    for field in (
        "learning_signal_fusion_summary",
        "learning_driven_planning_summary",
        "policy_application_summary",
        "skill_influence_summary",
        "world_model_influence_summary",
        "go_no_go_readiness_summary",
    ):
        assert hasattr(rec, field)


def test_executor_phase53_go_no_go_blocks_on_bypass_flags() -> None:
    state = _enabled_state()
    engine_state = {"user_preferences": state["user_preferences"], "memory_context": state["memory_context"]}
    from aria.core.brain.learning_driven_planner_phase53 import load_phase53_engine_from_state

    engine = load_phase53_engine_from_state(engine_state)
    out = engine.build_executor_feedback(
        state=engine_state,
        capability="web.agent",
        parameters={"instruction": "x"},
        execution_result_payload={"trust_gate_bypass": True, "semantic_success": True},
        execution_success=True,
    )
    compact = out["go_no_go_readiness_summary_compact"]
    assert compact["decision"]["go_no_go"] == "no-go"
    assert compact["diagnostics"]["gate_bypass_detected"] is True
