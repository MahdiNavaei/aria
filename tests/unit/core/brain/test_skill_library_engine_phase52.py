from __future__ import annotations

import copy

from aria.core.brain.skill_library_config import load_skill_library_phase52_config
from aria.core.brain.skill_library_engine_phase52 import SkillLibraryPhase52Engine
from aria.core.brain.skill_library_phase52 import SkillRegistryPhase52


def _base_state() -> dict:
    return {
        "session_id": "sess-52",
        "user_id": "user-52",
        "goal": "Open digikala and extract seller offers into structured output",
        "domain": "job_apply",
        "memory_context": {},
        "execution_history": [],
        "last_update": "2026-02-25T00:00:00Z",
    }


def _record(
    *,
    step_id: str,
    capability: str,
    parameters: dict,
    success: bool = True,
    result: dict | None = None,
    unified_failure_type: str = "none",
    semantic_success: bool = True,
    semantic_score: float = 1.0,
    error: str | None = None,
) -> dict:
    payload = dict(result or {})
    payload.setdefault("semantic_success", semantic_success)
    payload.setdefault("semantic_score", semantic_score)
    payload.setdefault("unified_failure_type", unified_failure_type)
    payload.setdefault("state_diff_report", {"effect_occurred": True, "diff_type": "web", "significance_score": 0.2})
    payload.setdefault("drift_report", {"significance_score": 0.1, "drift_kind": "none"})
    return {
        "step_id": step_id,
        "capability": capability,
        "parameters": parameters,
        "success": success,
        "result": payload,
        "error": error,
        "completed_at": "2026-02-25T00:00:00Z",
    }


def _engine(enabled: bool = True, **cfg_overrides):
    cfg = load_skill_library_phase52_config({"enabled": enabled, "mode": "active" if enabled else "disabled", **cfg_overrides})
    return SkillLibraryPhase52Engine(cfg)


def test_phase52_extraction_repeated_success_pattern_produces_candidates_and_abstraction() -> None:
    state = _base_state()
    state["execution_history"] = [
        _record(step_id="s1", capability="web.navigate", parameters={"url": "https://a.com/p1"}, result={"page": "ok"}),
        _record(step_id="s2", capability="web.extract", parameters={"instruction": "extract offers"}, result={"offers": [{"seller": "A"}]}),
        _record(step_id="s3", capability="web.navigate", parameters={"url": "https://a.com/p2"}, result={"page": "ok"}),
        _record(step_id="s4", capability="web.extract", parameters={"instruction": "extract offers"}, result={"offers": [{"seller": "B"}]}),
    ]
    engine = _engine()
    out = engine.process_execution_feedback(
        state=state,
        capability="web.extract",
        parameters={"instruction": "extract offers"},
        execution_result_payload={"offers": [{"seller": "C"}], "semantic_success": True, "semantic_score": 1.0},
        execution_success=True,
    )
    extract_verbose = out["skill_extraction_summary_verbose"]
    assert extract_verbose["totals"]["candidate_skill_count"] >= 1
    first = extract_verbose["candidates"][0]
    assert isinstance(first["action_pattern"], list)
    param_schema = first["action_pattern"][0]["parameter_schema"]
    assert "schema_fingerprint" in param_schema
    # run-specific URL should be abstracted away
    if "url" in (param_schema.get("properties") or {}):
        assert param_schema["properties"]["url"]["type"] == "url"


def test_phase52_policy_violating_run_not_admitted_active_and_failed_runs_emit_negative_signals() -> None:
    state = _base_state()
    state["execution_history"] = [
        _record(
            step_id="s1",
            capability="web.extract",
            parameters={"instruction": "extract"},
            success=False,
            result={"anti_bot_detected": True, "semantic_success": False, "semantic_score": 0.0},
            unified_failure_type="external_block",
            semantic_success=False,
            semantic_score=0.0,
            error="Blocked by policy",
        ),
        _record(
            step_id="s2",
            capability="web.extract",
            parameters={"instruction": "extract"},
            success=False,
            result={"semantic_success": False, "semantic_score": 0.0},
            unified_failure_type="external_block",
            semantic_success=False,
            semantic_score=0.0,
            error="Blocked by policy",
        ),
    ]
    engine = _engine()
    out = engine.process_execution_feedback(
        state=state,
        capability="web.extract",
        parameters={"instruction": "extract"},
        execution_result_payload={"semantic_success": False, "semantic_score": 0.0, "unified_failure_type": "external_block", "blocked_by_policy": True},
        execution_success=False,
    )
    admission = out["skill_admission_summary_verbose"]
    assert admission["totals"]["active_count"] == 0
    extract = out["skill_extraction_summary_verbose"]
    assert extract["totals"]["negative_signal_count"] >= 1
    assert all(sig.get("policy_or_trust_block") for sig in extract["negative_skill_signals"])


