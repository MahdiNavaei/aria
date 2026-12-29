from __future__ import annotations

import pytest

from aria.core.hand.adapter_contract import AdapterContractViolation, ensure_adapter_result_contract
from aria.core.schemas.execution import ExecutionResult


def test_phase5_adapter_contract_fails_without_evidence_pack() -> None:
    result = ExecutionResult(call_id="call-1", success=True, status="completed", result={"ok": True})
    result.mark_completed(success=True)
    with pytest.raises(AdapterContractViolation):
        ensure_adapter_result_contract(capability="web.click", result=result)


def test_phase5_adapter_contract_passes_with_evidence_pack() -> None:
    result = ExecutionResult(
        call_id="call-2",
        success=True,
        status="completed",
        result={
            "evidence_pack": {
                "pack_id": "evp_test",
                "pack_version": "v1",
                "intent": {
                    "run_id": "sess",
                    "session_id": "sess",
                    "step_id": "step",
                    "trace_id": "trace",
                    "action_id": "call",
                    "capability": "web.click",
                    "requested_at": "2026-02-21T00:00:00+00:00",
                },
                "before_state": {"context_digest": "sha256:1"},
                "parameters": {"canonical": {}},
                "outcome": {
                    "success": True,
                    "status": "completed",
                    "error_code": None,
                    "result_digest": "12345678901234567890",
                    "completed_at": "2026-02-21T00:00:01+00:00",
                },
                "evidence_hash": "hash123",
            },
        },
    )
    result.mark_completed(success=True)
    ensure_adapter_result_contract(capability="web.click", result=result)
