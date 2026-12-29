from __future__ import annotations

import pytest

from aria.core.brain.nodes.planner import PlannerNode
from aria.core.brain.state import TaskStatus, create_initial_state
from aria.core.brain.world_memory import append_transition


def _base_state(goal: str):
    state = create_initial_state("sess-p50", "user-p50", goal, "job_apply", automation_mode=True)
    state["task_status"] = TaskStatus.PLANNING
    state["current_observation"] = {"page_url": "https://example.com", "visible_ui_refs": ["search", "filters"]}
    return state


def _seed_store(n: int = 4):
    store = None
    for i in range(n):
        store = append_transition(
            store,
            state={"domain": "web", "state_fingerprint": f"s{i}", "primary_signature": f"s{i}", "affordance_signature": "search"},
            action={"capability": "web.agent", "parameters": {"instruction": "search and open product"}},
            next_state={"domain": "web", "state_fingerprint": f"s{i+1}", "primary_signature": f"s{i+1}", "affordance_signature": "listing"},
            diff_report={"diff_type": "web", "effect_occurred": True, "domain_hint": "web"},
            semantic_success=True,
            unified_failure_type="none",
        )
    return store


def _enable_phase49_phase50(state):
    state["user_preferences"]["hierarchical_long_horizon_planning"] = {
        "enabled": True,
        "mode": "active",
        "long_horizon_steps": 6,
        "mid_level_step_span": 2,
        "high_level_mid_groups": 1,
    }
    state["user_preferences"]["multi_view_world_model"] = {
        "enabled": True,
        "mode": "active",
        "default_horizon": 3,
        "max_candidates": 6,
        "thresholds": {
            "alignment_degrade_threshold": 0.4,
            "confidence_single_view_threshold": 0.2,
            "planner_selection_min_score_delta": 0.01,
        },
    }


async def _planner_update(monkeypatch: pytest.MonkeyPatch, state):
    planner = PlannerNode()

    async def _emit(*_a, **_k):
        return None

    import aria.core.brain.nodes.planner as planner_module  # noqa: PLC0415

    monkeypatch.setattr(planner_module.EventEmitter, "emit", _emit)
    return await planner(state)


# Planner Integration category (10 tests)