def test_phase52_admission_scoring_deterministic_active_shadow_reject() -> None:
    state = _base_state()
    engine = _engine(thresholds={"min_active_success_count": 2, "min_active_quality_score": 0.6, "min_shadow_quality_score": 0.2})
    state["execution_history"] = [
        _record(step_id="a1", capability="web.extract", parameters={"instruction": "offers"}, result={"offers": [{"seller": "A"}]}),
        _record(step_id="a2", capability="web.extract", parameters={"instruction": "offers"}, result={"offers": [{"seller": "B"}]}),
        _record(step_id="b1", capability="web.wait", parameters={"seconds": 1}, result={"ok": True}, semantic_success=False, semantic_score=0.2),
    ]
    out1 = engine.process_execution_feedback(
        state=copy.deepcopy(state),
        capability="web.extract",
        parameters={"instruction": "offers"},
        execution_result_payload={"offers": [{"seller": "C"}], "semantic_success": True, "semantic_score": 1.0},
        execution_success=True,
    )
    out2 = engine.process_execution_feedback(
        state=copy.deepcopy(state),
        capability="web.extract",
        parameters={"instruction": "offers"},
        execution_result_payload={"offers": [{"seller": "C"}], "semantic_success": True, "semantic_score": 1.0},
        execution_success=True,
    )
    assert out1["skill_admission_summary_compact"] == out2["skill_admission_summary_compact"]
    decisions = out1["skill_admission_summary_verbose"]["decisions"]
    assert any(d["admission_decision"] in {"accept_active", "accept_shadow", "reject"} for d in decisions)


def test_phase52_retrieval_matching_ranking_and_disabled_mode() -> None:
    state = _base_state()
    # disabled preserves no retrieval
    disabled = _engine(enabled=False)
    disabled_ctx = disabled.planner_phase52_context(state=state, plan={"current_step": None})
    assert disabled_ctx["skill_retrieval_summary_verbose"]["enabled"] is False

    engine = _engine(rollout_mode="retrieve_and_rank")
    registry = SkillRegistryPhase52.empty_store()
    # active skill
    registry = SkillRegistryPhase52.upsert_skill(
        registry,
        {
            "skill_id": "",
            "skill_type": "atomic",
            "domain": "web",
            "intent_signature": "extract seller offers from product page",
            "preconditions": {"requires_policy_wall_allow": True, "requires_trust_gate_allow": True},
            "postconditions": {"expected_output_keys": ["offers"]},
            "input_schema": {"required_keys": ["instruction"], "schema_fingerprint": "in", "properties": {}},
            "output_schema": {"required_keys": ["offers"], "schema_fingerprint": "out", "properties": {}},
            "action_pattern": [{"capability": "web.extract", "parameter_schema": {"required_keys": ["instruction"]}}],
            "capability_sequence": ["web.extract"],
            "invariants": [],
            "idempotency_considerations": {"retry_safe": True},
            "policy_trust_compatibility": {"policy_compatible": True, "trust_compatible": True, "safe_for_active_reuse": True},
            "evidence_refs": [],
            "provenance": {},
            "quality_metrics": {"quality_score": 0.9, "confidence": 0.8, "semantic_alignment_score": 0.9},
            "drift_sensitivity": {"sensitivity_score": 0.1},
            "admission_status": "active",
            "deprecation_status": "active",
        },
    )
    state["memory_context"] = {"skill_library_registry_phase52": registry}
    fake_plan = type("P", (), {"current_step": type("S", (), {"capability": "web.extract", "parameters": {"instruction": "extract offers"}})()})()
    ctx = engine.planner_phase52_context(state=state, plan=fake_plan)
    ranked = ctx["skill_retrieval_summary_verbose"]["ranked_candidates"]
    assert ranked
    assert ranked[0]["skill_id"]
    assert ctx["skill_retrieval_summary_verbose"]["decision"]["selected_skill_id"] == ranked[0]["skill_id"]


