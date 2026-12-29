from __future__ import annotations

from types import SimpleNamespace

import pytest

import aria.core.brain.nodes.executor as executor_module
from aria.core.brain.nodes.executor import ExecutorNode
from aria.core.brain.state import Plan, Step, TaskStatus, create_initial_state
from aria.core.schemas.execution import (
    DecisionContextSummary,
    EvidenceBundleRef,
    ExecutionResult,
    RootCauseFeatures,
)


class _CaptureHandExecutor:
    def __init__(self, response: ExecutionResult) -> None:
        self._response = response
        self.last_call = None

    async def execute(self, call):  # noqa: ANN001
        self.last_call = call
        return self._response


class _FakeLearningIndex:
    def __init__(self) -> None:
        self.rows: list[tuple[str, dict]] = []

    def upsert_evidence_bundle(self, payload: dict) -> None:
        self.rows.append(("evidence", dict(payload)))

    def upsert_decision_context(self, payload: dict) -> None:
        self.rows.append(("decision", dict(payload)))

    def upsert_teacher_critique_consumption(self, payload: dict) -> None:
        self.rows.append(("teacher", dict(payload)))

    def upsert_learning_record(self, payload: dict) -> None:
        self.rows.append(("learning", dict(payload)))

    def upsert_learning_effect_record(self, payload: dict) -> None:
        self.rows.append(("learning_effect", dict(payload)))


