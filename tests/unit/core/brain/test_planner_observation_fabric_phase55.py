from __future__ import annotations

import pytest

import aria.core.brain.nodes.planner as planner_module
from aria.core.brain.nodes.planner import PlannerNode
from aria.core.brain.state import TaskStatus, create_initial_state


def _base_state() -> dict:
    state = create_initial_state('sess-p55-plan', 'user-p55-plan', 'Open https://digikala.com and extract seller offers into excel output file', 'job_apply', automation_mode=True)
    state['task_status'] = TaskStatus.PLANNING
    state['current_observation'] = {
        'page_url': 'https://example.com/search?q=test',
        'title': 'Search',
        'links': [{'href': 'https://example.com/a'}],
        'result_count': 1,
        'skeleton_count': 0,
        'repeated_capture_consistency': 1.0,
        'captured_at_ms': 123,
    }
    return state


@pytest.mark.asyncio
async def test_planner_phase55_disabled_preserves_legacy_plan(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _emit(*_a, **_k):
        return None

    monkeypatch.setattr(planner_module.EventEmitter, 'emit', _emit)
    planner = PlannerNode()
    update = await planner(_base_state())
    assert update['task_status'] == TaskStatus.EXECUTING
    assert update['plan'].steps[0].capability == 'web.navigate'
    assert update['memory_context']['observation_fabric_phase55']['enabled'] is False


@pytest.mark.asyncio
async def test_planner_phase55_advisory_attaches_compact_verbose_runtime(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _emit(*_a, **_k):
        return None

    monkeypatch.setattr(planner_module.EventEmitter, 'emit', _emit)
    planner = PlannerNode()
    state = _base_state()
    state['user_preferences']['observation_fabric_phase55'] = {'enabled': True, 'rollout_mode': 'advisory', 'capture_policy': {'repeated_capture_strategy': 'bounded', 'repeated_capture_count': 2}}
    update = await planner(state)
    mc = update['memory_context']
    assert isinstance(mc.get('observation_fabric_phase55_compact'), dict)
    assert isinstance(mc.get('observation_fabric_phase55_runtime'), dict)
    assert mc['observation_fabric_phase55_runtime'].get('phase54_handshake') is not None
    assert update['plan'].steps[0].capability == 'web.navigate'