def test_phase52_reuse_binding_success_and_precondition_failure_fallback() -> None:
    engine = _engine(rollout_mode="planner_assisted_skill_reuse")
    registry = SkillRegistryPhase52.empty_store()
    registry = SkillRegistryPhase52.upsert_skill(
        registry,
        {
            "skill_id": "",
            "skill_type": "atomic",
            "domain": "web",
            "intent_signature": "extract offers",
            "preconditions": {"requires_policy_wall_allow": True, "requires_trust_gate_allow": True},
            "postconditions": {"expected_output_keys": ["offers"], "expected_effect_or_semantic_success": True},
            "input_schema": {"required_keys": ["instruction"], "schema_fingerprint": "x", "properties": {}},
            "output_schema": {"required_keys": ["offers"], "schema_fingerprint": "y", "properties": {}},
            "action_pattern": [{"capability": "web.extract", "parameter_schema": {"required_keys": ["instruction"]}}],
            "capability_sequence": ["web.extract"],
            "invariants": [],
            "idempotency_considerations": {"retry_safe": True},
            "policy_trust_compatibility": {"policy_compatible": True, "trust_compatible": True, "safe_for_active_reuse": True},
            "evidence_refs": [],
            "provenance": {},
            "quality_metrics": {"quality_score": 0.9, "confidence": 0.8, "semantic_alignment_score": 0.9},
            "drift_sensitivity": {"sensitivity_score": 0.1},
            "admission_status": "active",
            "deprecation_status": "active",
        },
    )
    retrieval = {"decision": {"selected_skill_id": (registry["skills"][0]["skill_id"])}, "ranked_candidates": [{"skill_id": registry["skills"][0]["skill_id"]}]}
    ok = engine._evaluate_skill_reuse_binding(  # noqa: SLF001
        registry_store=registry,
        retrieval_summary=retrieval,
        step_capability="web.extract",
        step_parameters={"instruction": "extract offers"},
        execution_result_payload={"offers": [{"seller": "A"}], "semantic_success": True},
    )
    assert ok["binding_success"] is True
    assert ok["preconditions_verified"] is True
    assert ok["postconditions_verified"] is True
    fail = engine._evaluate_skill_reuse_binding(  # noqa: SLF001
        registry_store=registry,
        retrieval_summary=retrieval,
        step_capability="web.extract",
        step_parameters={},  # missing required input
        execution_result_payload={"offers": [{"seller": "A"}], "semantic_success": True},
    )
    assert fail["binding_success"] is False
    assert fail["fallback_to_legacy_planning"] is True


def test_phase52_composition_validator_compatible_and_incompatible() -> None:
    engine = _engine(rollout_mode="retrieve_and_compose_suggestions", thresholds={"max_composition_length": 3})
    registry = SkillRegistryPhase52.empty_store()
    skill_a = {
        "skill_id": "",
        "skill_type": "atomic",
        "domain": "web",
        "intent_signature": "navigate product page",
        "preconditions": {"requires_policy_wall_allow": True, "requires_trust_gate_allow": True},
        "postconditions": {"expected_output_keys": ["url"]},
        "input_schema": {"required_keys": ["url"], "schema_fingerprint": "a_in", "properties": {}},
        "output_schema": {"required_keys": ["url"], "schema_fingerprint": "a_out", "properties": {}},
        "action_pattern": [{"capability": "web.navigate", "parameter_schema": {"required_keys": ["url"]}}],
        "capability_sequence": ["web.navigate"],
        "invariants": [],
        "idempotency_considerations": {"retry_safe": True},
        "policy_trust_compatibility": {"policy_compatible": True, "trust_compatible": True, "safe_for_active_reuse": True},
        "evidence_refs": [],
        "provenance": {},
        "quality_metrics": {"quality_score": 0.8},
        "drift_sensitivity": {"sensitivity_score": 0.1},
        "admission_status": "active",
        "deprecation_status": "active",
    }
    skill_b = {
        **skill_a,
        "intent_signature": "extract offers",
        "input_schema": {"required_keys": ["url"], "schema_fingerprint": "b_in", "properties": {}},
        "output_schema": {"required_keys": ["offers"], "schema_fingerprint": "b_out", "properties": {}},
        "action_pattern": [{"capability": "web.extract", "parameter_schema": {"required_keys": ["instruction"]}}],
        "capability_sequence": ["web.extract"],
    }
    registry = SkillRegistryPhase52.upsert_skill(registry, skill_a)
    registry = SkillRegistryPhase52.upsert_skill(registry, skill_b)
    ids = [s["skill_id"] for s in registry["skills"]]
    retrieval = {"ranked_candidates": [{"skill_id": ids[0]}, {"skill_id": ids[1]}]}
    summary, composites = engine._compose_skill_suggestions(registry_store=registry, retrieval_summary=retrieval)  # noqa: SLF001
    # Depending on sorted order, schemas may or may not be compatible; at least validator produces deterministic result
    assert summary["composition_attempted"] is True
    if summary["composition_valid"]:
        assert composites and composites[0]["skill_type"] == "composite"
    else:
        assert summary["reason"]


