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


def _state() -> dict:
    state = create_initial_state('sess-p55-exec', 'user-p55-exec', 'Extract list', 'job_apply')
    state['task_status'] = TaskStatus.EXECUTING
    state['user_preferences']['observation_fabric_phase55'] = {
        'enabled': True,
        'rollout_mode': 'advisory',
        'capture_policy': {
            'repeated_capture_strategy': 'bounded',
            'repeated_capture_count': 2,
            'payload_max_bytes': 1200,
            'payload_max_list_items': 4,
            'payload_max_str_chars': 96,
        },
    }
    state['user_preferences']['state_sufficiency_phase54'] = {'enabled': True, 'rollout_mode': 'advisory'}
    state['memory_context'] = {}
    return state


@pytest.mark.asyncio
async def test_executor_phase55_attaches_observation_summary_and_phase54_can_coexist(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _trust_ok(*_a, **_k):
        return True, None

    async def _no_policies(*_a, **_k):
        return None

    from aria.core.trust.integration import TrustGate

    monkeypatch.setattr(TrustGate, 'check_execution', _trust_ok)
    node = ExecutorNode()
    monkeypatch.setattr(node, '_evaluate_policies', _no_policies)
    monkeypatch.setattr(node._core, 'enforce_runtime_destination', lambda **_k: DomainGuardResult(allowed=True))
    monkeypatch.setattr(executor_module, 'get_hand', lambda: None)

    resp = ExecutionResult(
        call_id='c55',
        success=True,
        status='completed',
        result={'rows': [], 'result_count': 0, 'skeleton_count': 3, 'repeated_capture_consistency': 0.0, 'observation_age_ms': 100, 'links': [{'href': 'https://e/x'}]},
        observation={'visible_ui_refs': ['results'], 'current_url': 'https://example.com/search'},
    )
    resp.mark_completed(success=True)
    monkeypatch.setattr(executor_module, 'get_hand_executor', lambda: _CaptureHandExecutor(resp))

    state = _state()
    step = Step(step_id='s1', action='Extract', capability='web.extract', parameters={'instruction': 'extract rows'}, max_retries=1)
    state['plan'] = Plan(plan_id='p55', goal='Extract list', steps=[step])
    state['current_observation'] = {'page_url': 'https://example.com/search', 'title': 'Search'}

    update = await node(state)
    last = update['last_result']
    assert isinstance(last.get('observation_fabric_summary'), dict)
    assert isinstance(last.get('state_sufficiency_summary'), dict)
    runtime = ((state.get('memory_context') or {}).get('observation_fabric_phase55_runtime')) or {}
    assert runtime.get('environment_family') in {'web', 'generic'}


def test_executor_phase55_payload_merge_and_parseback_contract() -> None:
    result = ExecutionResult(call_id='c55-merge', success=True)
    result.observation_fabric_summary = {
        'summary_schema_version': 'phase55.observation_fabric.summary.v1',
        'environment_family': 'web',
        'bundle_fingerprint': 'fp55',
        'signal_values': {'result_count': 0, 'skeleton_count': 4},
        'stability': {'consistency_score': 0.1, 'convergence_verdict': 'unstable'},
    }
    merged = ExecutorNode._merge_semantic_fields_into_payload(payload={'ok': True}, execution_result=result)
    assert merged['observation_fabric_summary']['bundle_fingerprint'] == 'fp55'

    dummy_step = type('S', (), {'step_id': 'x'})()
    out = executor_module.ExecutorNode._classify_capability_result_unified_failure(  # type: ignore[misc]
        state=create_initial_state('s','u','g','job_apply'),
        step=dummy_step,
        result=executor_module.CapabilityResult(success=False, data=merged, error='x'),
        planner_context=None,
    )
    assert out is not None


def test_executor_phase55_execution_record_contract_field_exists() -> None:
    from datetime import UTC, datetime

    rec = ExecutionRecord(step_id='s', capability='web.wait', parameters={}, started_at=datetime.now(UTC))
    assert hasattr(rec, 'observation_fabric_summary')