@pytest.mark.asyncio
async def test_planner_phase50_disabled_preserves_no_multi_view_enable(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["user_preferences"]["hierarchical_long_horizon_planning"] = {"enabled": True, "mode": "active"}
    update = await _planner_update(monkeypatch, state)
    mv = (update.get("memory_context") or {}).get("multi_view_world_model")
    assert isinstance(mv, dict)
    assert mv.get("enabled") in {False, None}


@pytest.mark.asyncio
async def test_planner_phase50_active_attaches_multi_view_summary(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["memory_context"] = {"world_memory": _seed_store()}
    _enable_phase49_phase50(state)
    update = await _planner_update(monkeypatch, state)
    mv = (update.get("memory_context") or {}).get("multi_view_world_model")
    assert isinstance(mv, dict)
    assert mv.get("enabled") is True
    assert isinstance((update.get("memory_context") or {}).get("multi_view_world_memory"), dict)


@pytest.mark.asyncio
async def test_planner_phase50_cross_view_ranked_paths_present(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["memory_context"] = {"world_memory": _seed_store()}
    _enable_phase49_phase50(state)
    update = await _planner_update(monkeypatch, state)
    hier = (update.get("memory_context") or {}).get("hierarchical_planning") or {}
    assert isinstance(hier.get("cross_view_ranked_paths"), list)
    assert hier.get("cross_view_ranked_paths")


@pytest.mark.asyncio
async def test_planner_phase50_ranked_paths_include_view_scores(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["memory_context"] = {"world_memory": _seed_store()}
    _enable_phase49_phase50(state)
    update = await _planner_update(monkeypatch, state)
    row = (((update.get("memory_context") or {}).get("hierarchical_planning") or {}).get("cross_view_ranked_paths") or [])[0]
    assert "local_view_score" in row and "global_view_score" in row and "cross_view_alignment_score" in row


@pytest.mark.asyncio
async def test_planner_phase50_score_propagation_logs_include_view_scores(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["memory_context"] = {"world_memory": _seed_store()}
    _enable_phase49_phase50(state)
    update = await _planner_update(monkeypatch, state)
    logs = (((update.get("memory_context") or {}).get("hierarchical_planning") or {}).get("cross_view_score_logs") or [])
    assert logs and logs[0]["event_name"] == "CROSS_VIEW_SCORE_EMITTED"
    assert "view_scores" in logs[0]


@pytest.mark.asyncio
async def test_planner_phase50_telemetry_event_names_present(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["memory_context"] = {"world_memory": _seed_store()}
    _enable_phase49_phase50(state)
    update = await _planner_update(monkeypatch, state)
    names = (((update.get("memory_context") or {}).get("hierarchical_planning") or {}).get("cross_view_summary") or {}).get("telemetry_event_names") or []
    assert "MULTI_VIEW_PREDICTION_STARTED" in names
    assert "MULTI_VIEW_PREDICTION_COMPLETED" in names
    assert "CROSS_VIEW_SCORE_EMITTED" in names


@pytest.mark.asyncio
async def test_planner_phase50_world_model_planner_api_includes_cross_view_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["memory_context"] = {"world_memory": _seed_store()}
    _enable_phase49_phase50(state)
    update = await _planner_update(monkeypatch, state)
    api = (((update.get("memory_context") or {}).get("hierarchical_planning") or {}).get("world_model_planner_api") or {})
    assert api.get("cross_view_enabled") is True
    assert api.get("phase50_cross_view_interface_version") == "phase50.cross_view_engine.v1"


@pytest.mark.asyncio
async def test_planner_phase50_alignment_fallback_flag_can_appear(monkeypatch: pytest.MonkeyPatch) -> None:
    import aria.world_model.cross_view_engine as cv_engine  # noqa: PLC0415

    orig_sim = cv_engine.simulate_cross_view

    def _low_align(*args, **kwargs):  # noqa: ANN002, ANN003
        out = orig_sim(*args, **kwargs)
        out["cross_view_alignment_score"] = 0.01
        out["local_view_score"] = 0.6
        out["global_view_score"] = 0.2
        out["prediction_confidence_score"] = 0.9
        out["single_view_mode"] = False
        out["fallback"] = {"applied": False}
        return out

    monkeypatch.setattr(cv_engine, "simulate_cross_view", _low_align)

    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["memory_context"] = {"world_memory": {}}
    _enable_phase49_phase50(state)
    state["user_preferences"]["multi_view_world_model"]["thresholds"]["alignment_degrade_threshold"] = 0.4
    update = await _planner_update(monkeypatch, state)
    rows = (((update.get("memory_context") or {}).get("hierarchical_planning") or {}).get("cross_view_ranked_paths") or [])
    assert rows
    assert any(((r.get("cross_view_score_summary") or {}).get("fallback_applied") == "degrade_to_local_view") for r in rows)


@pytest.mark.asyncio
async def test_planner_phase50_confidence_fallback_single_view_flag_can_appear(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["memory_context"] = {"world_memory": {}}
    _enable_phase49_phase50(state)
    state["user_preferences"]["multi_view_world_model"]["thresholds"]["confidence_single_view_threshold"] = 0.99
    update = await _planner_update(monkeypatch, state)
    rows = (((update.get("memory_context") or {}).get("hierarchical_planning") or {}).get("cross_view_ranked_paths") or [])
    assert rows
    assert any(bool(((r.get("cross_view_simulation") or {}).get("fallback") or {}).get("applied")) for r in rows)


@pytest.mark.asyncio
async def test_planner_phase50_active_selection_exposes_flag(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["memory_context"] = {"world_memory": _seed_store(6)}
    _enable_phase49_phase50(state)
    state["user_preferences"]["multi_view_world_model"]["thresholds"]["planner_selection_min_score_delta"] = 0.0
    update = await _planner_update(monkeypatch, state)
    hier = (update.get("memory_context") or {}).get("hierarchical_planning") or {}
    assert isinstance(((hier.get("cross_view_summary") or {}).get("selected_plan_changed_by_cross_view")), bool)