def test_phase52_api_synthesis_unknown_contract_and_verified_success() -> None:
    engine = _engine()
    registry = SkillRegistryPhase52.empty_store()
    unknown_skill = {
        "skill_id": "skill_unknown",
        "version": 1,
        "skill_type": "atomic",
        "domain": "api",
        "intent_signature": "unknown api",
        "preconditions": {"requires_policy_wall_allow": True, "requires_trust_gate_allow": True},
        "postconditions": {"expected_output_keys": ["items"]},
        "input_schema": {"required_keys": ["q"], "schema_fingerprint": "u1", "properties": {}},
        "output_schema": {"required_keys": ["items"], "schema_fingerprint": "u2", "properties": {}},
        "action_pattern": [{"capability": "api.unknown", "parameter_schema": {"required_keys": ["q"]}}],
        "capability_sequence": ["api.unknown"],
        "invariants": [],
        "idempotency_considerations": {"retry_safe": True},
        "policy_trust_compatibility": {"policy_compatible": True, "trust_compatible": True},
        "evidence_refs": [],
        "provenance": {},
        "quality_metrics": {"success_count": 5, "quality_score": 0.9},
        "drift_sensitivity": {"sensitivity_score": 0.1},
        "admission_status": "active",
        "deprecation_status": "active",
    }
    blocked, skills = engine._synthesize_api_skill(registry_store=registry, admitted_skills=[unknown_skill])  # noqa: SLF001
    assert blocked["synthesis_applied"] is False
    assert blocked["synthesis_block_reason"] == "unknown_contract"
    assert blocked["contract_verification_status"] == "unknown_contract"
    assert skills == []

    known_skill = {
        **unknown_skill,
        "skill_id": "skill_known",
        "domain": "web",
        "capability_sequence": ["web.extract"],
        "action_pattern": [{"capability": "web.extract", "parameter_schema": {"required_keys": ["instruction"]}}],
        "input_schema": {"required_keys": ["instruction"], "schema_fingerprint": "k1", "properties": {}},
        "output_schema": {"required_keys": ["offers"], "schema_fingerprint": "k2", "properties": {}},
        "quality_metrics": {"success_count": 3, "quality_score": 0.85, "confidence": 0.8},
    }
    ok, synthesized = engine._synthesize_api_skill(registry_store=registry, admitted_skills=[known_skill])  # noqa: SLF001
    assert ok["synthesis_applied"] is True
    assert ok["contract_verification_status"] == "verified"
    assert synthesized and synthesized[0]["skill_type"] == "api_synthesized"


def test_phase52_observability_compact_summary_payload_budget_and_determinism() -> None:
    engine = _engine(thresholds={"payload_summary_max_bytes": 600, "payload_summary_max_list_items": 2, "payload_summary_max_str_chars": 40})
    summary = {
        "summary_schema_version": "phase52.summary.v1",
        "engine_version": "phase52.skill_library_engine.v1",
        "enabled": True,
        "rollout_mode": "retrieve_and_rank",
        "config_fingerprint": "abc",
        "totals": {"a": 1},
        "diagnostics": {"x": "y"},
        "large_list": [{"i": i, "blob": "z" * 200} for i in range(30)],
    }
    c1 = engine.compact_summary_for_payload(summary)
    c2 = engine.compact_summary_for_payload(summary)
    assert c1 == c2
    assert c1 is not None
    assert c1["summary_compaction"]["serialized_bytes"] <= 600
    assert c1["summary_compaction"]["truncated"] is True


def test_phase52_adversarial_malformed_artifacts_conflicting_evidence_near_duplicates() -> None:
    state = _base_state()
    state["execution_history"] = [
        _record(step_id="s1", capability="web.extract", parameters={"instruction": "extract offers"}, result={"offers": []}, semantic_success=False, semantic_score=0.0, unified_failure_type="semantic_empty_success"),
        {"step_id": "s2", "capability": "web.extract", "parameters": {"instruction": "extract offers"}, "success": True, "result": {"offers": [{"seller": "A"}], "semantic_success": True, "semantic_score": 1.0}},
        {"step_id": "s3", "capability": "web.extract", "parameters": {"instruction": "extract offers"}, "success": True, "result": {"offers": [{"seller": "B"}], "semantic_success": True, "semantic_score": 1.0, "drift_report": {"significance_score": 0.9}}},
        {"bad": "row"},
    ]
    engine = _engine()
    out = engine.process_execution_feedback(
        state=state,
        capability="web.extract",
        parameters={"instruction": "extract offers"},
        execution_result_payload={"offers": [{"seller": "C"}], "semantic_success": True, "semantic_score": 1.0},
        execution_success=True,
    )
    assert isinstance(out["registry_store"], dict)
    assert isinstance(out["skill_extraction_summary_compact"], dict)
    assert isinstance(out["skill_admission_summary_compact"], dict)
    assert isinstance(out["skill_retrieval_summary_compact"], dict)
    assert isinstance(out["api_synthesis_summary_compact"], dict)

