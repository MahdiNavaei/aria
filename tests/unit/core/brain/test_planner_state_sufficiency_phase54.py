from __future__ import annotations

import pytest

import aria.core.brain.nodes.planner as planner_module
from aria.core.brain.nodes.planner import PlannerNode
from aria.core.brain.state import TaskStatus, create_initial_state


def _base_state() -> dict:
    state = create_initial_state(
        'sess-p54-plan',
        'user-p54-plan',
        'Open https://digikala.com and extract seller offers into excel output file',
        'job_apply',
        automation_mode=True,
    )
    state['task_status'] = TaskStatus.PLANNING
    state['current_observation'] = {
        'page_url': 'https://example.com/search?q=test',
        'title': 'Search',
        'links': [{'href': 'https://example.com/a'}],
        'captured_at_ms': 1,
        'result_count': 1,
        'skeleton_count': 0,
        'repeated_capture_consistency': 1.0,
    }
    return state


@pytest.mark.asyncio
async def test_planner_phase54_disabled_preserves_legacy_plan(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _emit(*_a, **_k):
        return None

    monkeypatch.setattr(planner_module.EventEmitter, 'emit', _emit)
    planner = PlannerNode()
    state = _base_state()
    update = await planner(state)
    assert update['task_status'] == TaskStatus.EXECUTING
    assert update['plan'].steps[0].capability == 'web.navigate'
    assert update['memory_context']['state_sufficiency_phase54']['enabled'] is False


@pytest.mark.asyncio
async def test_planner_phase54_advisory_attaches_summary_without_plan_change(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _emit(*_a, **_k):
        return None

    monkeypatch.setattr(planner_module.EventEmitter, 'emit', _emit)
    planner = PlannerNode()
    state = _base_state()
    state['user_preferences']['state_sufficiency_phase54'] = {'enabled': True, 'rollout_mode': 'advisory'}
    update = await planner(state)
    summary = update['memory_context']['state_sufficiency_phase54']
    assert summary['enabled'] is True
    assert summary['rollout_mode'] == 'advisory'
    assert (summary.get('decision') or {}).get('selected_action') == 'annotate_only'
    assert update['plan'].steps[0].capability == 'web.navigate'


@pytest.mark.asyncio
async def test_planner_phase54_active_guarded_can_recommend_reassess_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _emit(*_a, **_k):
        return None

    monkeypatch.setattr(planner_module.EventEmitter, 'emit', _emit)
    planner = PlannerNode()
    state = _base_state()
    state['current_observation'] = {
        'page_url': 'https://example.com/search?q=test',
        'title': 'Search',
        'result_count': 0,
        'skeleton_count': 4,
        'repeated_capture_consistency': 0.0,
    }
    state['user_preferences']['state_sufficiency_phase54'] = {'enabled': True, 'rollout_mode': 'active_guarded', 'reassess_budget': 2}
    update = await planner(state)
    summary = update['memory_context']['state_sufficiency_phase54_compact']
    decision = (summary or {}).get('decision') or {}
    assert decision.get('selected_action') in {'request_reassess_capture', 'annotate_insufficient_no_reassess_budget'}
