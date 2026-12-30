from __future__ import annotations

from datetime import UTC, datetime

import pytest

import aria.core.brain.nodes.executor as executor_module
from aria.core.brain.executor_core import ExecutorCore
from aria.core.brain.nodes.executor import ExecutorNode
from aria.core.brain.state import ExecutionRecord, Plan, Step, TaskStatus, create_initial_state
from aria.core.schemas.execution import (
    ErrorCategory,
    ExecutionConfig,
    ExecutionError,
    ExecutionResult,
)


class _DummyError:
    def __init__(self, message: str) -> None:
        self.message = message


class _DummyExecutionResult:
    def __init__(
        self,
        *,
        success: bool,
        result: dict | None = None,
        error: str | None = None,
        observation=None,  # noqa: ANN001
    ) -> None:
        self.success = success
        self.result = result or {}
        self.error = _DummyError(error) if error else None
        self.observation = observation


class _CaptureHandExecutor:
    def __init__(self, response: _DummyExecutionResult) -> None:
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
        raise AssertionError("Hand executor should not be called for invalid/unknown capability")


class _DummyCapabilityResult:
    def __init__(
        self, *, success: bool, error: str | None = None, data: dict | None = None
    ) -> None:
        self.success = success
        self.error = error
        self.data = data or {}


class _CaptureBrainHand:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict, dict]] = []

    async def execute(self, capability, parameters, context):  # noqa: ANN001
        self.calls.append((str(capability), dict(parameters or {}), dict(context or {})))
        return _DummyCapabilityResult(success=True, data={})


@pytest.mark.asyncio
async def test_executor_uses_execution_config_not_step_parameters(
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

    hand = _CaptureHandExecutor(_DummyExecutionResult(success=True, result={"ok": True}))
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    step = Step(
        step_id="s1",
        action="Click CTA",
        capability="web.click",
        parameters={"text": "Continue", "timeout": 1, "retry_count": 99},
        execution_config=ExecutionConfig(timeout_ms=42_000, retry_count=7),
    )
    plan = Plan(plan_id="p1", goal="Continue flow", steps=[step])

    state = create_initial_state("sess-exec-1", "user-1", "Continue flow", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}

    update = await node(state)

    assert update["task_status"] == TaskStatus.COMPLETED
    assert hand.last_call is not None
    assert hand.last_call.execution_config.timeout_ms == 42_000
    assert hand.last_call.execution_config.retry_count == 7


@pytest.mark.asyncio
async def test_executor_validation_failure_returns_validation_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _trust_ok(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return True, None

    from aria.core.trust.integration import TrustGate  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)
    node = ExecutorNode()

    step = Step(
        step_id="s1",
        action="Navigate with invalid payload",
        capability="web.navigate",
        parameters={},  # invalid: url is required
        max_retries=1,
    )
    plan = Plan(plan_id="p2", goal="Go", steps=[step])

    state = create_initial_state("sess-exec-2", "user-2", "Go", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["plan_attempts"] = 1
    state["max_plan_attempts"] = 1
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}

    update = await node(state)

    assert update["task_status"] == TaskStatus.FAILED
    assert update["error_code"] == "invalid_params"
    assert update["last_result"]["error"]["category"] == "validation"


@pytest.mark.asyncio
async def test_executor_rejects_unknown_capability_before_dispatch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _trust_ok(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return True, None

    from aria.core.trust.integration import TrustGate  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)
    node = ExecutorNode()
    hand = _UnexpectedHandExecutor()
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)

    step = Step(
        step_id="s1",
        action="Unknown action",
        capability="web.nonexistent_capability",
        parameters={},
        max_retries=1,
    )
    plan = Plan(plan_id="p-unknown", goal="Unknown", steps=[step])
    state = create_initial_state("sess-exec-unknown", "user-unknown", "Unknown", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["plan_attempts"] = 1
    state["max_plan_attempts"] = 1
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}

    update = await node(state)

    assert update["task_status"] == TaskStatus.FAILED
    assert update["error_code"] == "unknown_capability"
    assert hand.called is False


