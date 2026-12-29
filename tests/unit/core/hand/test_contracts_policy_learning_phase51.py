from __future__ import annotations

from aria.core.schemas.execution import ExecutionResult


def test_execution_result_contract_phase51_policy_learning_fields_additive_defaults() -> None:
    result = ExecutionResult(call_id="phase51-c1", success=True)
    assert hasattr(result, "planner_policy_learning_summary")
    assert result.planner_policy_learning_summary is None
