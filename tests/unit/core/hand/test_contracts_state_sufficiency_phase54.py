from __future__ import annotations

from aria.core.brain.state import ExecutionRecord
from aria.core.schemas.execution import ExecutionResult


def test_phase54_execution_result_contract_field_additive_default() -> None:
    result = ExecutionResult(call_id='c54-contract', success=True)
    assert result.state_sufficiency_summary is None


def test_phase54_execution_record_contract_field_exists() -> None:
    from datetime import UTC, datetime

    rec = ExecutionRecord(step_id='s54', capability='web.wait', parameters={}, started_at=datetime.now(UTC))
    assert hasattr(rec, 'state_sufficiency_summary')