@pytest.mark.asyncio
async def test_executor_hand_path_attaches_teacher_trigger_and_linkage(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _trust_ok(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return True, None

    async def _no_policies(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    from aria.core.trust.integration import TrustGate  # noqa: PLC0415
    import aria.core.learning.lessons as lessons_module  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)
    node = ExecutorNode()
    monkeypatch.setattr(node, "_evaluate_policies", _no_policies)

    fake_index = _FakeLearningIndex()
    monkeypatch.setattr(node, "_get_learning_metadata_index", lambda: fake_index)

    captured_learning: list[dict] = []

    def _append_learning_event(*, path, payload):  # noqa: ANN001
        _ = path
        captured_learning.append(dict(payload))

    monkeypatch.setattr(lessons_module, "append_learning_event", _append_learning_event)

    result = ExecutionResult(
        call_id="call-phase56d",
        success=False,
        status="failed",
        result={
            "teacher_request_id": "t_req_phase56",
            "teacher_critique_id": "t_cri_phase56",
            "judge_verdict_id": "j_ver_phase56",
            "teacher_consumed_by_brain": True,
            "teacher_consumed_by_executor_policy": False,
            "teacher_outcome_after_apply": "improved",
            "teacher_applied_suggestion_ids": ["s1"],
        },
    )
    result.mark_completed(success=False)
    result.evidence_bundle_ref = EvidenceBundleRef(
        evidence_bundle_id="evb_phase56d",
        trace_id="trace-phase56d",
        run_id="sess-phase56d",
        step_id="s-phase56d",
        domain="web",
        capability="web.extract",
        capture_stage="after_extract",
        producer="hand.web",
        artifact_paths=[],
        artifact_hashes={},
        artifact_types={},
        redaction_status="redacted",
        evidence_quality_score=0.8,
    )
    result.decision_context_summary = DecisionContextSummary(
        decision_id="dec-phase56d",
        decision_type="candidate_selection",
        selected_option="cand-1",
        selection_confidence=0.42,
        selection_reason_codes=["partial_match"],
    )
    result.root_cause_features = RootCauseFeatures(
        failure_stage="extract",
        failure_type="NO_ROWS",
        deterministic_vs_nondeterministic="unknown",
        readiness_state="unknown",
        effect_observed=False,
        classification_confidence=0.35,
    )

    hand = _CaptureHandExecutor(result)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    step = Step(
        step_id="s-phase56d",
        action="Extract",
        capability="web.extract",
        parameters={"instruction": "extract rows"},
        max_retries=1,
    )
    plan = Plan(plan_id="p-phase56d", goal="Extract rows", steps=[step])

    state = create_initial_state("sess-phase56d", "user-phase56d", "Extract rows", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}
    state["execution_history"] = [
        {
            "step_id": "s-phase56d",
            "capability": "web.extract",
            "error": "no rows extracted from page",
            "root_cause_features": {"failure_type": "NO_ROWS"},
        }
    ]

    update = await node(state)

    assert "error" in update

    history = state["execution_history"]
    rec = history[-1]
    assert isinstance(rec.result, dict)
    assert isinstance(rec.result.get("teacher_trigger_summary"), dict)
    assert rec.result["teacher_trigger_summary"]["should_trigger"] is True
    assert rec.result["teacher_trigger_summary"]["selected_trigger_reason"] == "low_selection_confidence"
    assert rec.result["teacher_trigger_summary"]["teacher_request_id"] == "t_req_phase56"
    assert isinstance(rec.result.get("teacher_critique_consumption"), dict)
    assert rec.result["teacher_critique_consumption"]["teacher_critique_id"] == "t_cri_phase56"
    assert rec.result["teacher_critique_consumption"]["consumed_by_brain"] is True
    assert isinstance(rec.result.get("learning_effect_record"), dict)
    assert rec.result["learning_effect_record"]["learning_source"] == "teacher_judge_runtime"
    assert (rec.result.get("producer_compliance_summary") or {}).get("supports_teacher_trigger_trace") is True
    assert rec.teacher_trigger_summary is not None
    assert rec.teacher_critique_consumption is not None
    assert rec.teacher_trigger_summary.should_trigger is True

    event_types = [p.get("type") for p in captured_learning]
    assert "teacher_trigger_decision" in event_types
    assert "teacher_critique_consumption" in event_types
    assert "learning_effect_record" in event_types
    assert any(kind == "teacher" for kind, _row in fake_index.rows)
    assert any(kind == "learning_effect" for kind, _row in fake_index.rows)


@pytest.mark.asyncio
async def test_executor_phase56_populates_teacher_refs_from_runtime_pipeline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _trust_ok(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return True, None

    async def _no_policies(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    from aria.core.trust.integration import TrustGate  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)
    node = ExecutorNode()
    monkeypatch.setattr(node, "_evaluate_policies", _no_policies)
    monkeypatch.setattr(node, "_get_learning_metadata_index", lambda: _FakeLearningIndex())

    called = {"runtime": 0}

    async def _fake_runtime_refs(**_kwargs):  # noqa: ANN003
        called["runtime"] += 1
        return {
            "teacher_request_id": "t_req_runtime",
            "teacher_critique_id": "t_cri_runtime",
            "judge_verdict_id": "j_ver_runtime",
            "consumed_by_brain": True,
            "consumed_by_executor_policy": True,
            "judge_required": False,
            "outcome_after_apply": "improved",
            "applied_suggestion_ids": ["rule_runtime"],
            "runtime_learning_result": {"applied": True},
            "runtime_trigger_name": "HIGH_IMPACT",
        }

    monkeypatch.setattr(node, "_run_teacher_judge_runtime_phase56", _fake_runtime_refs)

    result = ExecutionResult(
        call_id="call-phase56-runtime",
        success=False,
        status="failed",
        result={},
    )
    result.mark_completed(success=False)
    result.decision_context_summary = DecisionContextSummary(
        decision_id="dec-phase56-runtime",
        decision_type="candidate_selection",
        selected_option="cand-1",
        selection_confidence=0.2,
        selection_reason_codes=["low_confidence"],
    )
    result.root_cause_features = RootCauseFeatures(
        failure_stage="extract",
        failure_type="NO_ROWS",
        deterministic_vs_nondeterministic="unknown",
        readiness_state="unknown",
        effect_observed=False,
        classification_confidence=0.35,
    )

    hand = _CaptureHandExecutor(result)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    step = Step(
        step_id="s-phase56-runtime",
        action="Extract",
        capability="web.extract",
        parameters={"instruction": "extract rows"},
        max_retries=1,
    )
    plan = Plan(plan_id="p-phase56-runtime", goal="Extract rows", steps=[step])

    state = create_initial_state("sess-phase56-runtime", "user-phase56-runtime", "Extract rows", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}

    update = await node(state)

    assert "error" in update
    assert called["runtime"] == 1
    rec = state["execution_history"][-1]
    assert isinstance(rec.result, dict)
    assert rec.result["teacher_critique_consumption"]["teacher_critique_id"] == "t_cri_runtime"
    assert rec.result["teacher_critique_consumption"]["consumed_by_executor_policy"] is True
