from __future__ import annotations

import pytest

from aria.core.brain.nodes.planner import PlannerNode
from aria.core.brain.skill_library_phase52 import SkillRegistryPhase52
from aria.core.brain.state import TaskStatus, create_initial_state


def _base_state(goal: str) -> dict:
    state = create_initial_state("sess-p52-plan", "user-p52-plan", goal, "job_apply", automation_mode=True)
    state["task_status"] = TaskStatus.PLANNING
    state["current_observation"] = {"page_url": "https://example.com", "visible_ui_refs": ["search"]}
    return state


@pytest.mark.asyncio
async def test_planner_phase52_disabled_preserves_legacy_behavior(monkeypatch: pytest.MonkeyPatch) -> None:
    planner = PlannerNode()

    async def _emit(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    import aria.core.brain.nodes.planner as planner_module  # noqa: PLC0415

    monkeypatch.setattr(planner_module.EventEmitter, "emit", _emit)
    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    update = await planner(state)

    assert update["task_status"] == TaskStatus.EXECUTING
    memory_context = update["memory_context"]
    assert isinstance(memory_context.get("skill_library_phase52"), dict)
    assert memory_context["skill_library_phase52"]["enabled"] is False
    assert update["plan"] is not None
    assert update["plan"].steps[0].capability == "web.navigate"


@pytest.mark.asyncio
async def test_planner_phase52_active_retrieval_injects_skill_advisories(monkeypatch: pytest.MonkeyPatch) -> None:
    planner = PlannerNode()

    async def _emit(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    import aria.core.brain.nodes.planner as planner_module  # noqa: PLC0415

    monkeypatch.setattr(planner_module.EventEmitter, "emit", _emit)

    registry = SkillRegistryPhase52.empty_store()
    registry = SkillRegistryPhase52.upsert_skill(
        registry,
        {
            "skill_id": "",
            "skill_type": "atomic",
            "domain": "web",
            "intent_signature": "extract seller offers from product page",
            "preconditions": {"requires_policy_wall_allow": True, "requires_trust_gate_allow": True},
            "postconditions": {"expected_output_keys": ["offers"]},
            "input_schema": {"required_keys": ["instruction"], "schema_fingerprint": "in1", "properties": {}},
            "output_schema": {"required_keys": ["offers"], "schema_fingerprint": "out1", "properties": {}},
            "action_pattern": [{"capability": "web.extract", "parameter_schema": {"required_keys": ["instruction"]}}],
            "capability_sequence": ["web.extract"],
            "invariants": ["must_not_bypass_policy_wall"],
            "idempotency_considerations": {"retry_safe": True},
            "policy_trust_compatibility": {"policy_compatible": True, "trust_compatible": True, "safe_for_active_reuse": True},
            "evidence_refs": [{"source": "test"}],
            "provenance": {"source_runs": ["r1"], "extraction_method": "test"},
            "quality_metrics": {"success_count": 4, "failure_count": 0, "quality_score": 0.92, "confidence": 0.88, "semantic_alignment_score": 0.9},
            "drift_sensitivity": {"sensitivity_score": 0.1, "freshness_score": 1.0},
            "admission_status": "active",
            "deprecation_status": "active",
            "tags": ["offers", "extract"],
        },
    )

    state = _base_state("Open https://digikala.com and extract seller offers into excel output file")
    state["user_preferences"]["skill_library_phase52"] = {
        "enabled": True,
        "mode": "active",
        "rollout_mode": "retrieve_and_compose_suggestions",
    }
    state["memory_context"] = {"skill_library_registry_phase52": registry}

    update = await planner(state)
    memory_context = update["memory_context"]

    assert isinstance(memory_context.get("skill_library_phase52"), dict)
    assert isinstance(memory_context.get("skill_retrieval_summary_phase52"), dict)
    assert isinstance(memory_context.get("skill_composition_summary_phase52"), dict)
    assert isinstance(memory_context.get("skill_library_registry_phase52"), dict)
    assert isinstance(memory_context.get("skill_composite_suggestions_phase52"), list)

    retrieval = memory_context["skill_retrieval_summary_phase52"]
    assert retrieval["enabled"] is True
    assert retrieval["decision"]["selected_skill_id"]

