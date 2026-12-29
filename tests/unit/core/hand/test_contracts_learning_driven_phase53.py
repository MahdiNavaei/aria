from __future__ import annotations

from aria.core.brain.state import ExecutionRecord
from aria.core.schemas.execution import ExecutionResult


def test_phase53_execution_result_contract_fields_are_additive_defaults() -> None:
    result = ExecutionResult(call_id="c53-contract", success=True)
    assert result.learning_signal_fusion_summary is None
    assert result.learning_driven_planning_summary is None
    assert result.policy_application_summary is None
    assert result.skill_influence_summary is None
    assert result.world_model_influence_summary is None
    assert result.go_no_go_readiness_summary is None


def test_phase53_execution_record_contract_fields_exist() -> None:
    from datetime import UTC, datetime

    rec = ExecutionRecord(step_id="s53", capability="web.wait", parameters={}, started_at=datetime.now(UTC))
    assert hasattr(rec, "learning_signal_fusion_summary")
    assert hasattr(rec, "learning_driven_planning_summary")
    assert hasattr(rec, "policy_application_summary")
    assert hasattr(rec, "skill_influence_summary")
    assert hasattr(rec, "world_model_influence_summary")
    assert hasattr(rec, "go_no_go_readiness_summary")