@pytest.mark.asyncio
async def test_executor_runtime_domain_guard_blocks_local_resource(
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

    hand = _CaptureHandExecutor(
        _DummyExecutionResult(
            success=True,
            result={"ok": True},
            observation={"current_url": "file:///etc/passwd"},
        ),
    )
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    step = Step(
        step_id="s1",
        action="Navigate",
        capability="web.navigate",
        parameters={"url": "https://example.com"},
        max_retries=1,
    )
    plan = Plan(plan_id="p3", goal="Open example.com", steps=[step])

    state = create_initial_state("sess-exec-3", "user-3", "Open example.com", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["plan_attempts"] = 1
    state["max_plan_attempts"] = 1
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}

    update = await node(state)

    assert update["task_status"] == TaskStatus.FAILED
    assert "Blocked scheme" in str(update["error"])


def test_executor_runtime_domain_guard_ignores_about_blank_runtime_url() -> None:
    core = ExecutorCore()
    result = core.enforce_runtime_destination(
        domain="job_apply",
        capability="web.navigate",
        result_payload={"current_url": "about:blank"},
        runtime_url="about:blank",
        approved_domains=[],
        automation_mode=False,
    )
    assert result.allowed is True


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "runtime_url",
    [
        "http://localhost:8080/private",
        "http://169.254.169.254/latest/meta-data/",
    ],
)
async def test_executor_runtime_domain_guard_blocks_local_hosts_from_observation(
    monkeypatch: pytest.MonkeyPatch,
    runtime_url: str,
) -> None:
    async def _trust_ok(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return True, None

    async def _no_policies(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    from aria.core.trust.integration import TrustGate  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)
    node = ExecutorNode()
    monkeypatch.setattr(node, "_evaluate_policies", _no_policies)

    hand = _CaptureHandExecutor(
        _DummyExecutionResult(
            success=True,
            result={"status": "ok"},
            observation={"current_url": runtime_url},
        ),
    )
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    step = Step(
        step_id="s1",
        action="Click",
        capability="web.click",
        parameters={"text": "Continue"},
        max_retries=1,
    )
    plan = Plan(plan_id="p4", goal="Continue", steps=[step])

    state = create_initial_state("sess-exec-4", "user-4", "Continue", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["plan_attempts"] = 1
    state["max_plan_attempts"] = 1
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}

    update = await node(state)

    assert update["task_status"] == TaskStatus.FAILED
    assert "Blocked local/metadata host" in str(update["error"])


@pytest.mark.asyncio
async def test_executor_promotes_hand_block_details_into_human_gate_payload(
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
    monkeypatch.setattr(node._core, "should_default_require_human", lambda **_kwargs: False)

    blocked = ExecutionResult(
        call_id="call-blocked-1",
        success=False,
        status="blocked",
        error=ExecutionError(
            code="TRUST_REQUIRES_JUDGE",
            message="Low-trust high-risk action requires judge approval",
            recoverable=False,
            category=ErrorCategory.PERMISSION,
            details={
                "safety_decision": "require_human",
                "error_code": "trust_requires_human",
                "hitl_request": {
                    "request_id": "hand_req_1",
                    "reason": "trust_requires_human",
                    "context": {"step_id": "s1", "capability": "web.navigate"},
                    "timeout_seconds": 300,
                    "user_explanation": "Approval required",
                    "action_summary": "Navigate",
                    "risk_description": "Trust guard",
                    "if_approved": "Proceed",
                    "if_rejected": "Stop",
                },
            },
        ),
        result={"evidence_pack": {"status": "blocked"}},
    )
    blocked.mark_completed(success=False)
    hand = _CaptureHandExecutor(blocked)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    step = Step(
        step_id="s1",
        action="Navigate",
        capability="web.navigate",
        parameters={"url": "https://example.com"},
        max_retries=2,
    )
    plan = Plan(plan_id="p-blocked", goal="Navigate", steps=[step])
    state = create_initial_state("sess-blocked", "user-blocked", "Navigate", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}

    update = await node(state)

    assert update["task_status"] == TaskStatus.WAITING_HUMAN
    assert update["hitl_request"].reason == "trust_requires_human"
    assert update["hitl_request"].context.get("capability") == "web.navigate"


@pytest.mark.asyncio
async def test_executor_applies_step_scoped_human_approval_to_call_metadata(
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
    monkeypatch.setattr(node._core, "should_default_require_human", lambda **_kwargs: False)

    hand = _CaptureHandExecutor(_DummyExecutionResult(success=True, result={"ok": True}))
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    step = Step(
        step_id="s1",
        action="Navigate",
        capability="web.navigate",
        parameters={"url": "https://example.com"},
        max_retries=2,
    )
    plan = Plan(plan_id="p-approve", goal="Navigate", steps=[step])
    state = create_initial_state("sess-approve", "user-approve", "Navigate", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}
    state["hitl_response"] = {
        "action": "approve",
        "_hitl_reason": "trust_requires_human",
        "_hitl_step_id": "s1",
        "_hitl_capability": "web.navigate",
    }

    update = await node(state)

    assert update["task_status"] == TaskStatus.COMPLETED
    assert hand.last_call is not None
    metadata = dict(hand.last_call.context.metadata or {})
    assert metadata.get("judge_approved") is True
    assert metadata.get("phase2_approved") is True
    assert metadata.get("recent_human_approval") is True


@pytest.mark.asyncio
async def test_executor_does_not_treat_reasoner_uncertainty_as_safety_approval(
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
    monkeypatch.setattr(node._core, "should_default_require_human", lambda **_kwargs: False)

    hand = _CaptureHandExecutor(_DummyExecutionResult(success=True, result={"ok": True}))
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    step = Step(
        step_id="s1",
        action="Navigate",
        capability="web.navigate",
        parameters={"url": "https://example.com"},
        max_retries=2,
    )
    plan = Plan(plan_id="p-reasoner-hitl", goal="Navigate", steps=[step])
    state = create_initial_state(
        "sess-reasoner-hitl", "user-reasoner-hitl", "Navigate", "job_apply"
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}
    state["hitl_response"] = {
        "action": "approve",
        "_hitl_reason": "reasoner_uncertainty",
        "_hitl_step_id": "s1",
        "_hitl_capability": "web.navigate",
    }

    update = await node(state)

    assert update["task_status"] == TaskStatus.COMPLETED
    assert hand.last_call is not None
    metadata = dict(hand.last_call.context.metadata or {})
    assert metadata.get("judge_approved") is not True
    assert metadata.get("phase2_approved") is not True


@pytest.mark.asyncio
async def test_executor_auto_approve_marks_phase2_for_automation_mode(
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
    monkeypatch.setattr(node._core, "should_default_require_human", lambda **_kwargs: False)

    hand = _CaptureHandExecutor(_DummyExecutionResult(success=True, result={"ok": True}))
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    step = Step(
        step_id="s1",
        action="Navigate",
        capability="web.navigate",
        parameters={"url": "https://example.com"},
        max_retries=2,
    )
    plan = Plan(plan_id="p-auto-approve", goal="Navigate", steps=[step])
    state = create_initial_state("sess-auto-approve", "user-auto-approve", "Navigate", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["automation_mode"] = True
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}

    update = await node(state)

    assert update["task_status"] == TaskStatus.COMPLETED
    assert hand.last_call is not None
    metadata = dict(hand.last_call.context.metadata or {})
    assert metadata.get("judge_approved") is True
    assert metadata.get("phase2_approved") is True
    assert metadata.get("approval_source") == "auto_approve"
    # Auto approvals are runtime-scoped and should not be consumed as HITL one-shot nonces.
    assert update.get("consumed_hitl_approval_nonces") in (None, [])


@pytest.mark.asyncio
async def test_executor_propagates_semantic_failure_signal_without_changing_success(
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

    execution_result = ExecutionResult(
        call_id="call-semantic-empty",
        success=True,
        status="completed",
        result={"offers": []},
    )
    execution_result.mark_completed(success=True)

    hand = _CaptureHandExecutor(execution_result)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    step = Step(
        step_id="s-semantic",
        action="Extract",
        capability="web.extract",
        parameters={"instruction": "extract offers"},
        max_retries=1,
    )
    plan = Plan(plan_id="p-semantic", goal="Extract offers", steps=[step])

    state = create_initial_state("sess-semantic", "user-semantic", "Extract offers", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}

    update = await node(state)

    assert update["task_status"] == TaskStatus.COMPLETED
    assert update["last_result"]["semantic_success"] is False
    assert update["last_result"]["semantic_reason"] == "structured_output_empty"
    assert update["last_result"]["semantic_score"] == 0.0
    assert update["last_result"]["unified_failure_type"] == "semantic_empty_success"
    assert isinstance(update["last_result"]["structured_observation"], dict)
    assert isinstance(update["last_result"]["structure_representation"], dict)
    assert isinstance(update["last_result"]["inferred_schema"], dict)


@pytest.mark.asyncio
async def test_brain_capability_success_can_carry_semantic_failure_signal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    node = ExecutorNode()

    async def _dispatch(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return {"offers": [], "jsonl_path": "data/temp/offers.jsonl"}

    monkeypatch.setattr(node, "_dispatch_brain_capability", _dispatch)

    step = Step(
        step_id="s-brain-semantic",
        action="Extract offers",
        capability="brain.extract_and_persist_offers",
        parameters={},
        max_retries=1,
    )
    plan = Plan(plan_id="p-brain-semantic", goal="Extract offers", steps=[step])
    state = create_initial_state("sess-brain-sem", "user-brain-sem", "Extract offers", "generic")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan

    update = await node._execute_brain_capability(  # noqa: SLF001
        state=state,
        plan=plan,
        step=step,
        todo_list=[],
        todo_revision=0,
    )

    assert update["last_result"]["semantic_success"] is False
    assert update["last_result"]["semantic_reason"] == "structured_output_empty"
    assert update["last_result"]["unified_failure_type"] == "semantic_empty_success"
    assert update["task_status"] == TaskStatus.COMPLETED


@pytest.mark.asyncio
async def test_brain_write_excel_projects_artifacts_into_state_update(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    node = ExecutorNode()

    async def _dispatch(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return {
            "excel_path": "C:/tmp/digikala_s25_ultra_sellers.xlsx",
            "excel_sha256": "abc123",
            "rows": 3,
        }

    monkeypatch.setattr(node, "_dispatch_brain_capability", _dispatch)

    step = Step(
        step_id="s-brain-excel",
        action="Write Excel",
        capability="brain.write_excel",
        parameters={},
        max_retries=1,
    )
    plan = Plan(plan_id="p-brain-excel", goal="Write excel", steps=[step])
    state = create_initial_state("sess-brain-excel", "user-brain-excel", "Write excel", "generic")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan

    update = await node._execute_brain_capability(  # noqa: SLF001
        state=state,
        plan=plan,
        step=step,
        todo_list=[],
        todo_revision=0,
    )

    assert update["task_status"] == TaskStatus.COMPLETED
    assert update["excel_absolute_path"] == "C:/tmp/digikala_s25_ultra_sellers.xlsx"
    assert update["excel_sha256"] == "abc123"
    assert update["last_result"]["excel_path"] == "C:/tmp/digikala_s25_ultra_sellers.xlsx"


@pytest.mark.asyncio
async def test_executor_additively_propagates_unified_failure_to_event_and_learning(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _trust_ok(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return True, None

    async def _no_policies(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    import aria.core.learning.lessons as lessons_module  # noqa: PLC0415
    from aria.core.trust.integration import TrustGate  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)
    node = ExecutorNode()
    monkeypatch.setattr(node, "_evaluate_policies", _no_policies)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    captured_events: list[tuple[object, dict]] = []
    captured_learning: list[dict] = []

    async def _emit(event_type, payload):  # noqa: ANN001
        captured_events.append((event_type, dict(payload)))

    def _append_learning_event(*, path, payload):  # noqa: ANN001
        _ = path
        captured_learning.append(dict(payload))

    monkeypatch.setattr(node, "_emit_event", _emit)
    monkeypatch.setattr(lessons_module, "append_learning_event", _append_learning_event)

    execution_result = ExecutionResult(
        call_id="call-unified-event",
        success=False,
        status="failed",
        error=None,
        result={"anti_bot_detected": True, "status": 403},
    )
    execution_result.mark_completed(success=False)
    hand = _CaptureHandExecutor(execution_result)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)

    async def _fake_capture_failure_screenshot(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    monkeypatch.setattr(node, "_capture_failure_screenshot", _fake_capture_failure_screenshot)

    async def _no_sleep(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    monkeypatch.setattr(executor_module.asyncio, "sleep", _no_sleep)

    step = Step(
        step_id="s-unified-event",
        action="Extract",
        capability="web.extract",
        parameters={"instruction": "extract"},
        max_retries=1,
    )
    plan = Plan(plan_id="p-unified-event", goal="Extract", steps=[step])
    state = create_initial_state("sess-unified", "user-unified", "Extract", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["plan_attempts"] = 1
    state["max_plan_attempts"] = 1
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}

    update = await node(state)

    assert update["task_status"] == TaskStatus.FAILED
    history = state["execution_history"]
    assert history[-1].unified_failure_type is not None
    assert history[-1].unified_failure_type.value == "external_block"

    step_completed_events = [
        payload
        for event_type, payload in captured_events
        if str(event_type).endswith("BRAIN_STEP_COMPLETED")
    ]
    assert step_completed_events
    assert step_completed_events[-1]["unified_failure_type"] == "external_block"

    action_events = [p for p in captured_learning if p.get("type") == "action_correlation"]
    assert action_events
    assert action_events[-1]["result"]["unified_failure_type"] == "external_block"


@pytest.mark.asyncio
async def test_executor_additively_propagates_structural_fields_and_drift_to_history_and_learning(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _trust_ok(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return True, None

    async def _no_policies(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    import aria.core.learning.lessons as lessons_module  # noqa: PLC0415
    from aria.core.brain.structural_intelligence import extract_structure, observe  # noqa: PLC0415
    from aria.core.trust.integration import TrustGate  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)
    node = ExecutorNode()
    monkeypatch.setattr(node, "_evaluate_policies", _no_policies)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    captured_learning: list[dict] = []

    def _append_learning_event(*, path, payload):  # noqa: ANN001
        _ = path
        captured_learning.append(dict(payload))

    monkeypatch.setattr(lessons_module, "append_learning_event", _append_learning_event)

    execution_result = ExecutionResult(
        call_id="call-structural",
        success=True,
        status="completed",
        result={
            "offers": [
                {"sku": "a", "price": 10, "seller": "S1"},
                {"sku": "b", "price": 12, "seller": "S2"},
            ],
        },
        observation={"visible_ui_refs": ["offers", "cta"]},
    )
    execution_result.mark_completed(success=True)
    hand = _CaptureHandExecutor(execution_result)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)

    step = Step(
        step_id="s-structural",
        action="Extract",
        capability="web.extract",
        parameters={"instruction": "extract offers"},
        max_retries=1,
    )
    plan = Plan(plan_id="p-structural", goal="Extract offers", steps=[step])

    state = create_initial_state(
        "sess-structural", "user-structural", "Extract offers", "job_apply"
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}
    prev_raw = observe(
        {
            "capability": "web.extract",
            "domain": "job_apply",
            "success": True,
            "result": {"offers": [{"sku": "a", "price": 10}]},
            "observation": {"visible_ui_refs": ["offers"]},
        }
    )
    prev_structure = extract_structure(prev_raw)
    state["last_result"] = {"structure_representation": prev_structure.model_dump(mode="json")}

    update = await node(state)

    assert update["task_status"] == TaskStatus.COMPLETED
    last_result = update["last_result"]
    assert isinstance(last_result.get("structured_observation"), dict)
    assert isinstance(last_result.get("structure_representation"), dict)
    assert isinstance(last_result.get("inferred_schema"), dict)
    assert isinstance(last_result.get("drift_report"), dict)
    assert isinstance(last_result.get("pre_action_state"), dict)
    assert isinstance(last_result.get("post_action_state"), dict)
    assert isinstance(last_result.get("state_diff_report"), dict)
    assert last_result["structured_observation"]["domain"] == "web"
    assert last_result["state_diff_report"]["effect_occurred"] is True

    history = state["execution_history"]
    assert history[-1].result is not None
    assert "structure_representation" in history[-1].result
    assert history[-1].drift_report is not None
    assert history[-1].state_diff_report is not None
    assert history[-1].drift_report.changed is True

    action_events = [p for p in captured_learning if p.get("type") == "action_correlation"]
    assert action_events
    assert isinstance(action_events[-1]["result"]["data"].get("structured_observation"), dict)
    assert isinstance(action_events[-1]["result"]["data"].get("drift_report"), dict)
    assert isinstance(action_events[-1]["result"]["data"].get("state_diff_report"), dict)
    assert action_events[-1]["result"]["observable_effect_occurred"] is True


def test_append_learning_outcome_event_includes_structural_summary_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import aria.core.learning.lessons as lessons_module  # noqa: PLC0415

    captured: list[dict] = []

    def _append_learning_event(*, path, payload):  # noqa: ANN001
        _ = path
        captured.append(dict(payload))

    monkeypatch.setattr(lessons_module, "append_learning_event", _append_learning_event)
    state = create_initial_state("sess-learn-struct", "user-learn-struct", "Goal", "generic")

    ExecutorNode._append_learning_outcome_event(  # noqa: SLF001
        state=state,
        capability="brain.extract_and_persist_offers",
        success=True,
        error_text=None,
        result_payload={
            "unified_failure_type": "none",
            "semantic_success": True,
            "semantic_reason": None,
            "structured_observation": {"domain": "web"},
            "structure_representation": {"summary": {"top_affinity": "list"}},
            "inferred_schema": {"domain_hints": ["list"]},
            "drift_report": {"drift_kind": "none", "significance_score": 0.0},
            "state_diff_report": {
                "effect_occurred": False,
                "diff_type": "cli",
                "significance_score": 0.0,
            },
        },
    )

    assert captured
    payload = captured[-1]
    assert payload["type"] == "capability_outcome"
    assert payload["structural_observation_domain"] == "web"
    assert payload["structural_top_affinity"] == "list"
    assert payload["structural_domain_hints"] == ["list"]
    assert payload["structural_drift_kind"] == "none"
    assert payload["structural_drift_significance"] == 0.0
    assert payload["observable_effect_occurred"] is False
    assert payload["observable_state_diff_type"] == "cli"
    assert payload["observable_state_diff_significance"] == 0.0


@pytest.mark.asyncio
async def test_executor_additively_propagates_world_model_fields_to_history_payload_and_memory(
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
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    execution_result = ExecutionResult(
        call_id="call-world-model",
        success=True,
        status="completed",
        result={"offers": [{"sku": "x", "seller": "S1", "price": 10}]},
        observation={"visible_ui_refs": ["offers", "cta"]},
    )
    execution_result.mark_completed(success=True)
    hand = _CaptureHandExecutor(execution_result)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)

    step = Step(
        step_id="s-world-model",
        action="Extract offers",
        capability="web.extract",
        parameters={"instruction": "extract offers"},
        max_retries=1,
    )
    plan = Plan(plan_id="p-world-model", goal="Extract offers", steps=[step])
    state = create_initial_state(
        "sess-world-model", "user-world-model", "Extract offers", "job_apply"
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "visible_ui_refs": ["offers"]}
    state["memory_context"] = {
        "world_memory": {
            "transitions": [
                {
                    "domain": "web",
                    "pre_state": {
                        "domain": "web",
                        "state_fingerprint": "s0",
                        "affordance_signature": "a",
                    },
                    "action": {
                        "kind": "capability",
                        "capability": "web.extract",
                        "parameters_fingerprint": "fp",
                    },
                    "post_state": {
                        "domain": "web",
                        "state_fingerprint": "s1",
                        "affordance_signature": "b",
                    },
                    "state_diff_report": {
                        "diff_type": "web",
                        "effect_occurred": True,
                        "domain_hint": "web",
                    },
                    "semantic_success": True,
                    "unified_failure_type": "none",
                }
            ]
        }
    }

    update = await node(state)

    assert update["task_status"] == TaskStatus.COMPLETED
    last_result = update["last_result"]
    assert isinstance(last_result.get("predicted_trajectory_scores"), list)
    assert isinstance(last_result.get("world_model_delta_summary"), dict)
    assert "transition_count" in last_result["world_model_delta_summary"]
    history = state["execution_history"]
    assert history[-1].world_model_delta_summary is not None
    assert isinstance(history[-1].predicted_trajectory_scores, list)
    assert isinstance((state.get("memory_context") or {}).get("world_memory"), dict)
    runtime_advisory = (state.get("memory_context") or {}).get("world_model_advisory_runtime")
    assert isinstance(runtime_advisory, dict)
    assert isinstance(runtime_advisory.get("predicted_trajectory_scores"), list)


@pytest.mark.asyncio
async def test_executor_adaptive_policy_can_branch_to_alternate_action(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _trust_ok(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return True, None

    async def _no_policies(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    from aria.core.brain.world_memory import append_transition  # noqa: PLC0415
    from aria.core.trust.integration import TrustGate  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)
    node = ExecutorNode()
    monkeypatch.setattr(node, "_evaluate_policies", _no_policies)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    execution_result = ExecutionResult(
        call_id="call-adaptive-branch",
        success=True,
        status="completed",
        result={"offers": [{"sku": "x"}]},
        observation={"visible_ui_refs": ["offers"]},
    )
    execution_result.mark_completed(success=True)
    hand = _CaptureHandExecutor(execution_result)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)

    store = None
    for _ in range(3):
        store = append_transition(
            store,
            state={
                "domain": "web",
                "state_fingerprint": "s0",
                "primary_signature": "s0",
                "affordance_signature": "a",
            },
            action={"capability": "web.extract", "parameters": {"instruction": "extract offers"}},
            next_state={
                "domain": "web",
                "state_fingerprint": "s1",
                "primary_signature": "s1",
                "affordance_signature": "b",
            },
            diff_report={"diff_type": "web", "effect_occurred": True, "domain_hint": "web"},
            semantic_success=True,
            unified_failure_type="none",
        )
    for _ in range(2):
        store = append_transition(
            store,
            state={
                "domain": "web",
                "state_fingerprint": "s0",
                "primary_signature": "s0",
                "affordance_signature": "a",
            },
            action={"capability": "web.wait", "parameters": {"seconds": 1}},
            next_state={
                "domain": "web",
                "state_fingerprint": "s0",
                "primary_signature": "s0",
                "affordance_signature": "a",
            },
            diff_report={"diff_type": "web", "effect_occurred": False, "domain_hint": "web"},
            semantic_success=False,
            unified_failure_type="semantic_empty_success",
        )

    step = Step(
        step_id="s-adapt-branch",
        action="Wait before extraction",
        capability="web.wait",
        parameters={"seconds": 1},
        max_retries=1,
    )
    plan = Plan(plan_id="p-adapt-branch", goal="Extract offers", steps=[step])
    state = create_initial_state(
        "sess-adapt-branch", "user-adapt-branch", "Extract offers", "job_apply"
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "visible_ui_refs": ["offers"]}
    state["user_preferences"]["adaptive_model_based_planning"] = {
        "enabled": True,
        "mode": "active",
        "thresholds": {
            "alternate_path_min_score_delta": 0.01,
            "replan_risk": 0.99,
            "wait_human_risk": 1.1,
            "abort_risk": 1.2,
        },
    }
    state["memory_context"] = {
        "world_memory": store,
        "adaptive_decision": {
            "ranked_plan_list": [
                {
                    "candidate_id": "planner_alt_1",
                    "score": 2.0,
                    "action_sequence": [
                        {
                            "kind": "capability",
                            "capability": "web.extract",
                            "parameters": {"instruction": "extract offers"},
                        }
                    ],
                }
            ]
        },
    }

    update = await node(state)

    assert update["task_status"] == TaskStatus.COMPLETED
    assert hand.last_call is not None
    assert hand.last_call.capability == "web.extract"
    assert isinstance(update["last_result"].get("adaptive_decision_summary"), dict)
    assert update["last_result"]["adaptive_decision_summary"]["selected_capability"] in {
        "web.extract",
        "web.wait",
    }


@pytest.mark.asyncio
async def test_executor_adaptive_policy_blocks_incompatible_web_agent_downgrade(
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
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    execution_result = ExecutionResult(
        call_id="call-adaptive-agent",
        success=True,
        status="completed",
        result={"current_url": "https://www.digikala.com/"},
        observation={"current_url": "https://www.digikala.com/"},
    )
    execution_result.mark_completed(success=True)
    hand = _CaptureHandExecutor(execution_result)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)

    step = Step(
        step_id="s-adapt-agent",
        action="Search target product",
        capability="web.agent",
        parameters={"instruction": "find exact product"},
        max_retries=1,
    )
    plan = Plan(plan_id="p-adapt-agent", goal="Find target product", steps=[step])
    state = create_initial_state(
        "sess-adapt-agent",
        "user-adapt-agent",
        "Find target product on https://www.digikala.com/",
        "job_apply",
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "current_url": "https://www.digikala.com/"}
    state["user_preferences"]["adaptive_model_based_planning"] = {
        "enabled": True,
        "mode": "active",
        "thresholds": {
            "alternate_path_min_score_delta": 0.01,
            "replan_risk": 0.99,
            "wait_human_risk": 1.1,
            "abort_risk": 1.2,
        },
    }
    state["memory_context"] = {
        "adaptive_decision": {
            "ranked_plan_list": [
                {
                    "candidate_id": "planner_alt_nav",
                    "score": 3.0,
                    "action_sequence": [
                        {
                            "kind": "capability",
                            "capability": "web.navigate",
                            "parameters": {"url": "https://digikala.com/"},
                        },
                    ],
                },
            ],
        },
    }

    update = await node(state)

    assert update["task_status"] == TaskStatus.COMPLETED
    assert hand.last_call is not None
    assert hand.last_call.capability == "web.agent"
    summary = update["last_result"].get("adaptive_decision_summary") or {}
    assert summary.get("selected_capability") == "web.agent"
    if summary.get("selected_action") in {
        "simulate_alternative_path",
        "retry_action_with_exploration",
    }:
        assert summary.get("branch_blocked_reason") == "incompatible_capability_transition"


@pytest.mark.asyncio
async def test_executor_adaptive_policy_can_trigger_pre_execution_replan(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _trust_ok(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return True, None

    async def _no_policies(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    from aria.core.brain.world_memory import append_transition  # noqa: PLC0415
    from aria.core.trust.integration import TrustGate  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)
    node = ExecutorNode()
    monkeypatch.setattr(node, "_evaluate_policies", _no_policies)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)
    hand = _UnexpectedHandExecutor()
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)

    store = None
    for _ in range(3):
        store = append_transition(
            store,
            state={
                "domain": "web",
                "state_fingerprint": "s0",
                "primary_signature": "s0",
                "affordance_signature": "a",
            },
            action={"capability": "web.wait", "parameters": {"seconds": 1}},
            next_state={
                "domain": "web",
                "state_fingerprint": "s0",
                "primary_signature": "s0",
                "affordance_signature": "a",
            },
            diff_report={"diff_type": "web", "effect_occurred": False, "domain_hint": "web"},
            semantic_success=False,
            unified_failure_type="external_block",
        )

    step = Step(
        step_id="s-adapt-replan",
        action="Wait",
        capability="web.wait",
        parameters={"seconds": 1},
        max_retries=1,
    )
    plan = Plan(plan_id="p-adapt-replan", goal="Wait", steps=[step])
    state = create_initial_state("sess-adapt-replan", "user-adapt-replan", "Wait", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["plan_attempts"] = 1
    state["max_plan_attempts"] = 3
    state["current_observation"] = {"state": "ready"}
    state["user_preferences"]["adaptive_model_based_planning"] = {
        "enabled": True,
        "mode": "active",
        "thresholds": {
            "replan_risk": 0.7,
            "wait_human_risk": 1.1,
            "abort_risk": 1.2,
            "alternate_path_min_score_delta": 9.0,
        },
    }
    state["memory_context"] = {"world_memory": store}

    update = await node(state)

    assert update["plan"] is None
    assert update["task_status"] == TaskStatus.EXECUTING
    assert update["error_code"] == "adaptive_policy_replan"
    assert hand.called is False


@pytest.mark.asyncio
async def test_executor_resume_directive_mismatch_forces_deterministic_replan() -> None:
    node = ExecutorNode()
    step = Step(
        step_id="s1",
        action="Navigate",
        capability="web.navigate",
        parameters={"url": "https://example.com"},
    )
    plan = Plan(plan_id="p-resume-mismatch", goal="Navigate", steps=[step])
    state = create_initial_state(
        "sess-resume-mismatch", "user-resume-mismatch", "Navigate", "job_apply"
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["resume_directive"] = {
        "target": "executor",
        "step_id": "another-step",
        "capability": "web.navigate",
        "issued_at": "2026-01-01T00:00:00+00:00",
        "nonce": "nonce-1",
    }

    update = await node(state)

    assert update["plan"] is None
    assert update["task_status"] == TaskStatus.EXECUTING
    assert update["error_code"] == "resume_directive_mismatch"
    assert update["resume_directive"] is None


@pytest.mark.asyncio
async def test_executor_consumes_scoped_approval_nonce_one_shot(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    trust_contexts: list[dict] = []

    async def _trust_capture(capability, parameters, context):  # noqa: ANN001
        _ = capability, parameters
        trust_contexts.append(dict(context))
        return True, None

    async def _no_policies(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    from aria.core.trust.integration import TrustGate  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_capture)
    node = ExecutorNode()
    monkeypatch.setattr(node, "_evaluate_policies", _no_policies)
    monkeypatch.setattr(node._core, "should_default_require_human", lambda **_kwargs: False)
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    success_result = ExecutionResult(
        call_id="call-once-shot", success=True, status="completed", result={"ok": True}
    )
    success_result.mark_completed(success=True)
    hand = _CaptureHandExecutor(success_result)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: hand)

    def _build_state(consumed_nonces: list[str]) -> dict:
        step = Step(
            step_id="s1",
            action="Navigate",
            capability="web.navigate",
            parameters={"url": "https://example.com"},
            max_retries=1,
        )
        plan = Plan(plan_id="p-once-shot", goal="Navigate", steps=[step])
        s = create_initial_state("sess-once-shot", "user-once-shot", "Navigate", "job_apply")
        s["task_status"] = TaskStatus.EXECUTING
        s["plan"] = plan
        s["current_observation"] = {"state": "ready", "page_url": "https://example.com"}
        s["hitl_response"] = {
            "action": "approve",
            "_hitl_reason": "trust_requires_human",
            "_hitl_step_id": "s1",
            "_hitl_capability": "web.navigate",
            "request_id": "nonce-once-shot",
        }
        s["consumed_hitl_approval_nonces"] = list(consumed_nonces)
        return s

    first_state = _build_state([])
    first_update = await node(first_state)
    assert first_update["task_status"] == TaskStatus.COMPLETED
    assert "nonce-once-shot" in first_update.get("consumed_hitl_approval_nonces", [])
    assert first_update.get("hitl_response") is None

    second_state = _build_state(["nonce-once-shot"])
    second_update = await node(second_state)
    assert second_update["task_status"] == TaskStatus.COMPLETED

    assert len(trust_contexts) >= 2
    first_ctx = trust_contexts[0]
    second_ctx = trust_contexts[1]
    assert first_ctx.get("phase2_approved") is True
    assert second_ctx.get("phase2_approved") is not True


@pytest.mark.asyncio
async def test_brain_verify_product_page_prefers_runtime_product_match_and_skips_eye(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    node = ExecutorNode()
    state = create_initial_state(
        "sess-verify-fast", "user-verify-fast", "verify product", "job_apply"
    )
    state["last_result"] = {
        "current_url": "https://www.digikala.com/product/dkp-123456/test/",
        "page_title": "Galaxy S25 Ultra",
        "product_match": {
            "match": True,
            "on_product_page": True,
            "reason": "product_target_matched",
            "critical_overlap": 2,
            "model_signature_overlap": 1,
        },
    }

    async def _unexpected_get_eye():  # noqa: ANN202
        raise AssertionError("verify fast-path should not call get_eye")

    import aria.core.eye as eye_module  # noqa: PLC0415

    monkeypatch.setattr(eye_module, "get_eye", _unexpected_get_eye)

    result = await node._brain_verify_product_page(state, step_id="step_3")  # noqa: SLF001

    assert result["verified"] is True
    assert result["url"] == "https://www.digikala.com/product/dkp-123456/test/"
    assert isinstance(result.get("evidence"), dict)
    assert result["evidence"]["source"] == "runtime_product_match"


@pytest.mark.asyncio
async def test_brain_verify_product_page_uses_web_agent_history_product_match(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    node = ExecutorNode()
    state = create_initial_state(
        "sess-verify-history", "user-verify-history", "verify product", "job_apply"
    )
    state["last_result"] = {"status": "unrelated_result"}
    state["execution_history"] = [
        ExecutionRecord(
            step_id="step_2",
            capability="web.agent",
            parameters={"instruction": "open product page"},
            started_at=datetime.now(UTC),
            success=True,
            result={
                "current_url": "https://www.digikala.com/product/dkp-654321/test/",
                "title": "Galaxy S25 Ultra",
                "product_match": {
                    "match": True,
                    "on_product_page": True,
                    "reason": "product_target_matched",
                    "critical_overlap": 3,
                    "model_signature_overlap": 1,
                },
            },
        ),
    ]

    async def _unexpected_get_eye():  # noqa: ANN202
        raise AssertionError(
            "verify fast-path should not call get_eye when history evidence is sufficient"
        )

    import aria.core.eye as eye_module  # noqa: PLC0415

    monkeypatch.setattr(eye_module, "get_eye", _unexpected_get_eye)

    result = await node._brain_verify_product_page(state, step_id="step_3")  # noqa: SLF001

    assert result["verified"] is True
    assert result["url"] == "https://www.digikala.com/product/dkp-654321/test/"
    assert isinstance(result.get("evidence"), dict)
    assert result["evidence"]["source"] == "runtime_product_match"


@pytest.mark.asyncio
async def test_brain_discover_seller_area_auto_approve_marks_phase2_metadata(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    node = ExecutorNode()
    state = create_initial_state(
        "sess-discover-auto", "user-discover-auto", "Find seller area", "job_apply"
    )
    state["automation_mode"] = True
    state["user_preferences"]["auto_approve"] = True

    class _Observation:
        page_url = "https://www.digikala.com/product/dkp-123456/test/"
        page_title = "Galaxy S25 Ultra"
        text_content = "seller list content"

    class _Eye:
        async def observe(self, **_kwargs):  # noqa: ANN003
            return _Observation()

    class _LlmResponse:
        def __init__(self, content: str) -> None:
            self.content = content

    class _LlmClient:
        def __init__(self) -> None:
            self._call_index = 0

        async def generate(self, **_kwargs):  # noqa: ANN003
            self._call_index += 1
            if self._call_index == 1:
                return _LlmResponse(
                    '{"seller_area_visible": false, "suggested_action": {"capability": "web.scroll", "parameters": {"direction": "down", "amount": 600}}, "reason": "scroll for sellers", "confidence": 0.8}',
                )
            return _LlmResponse('{"seller_area_visible": true, "reason": "visible"}')

    async def _get_eye():  # noqa: ANN202
        return _Eye()

    hand = _CaptureBrainHand()

    async def _get_hand():  # noqa: ANN202
        return hand

    import aria.core.eye as eye_module  # noqa: PLC0415
    import aria.core.learning.lessons as lessons_module  # noqa: PLC0415
    import aria.core.llm as llm_module  # noqa: PLC0415

    llm_client = _LlmClient()
    monkeypatch.setattr(eye_module, "get_eye", _get_eye)
    monkeypatch.setattr(llm_module, "get_llm_client", lambda: llm_client)
    monkeypatch.setattr(lessons_module, "append_learning_event", lambda **_kwargs: None)
    monkeypatch.setattr(executor_module, "get_hand", _get_hand)

    result = await node._brain_discover_seller_area(state, step_id="step_4")  # noqa: SLF001

    assert result["seller_area_visible"] is True
    assert hand.calls
    capability, _params, context = hand.calls[0]
    assert capability == "web.scroll"
    metadata = dict((context or {}).get("metadata") or {})
    assert metadata.get("phase2_approved") is True
    assert metadata.get("judge_approved") is True
    assert metadata.get("approval_source") == "auto_approve"


@pytest.mark.asyncio
async def test_brain_discover_seller_area_degrades_in_automation_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    node = ExecutorNode()
    state = create_initial_state(
        "sess-discover-degraded", "user-discover-degraded", "Find seller area", "job_apply"
    )
    state["automation_mode"] = True
    state["user_preferences"]["auto_approve"] = True

    class _Observation:
        page_url = "https://www.digikala.com/product/dkp-123456/test/"
        page_title = "Galaxy S25 Ultra"
        text_content = "no seller section visible"

    class _Eye:
        async def observe(self, **_kwargs):  # noqa: ANN003
            return _Observation()

    class _LlmResponse:
        def __init__(self, content: str) -> None:
            self.content = content

    class _LlmClient:
        async def generate(self, **_kwargs):  # noqa: ANN003
            return _LlmResponse(
                '{"seller_area_visible": false, "suggested_action": {"capability": "web.scroll", "parameters": {"direction": "down", "amount": 600}}, "reason": "scroll for sellers", "confidence": 0.8}',
            )

    async def _get_eye():  # noqa: ANN202
        return _Eye()

    hand = _CaptureBrainHand()
    warnings: list[dict] = []
    learning_events: list[dict] = []

    async def _get_hand():  # noqa: ANN202
        return hand

    async def _emit(event_type, payload):  # noqa: ANN001
        warnings.append({"event_type": str(event_type), "payload": dict(payload)})

    async def _capture_failure(*_args, **_kwargs):  # noqa: ANN001
        return "screenshot-ref-1"

    def _append(*, path, payload):  # noqa: ANN001
        _ = path
        learning_events.append(dict(payload))

    import aria.core.eye as eye_module  # noqa: PLC0415
    import aria.core.learning.lessons as lessons_module  # noqa: PLC0415
    import aria.core.llm as llm_module  # noqa: PLC0415

    monkeypatch.setattr(eye_module, "get_eye", _get_eye)
    monkeypatch.setattr(llm_module, "get_llm_client", lambda: _LlmClient())
    monkeypatch.setattr(lessons_module, "append_learning_event", _append)
    monkeypatch.setattr(executor_module, "get_hand", _get_hand)
    monkeypatch.setattr(node, "_emit_event", _emit)
    monkeypatch.setattr(node, "_capture_failure_screenshot", _capture_failure)

    result = await node._brain_discover_seller_area(state, step_id="step_4")  # noqa: SLF001

    assert result["seller_area_visible"] is False
    assert result["degraded"] is True
    assert result["reason"] == "seller_area_not_found"
    assert result["attempts"] == 5
    assert result["screenshot_ref"] == "screenshot-ref-1"
    assert len(hand.calls) == 5
    assert any(item.get("type") == "seller_area_discovery_degraded" for item in learning_events)
    assert any(item["payload"].get("code") == "seller_area_not_found_degraded" for item in warnings)


@pytest.mark.asyncio
async def test_brain_verify_learning_pipeline_degrades_on_kafka_probe_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    node = ExecutorNode()
    state = create_initial_state("sess-learning-1", "user-learning", "goal", "job_apply")
    warnings: list[dict] = []

    async def _emit(event_type, payload):  # noqa: ANN001
        warnings.append({"event_type": str(event_type), "payload": dict(payload)})

    async def _fail_verify(*, session_id, trace_id, learning_log_path, goal, user_id, last_error):  # noqa: ANN001
        _ = session_id, trace_id, learning_log_path, goal, user_id, last_error
        raise RuntimeError("kafka_learning_verification_failed")

    logged: list[dict] = []

    def _append(*, path, payload):  # noqa: ANN001
        _ = path
        logged.append(dict(payload))

    monkeypatch.setattr(node, "_emit_event", _emit)
    monkeypatch.setattr("aria.core.learning.lessons.verify_learning_pipeline", _fail_verify)
    monkeypatch.setattr("aria.core.learning.lessons.append_learning_event", _append)

    result = await node._brain_verify_learning_pipeline(state, step_id="step_6")  # noqa: SLF001

    assert result["learning_verified"] is False
    assert result["degraded"] is True
    assert result["reason"] == "kafka_learning_verification_failed"
    assert any(item.get("type") == "learning_verification_degraded" for item in logged)
    assert any(
        item["payload"].get("code") == "kafka_learning_verification_failed" for item in warnings
    )


@pytest.mark.asyncio
async def test_brain_verify_learning_pipeline_raises_for_non_kafka_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    node = ExecutorNode()
    state = create_initial_state("sess-learning-2", "user-learning", "goal", "job_apply")

    async def _fail_verify(*, session_id, trace_id, learning_log_path, goal, user_id, last_error):  # noqa: ANN001
        _ = session_id, trace_id, learning_log_path, goal, user_id, last_error
        raise RuntimeError("redis_learning_storage_failed")

    monkeypatch.setattr("aria.core.learning.lessons.verify_learning_pipeline", _fail_verify)

    with pytest.raises(RuntimeError, match="redis_learning_storage_failed"):
        await node._brain_verify_learning_pipeline(state, step_id="step_6")  # noqa: SLF001


async def test_scoped_executor_never_mints_phase2_from_auto_or_generic_response():
    from aria.core.brain.nodes.executor import ExecutorNode
    from aria.core.task_scope import task_runtime_scope

    state = {"session_id": "owner-phase2", "automation_mode": True,
             "user_preferences": {"auto_approve": True}, "hitl_response": {
                 "action": "approve", "_hitl_step_id": "step-1", "_hitl_capability": "web.click",
                 "_hitl_reason": "side_effect_requires_human", "request_id": "prior-generic-review",
             }}
    assert ExecutorNode._derive_human_approval_metadata(state, step_id="step-1", capability="web.click")["phase2_approved"]
    async with task_runtime_scope("owner-phase2", "alice"):
        assert ExecutorNode._derive_human_approval_metadata(state, step_id="step-1", capability="web.click") == {}
        state["hitl_response"] = None
        assert ExecutorNode._derive_human_approval_metadata(state, step_id="step-1", capability="web.click") == {}
