from __future__ import annotations

import pytest

from aria.core.brain.skill_library_phase52 import SkillRecord, SkillRegistryPhase52


def _sample_skill(**overrides) -> dict:
    base = {
        "skill_id": "",
        "skill_type": "atomic",
        "domain": "web",
        "intent_signature": "web:web.extract:offers",
        "preconditions": {"requires_policy_wall_allow": True, "requires_trust_gate_allow": True},
        "postconditions": {"expected_output_keys": ["offers"], "expected_effect_or_semantic_success": True},
        "input_schema": {"type": "object", "properties": {"instruction": {"type": "str"}}, "required_keys": ["instruction"], "schema_fingerprint": "in1"},
        "output_schema": {"type": "object", "properties": {"offers": {"type": "list"}}, "required_keys": ["offers"], "schema_fingerprint": "out1"},
        "action_pattern": [{"capability": "web.extract", "parameter_schema": {"required_keys": ["instruction"]}}],
        "capability_sequence": ["web.extract"],
        "invariants": ["must_not_bypass_policy_wall"],
        "idempotency_considerations": {"retry_safe": True},
        "policy_trust_compatibility": {"policy_compatible": True, "trust_compatible": True, "safe_for_active_reuse": True},
        "evidence_refs": [{"source": "execution_history", "step_ids": ["s1"]}],
        "provenance": {"source_runs": ["sess1"], "extraction_method": "test", "extraction_anchor_time": "2026-02-25T00:00:00Z"},
        "quality_metrics": {"success_count": 3, "failure_count": 0, "quality_score": 0.9, "confidence": 0.8},
        "drift_sensitivity": {"sensitivity_score": 0.1, "freshness_score": 1.0},
        "deprecation_status": "active",
        "admission_status": "active",
    }
    base.update(overrides)
    return base


def test_phase52_skill_schema_required_fields_and_deterministic_id() -> None:
    skill = SkillRecord.model_validate(_sample_skill()).ensure_fingerprints()
    skill2 = SkillRecord.model_validate(_sample_skill()).ensure_fingerprints()
    assert skill.skill_id.startswith("skill_")
    assert skill.skill_id == skill2.skill_id
    assert skill.record_fingerprint == skill2.record_fingerprint
    dumped = skill.model_dump(mode="json")
    assert dumped["version"] == 1
    assert dumped["deprecation_status"] == "active"


def test_phase52_skill_registry_list_lookup_filter_and_deprecate() -> None:
    store = SkillRegistryPhase52.empty_store()
    s1 = SkillRecord.model_validate(_sample_skill(intent_signature="extract offers", tags=["offers", "extract"])).ensure_fingerprints()
    s2 = SkillRecord.model_validate(_sample_skill(domain="api", admission_status="shadow", intent_signature="api seller list", tags=["seller"])).ensure_fingerprints()
    store = SkillRegistryPhase52.upsert_skill(store, s1)
    store = SkillRegistryPhase52.upsert_skill(store, s2)
    listed = SkillRegistryPhase52.list_skills(store, domain="web")
    assert len(listed) == 1
    assert listed[0]["skill_id"] == s1.skill_id
    q = SkillRegistryPhase52.list_skills(store, intent_query="seller")
    assert any(row["skill_id"] == s2.skill_id for row in q)
    got = SkillRegistryPhase52.get_skill(store, s1.skill_id)
    assert got is not None and got["skill_id"] == s1.skill_id
    store = SkillRegistryPhase52.deprecate_skill(store, skill_id=s1.skill_id, reason="stale", blocked=False)
    deprecated = SkillRegistryPhase52.get_skill(store, s1.skill_id)
    assert deprecated is not None
    assert deprecated["deprecation_status"] == "deprecated"
    assert deprecated["deprecation_reason"] == "stale"


def test_phase52_skill_registry_parseback_compat_missing_null_future_fields() -> None:
    store = {
        "schema_version": "future",
        "skills": [
            {
                # missing several required fields, has extra future field
                "skill_id": "legacy_skill_x",
                "intent_signature": "legacy intent",
                "future_extra": {"k": "v"},
                "capability_sequence": ["web.extract"],
            },
            None,
            "bad",
        ],
    }
    normalized = SkillRegistryPhase52.normalize_store(store)
    assert normalized["schema_version"].startswith("phase52.")
    assert isinstance(normalized["skills"], list)
    assert len(normalized["skills"]) == 1
    row = normalized["skills"][0]
    assert row["skill_id"] == "legacy_skill_x"
    assert row["admission_status"] in {"active", "shadow"}
    assert row["input_schema"] == {}
    assert "future_extra" not in row  # dropped by model validation


def test_phase52_skill_record_version_and_deprecation_status_are_explicit() -> None:
    skill = SkillRecord.model_validate(
        _sample_skill(version=3, deprecation_status="blocked", deprecation_reason="policy_violation")
    ).ensure_fingerprints()
    assert skill.version == 3
    assert skill.deprecation_status == "blocked"
    assert skill.deprecation_reason == "policy_violation"


def test_phase52_skill_schema_missing_required_fields_raises() -> None:
    with pytest.raises(Exception):
        SkillRecord.model_validate({"skill_id": "x"})

