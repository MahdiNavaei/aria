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
    state = create_initial_state('sess-p54-exec', 'user-p54-exec', 'Extract list', 'job_apply')
    state['task_status'] = TaskStatus.EXECUTING
    state['user_preferences']['state_sufficiency_phase54'] = {
        'enabled': True,
        'rollout_mode': 'active_guarded',
        'payload_diagnostics_max_bytes': 1200,
        'payload_max_list_items': 4,
        'payload_max_str_chars': 96,
    }
    state['memory_context'] = {}
    return state


@pytest.mark.asyncio
async def test_executor_phase54_attaches_summary_and_runtime_context(monkeypatch: pytest.MonkeyPatch) -> None:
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
        call_id='c54',
        success=True,
        status='completed',
        result={'rows': [], 'result_count': 0, 'skeleton_count': 3, 'repeated_capture_consistency': 0.0, 'observation_age_ms': 100},
        observation={'visible_ui_refs': ['results'], 'current_url': 'https://example.com/search'},
    )
    resp.mark_completed(success=True)
    monkeypatch.setattr(executor_module, 'get_hand_executor', lambda: _CaptureHandExecutor(resp))

    state = _state()
    step = Step(step_id='s1', action='Extract', capability='web.extract', parameters={'instruction': 'extract rows'}, max_retries=1)
    state['plan'] = Plan(plan_id='p54', goal='Extract list', steps=[step])
    state['current_observation'] = {'page_url': 'https://example.com/search', 'title': 'Search'}

    update = await node(state)
    last = update['last_result']
    assert isinstance(last.get('state_sufficiency_summary'), dict)
    assert (last.get('state_sufficiency_summary') or {}).get('profile') in {'LIST_EXTRACT_READY', 'SEARCH_RESULTS_READY', 'GENERIC_OBSERVATION_SUFFICIENT'}
    runtime = ((state.get('memory_context') or {}).get('state_sufficiency_phase54_runtime')) or {}
    assert runtime.get('capability') == 'web.extract'


def test_executor_phase54_payload_merge_and_parseback_contract() -> None:
    result = ExecutionResult(call_id='c54-merge', success=True)
    result.state_sufficiency_summary = {
        'summary_schema_version': 'phase54.state_sufficiency.summary.v1',
        'profile': 'LIST_EXTRACT_READY',
        'assessment': {'verdict': 'INSUFFICIENT', 'sufficiency_score': 0.2, 'blocking_reasons': ['S-STATE-INSUFFICIENT-EARLY-CAPTURE']},
        'decision': {'selected_action': 'request_reassess_capture'},
    }
    merged = ExecutorNode._merge_semantic_fields_into_payload(payload={'ok': True}, execution_result=result)
    assert merged['state_sufficiency_summary']['assessment']['verdict'] == 'INSUFFICIENT'

    dummy_step = type('S', (), {'step_id': 'x'})()
    out = executor_module.ExecutorNode._classify_capability_result_unified_failure(  # type: ignore[misc]
        state=create_initial_state('s','u','g','job_apply'),
        step=dummy_step,
        result=executor_module.CapabilityResult(success=False, data=merged, error='x'),
        planner_context=None,
    )
    assert out is not None


def test_executor_phase54_execution_record_contract_field_exists() -> None:
    from datetime import UTC, datetime

    rec = ExecutionRecord(step_id='s', capability='web.wait', parameters={}, started_at=datetime.now(UTC))
    assert hasattr(rec, 'state_sufficiency_summary')
