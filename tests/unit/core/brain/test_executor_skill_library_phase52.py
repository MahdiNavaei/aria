from __future__ import annotations

import pytest

import aria.core.brain.nodes.executor as executor_module
from aria.core.brain.nodes.executor import ExecutorNode
from aria.core.brain.executor_core import DomainGuardResult
from aria.core.brain.state import ExecutionRecord, Plan, Step, TaskStatus, create_initial_state
from aria.core.schemas.execution import ExecutionResult


class _CaptureHandExecutor:
    def __init__(self, response: ExecutionResult) -> None:
        self._response = response

    async def execute(self, call):  # noqa: ANN001
        return self._response


def _enabled_state() -> dict:
    state = create_initial_state("sess-p52-exec", "user-p52-exec", "Extract offers", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["user_preferences"]["skill_library_phase52"] = {
        "enabled": True,
        "mode": "active",
        "rollout_mode": "planner_assisted_skill_reuse",
        "thresholds": {"min_api_synthesis_evidence_count": 1},
    }
    return state


@pytest.mark.asyncio
async def test_executor_phase52_attaches_skill_summaries_and_runtime_registry(monkeypatch: pytest.MonkeyPatch) -> None:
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
        call_id="c52",
        success=True,
        status="completed",
        result={"offers": [{"seller": "A"}], "semantic_success": True, "semantic_score": 1.0},
        observation={"visible_ui_refs": ["offers"], "current_url": "https://example.com"},
    )
    resp.mark_completed(success=True)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: _CaptureHandExecutor(resp))

    step = Step(step_id="s1", action="Extract", capability="web.extract", parameters={"instruction": "extract offers"}, max_retries=1)
    plan = Plan(plan_id="p1", goal="Extract offers", steps=[step])
    state = _enabled_state()
    state["plan"] = plan
    state["current_observation"] = {"visible_ui_refs": ["offers"], "page_url": "https://example.com"}

    update = await node(state)
    last = update["last_result"]
    for field in (
        "skill_extraction_summary",
        "skill_admission_summary",
        "skill_retrieval_summary",
        "skill_reuse_summary",
        "skill_composition_summary",
        "api_synthesis_summary",
    ):
        assert isinstance(last.get(field), dict), field

    memory_context = state.get("memory_context") or {}
    assert isinstance(memory_context.get("skill_library_registry_phase52"), dict)
    assert isinstance(memory_context.get("skill_library_phase52_runtime"), dict)
    assert isinstance(memory_context.get("skill_extraction_summary_verbose"), dict)
    assert isinstance(memory_context.get("skill_retrieval_summary_verbose"), dict)


def test_executor_phase52_payload_merge_and_parseback_contract() -> None:
    result = ExecutionResult(call_id="c52-merge", success=True)
    result.skill_extraction_summary = {"totals": {"candidate_skill_count": 2}}
    result.skill_admission_summary = {"totals": {"active_count": 1}}
    result.skill_retrieval_summary = {"decision": {"selected_skill_id": "skill_x"}}
    result.skill_reuse_summary = {"binding_success": True}
    result.skill_composition_summary = {"composition_valid": False}
    result.api_synthesis_summary = {"synthesis_applied": False, "contract_verification_status": "unknown_contract"}
    merged = ExecutorNode._merge_semantic_fields_into_payload(payload={"ok": True}, execution_result=result)
    assert merged["skill_extraction_summary"]["totals"]["candidate_skill_count"] == 2
    assert merged["skill_admission_summary"]["totals"]["active_count"] == 1
    assert merged["skill_retrieval_summary"]["decision"]["selected_skill_id"] == "skill_x"

    class _DummyResult:
        error = None

    if hasattr(ExecutorNode, "_execution_result_from_payload_for_replay"):
        synthetic = ExecutorNode._execution_result_from_payload_for_replay(_DummyResult(), merged)
        assert getattr(synthetic, "skill_extraction_summary", None)
        assert getattr(synthetic, "api_synthesis_summary", None)


def test_executor_phase52_execution_record_contract_fields_exist() -> None:
    from datetime import UTC, datetime

    rec = ExecutionRecord(step_id="s", capability="web.wait", parameters={}, started_at=datetime.now(UTC))
    for field in (
        "skill_extraction_summary",
        "skill_admission_summary",
        "skill_retrieval_summary",
        "skill_reuse_summary",
        "skill_composition_summary",
        "api_synthesis_summary",
    ):
        assert hasattr(rec, field)

