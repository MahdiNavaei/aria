from __future__ import annotations

import json

import pytest

from aria.core.brain.nodes.planner import PlannerNode
from aria.core.brain.state import TaskStatus, create_initial_state
from aria.core.brain.world_memory import append_transition


def _base_state(goal: str) -> dict:
    state = create_initial_state("sess-p51", "user-p51", goal, "job_apply", automation_mode=True)
    state["task_status"] = TaskStatus.PLANNING
    state["current_observation"] = {"page_url": "https://example.com", "visible_ui_refs": ["search", "filters"]}
    return state


def _seed_world_memory() -> dict:
    store = None
    for i in range(5):
        store = append_transition(
            store,
            state={"domain": "web", "state_fingerprint": f"s{i}", "primary_signature": f"s{i}", "affordance_signature": "search"},
            action={"capability": "web.agent", "parameters": {"instruction": "search"}},
            next_state={"domain": "web", "state_fingerprint": f"s{i+1}", "primary_signature": f"s{i+1}", "affordance_signature": "listing"},
            diff_report={"diff_type": "web", "effect_occurred": True, "domain_hint": "web"},
            semantic_success=True,
            unified_failure_type="none",
        )
    return store or {}


async def _run_planner(monkeypatch: pytest.MonkeyPatch, state: dict) -> dict:
    planner = PlannerNode()

    async def _emit(*_a, **_k):  # noqa: ANN002, ANN003
        return None

    import aria.core.brain.nodes.planner as planner_module  # noqa: PLC0415

    monkeypatch.setattr(planner_module.EventEmitter, "emit", _emit)
    return await planner(state)


def _enable_phase48_50_51(state: dict, *, teacher_path: str | None = None, qlora_path: str | None = None) -> None:
    state["user_preferences"]["adaptive_model_based_planning"] = {"enabled": True, "mode": "active"}
    state["user_preferences"]["hierarchical_long_horizon_planning"] = {"enabled": True, "mode": "active"}
    state["user_preferences"]["multi_view_world_model"] = {"enabled": True, "mode": "active"}
    pll = {"enabled": True, "mode": "advisory"}
    if teacher_path:
        pll["teacher_feedback_path"] = teacher_path
    if qlora_path:
        pll["qlora_runs_path"] = qlora_path
    state["user_preferences"]["planner_policy_learning"] = pll


@pytest.mark.asyncio
async def test_planner_phase51_disabled_emits_disabled_summary(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["memory_context"] = {"world_memory": _seed_world_memory()}
    update = await _run_planner(monkeypatch, state)
    pll = (update.get("memory_context") or {}).get("planner_policy_learning")
    assert isinstance(pll, dict)
    assert pll.get("enabled") is False


@pytest.mark.asyncio
async def test_planner_phase51_attaches_policy_learning_summary(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    teacher = tmp_path / "teacher.jsonl"
    teacher.write_text('{"feedback_id":"t1","decision":"promote","confidence":0.9}\n', encoding="utf-8")
    qlora = tmp_path / "runs.json"
    qlora.write_text(json.dumps([{"run_id": "r1", "status": "promoted", "eval_score": 0.9}]), encoding="utf-8")

    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["memory_context"] = {"world_memory": _seed_world_memory()}
    _enable_phase48_50_51(state, teacher_path=str(teacher), qlora_path=str(qlora))
    update = await _run_planner(monkeypatch, state)
    pll = (update.get("memory_context") or {}).get("planner_policy_learning") or {}
    assert pll.get("enabled") is True
    assert isinstance(pll.get("policy_state"), dict)
    assert isinstance(pll.get("teacher_feedback_summary"), dict)
    assert isinstance(pll.get("qlora_feedback_summary"), dict)
    assert isinstance(pll.get("simulation_feedback_summary"), dict)


@pytest.mark.asyncio
async def test_planner_phase51_adaptive_weight_override_flag_visible(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    teacher = tmp_path / "teacher.jsonl"
    teacher.write_text('{"feedback_id":"t1","decision":"reject","confidence":0.9}\n', encoding="utf-8")
    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["memory_context"] = {"world_memory": _seed_world_memory()}
    _enable_phase48_50_51(state, teacher_path=str(teacher))
    update = await _run_planner(monkeypatch, state)
    adaptive = (update.get("memory_context") or {}).get("adaptive_decision") or {}
    assert adaptive.get("enabled") is True
    assert adaptive.get("policy_learning_weight_overrides_applied") is True


@pytest.mark.asyncio
async def test_planner_phase51_policy_ranked_paths_and_score_logs_present(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["memory_context"] = {"world_memory": _seed_world_memory()}
    _enable_phase48_50_51(state)
    update = await _run_planner(monkeypatch, state)
    pll = (update.get("memory_context") or {}).get("planner_policy_learning") or {}
    assert isinstance(pll.get("policy_ranked_paths"), list)
    assert isinstance(pll.get("policy_score_logs"), list)
    assert isinstance(pll.get("policy_recommendation"), dict)


@pytest.mark.asyncio
async def test_planner_phase51_confidence_propagation_fields_present(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["memory_context"] = {"world_memory": _seed_world_memory()}
    _enable_phase48_50_51(state)
    update = await _run_planner(monkeypatch, state)
    pll = (update.get("memory_context") or {}).get("planner_policy_learning") or {}
    conf = pll.get("confidence_propagation") or {}
    assert "planner_feedback_confidence" in conf
    assert "prediction_confidence_score" in conf
