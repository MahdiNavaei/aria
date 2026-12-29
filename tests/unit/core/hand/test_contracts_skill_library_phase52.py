from __future__ import annotations

from aria.core.schemas.execution import ExecutionResult


def test_execution_result_contract_phase52_skill_library_fields_additive_defaults() -> None:
    result = ExecutionResult(call_id="phase52-c1", success=True)
    assert hasattr(result, "skill_extraction_summary")
    assert hasattr(result, "skill_admission_summary")
    assert hasattr(result, "skill_retrieval_summary")
    assert hasattr(result, "skill_reuse_summary")
    assert hasattr(result, "skill_composition_summary")
    assert hasattr(result, "api_synthesis_summary")
    assert result.skill_extraction_summary is None
    assert result.skill_admission_summary is None
    assert result.skill_retrieval_summary is None
    assert result.skill_reuse_summary is None
    assert result.skill_composition_summary is None
    assert result.api_synthesis_summary is None

