from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from aria.core.learning.producer_instrumentation import annotate_hand_execution_result
from aria.core.schemas.execution import (
    CapabilityCall,
    ErrorCategory,
    ExecutionContext,
    ExecutionError,
    ExecutionResult,
    Observation,
)


def _settings_with_artifacts_dir(path: Path) -> SimpleNamespace:
    return SimpleNamespace(learning=SimpleNamespace(artifacts_dir=str(path)))


def test_annotate_hand_execution_result_success_writes_evidence_bundle(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        "aria.core.learning.producer_instrumentation.get_settings",
        lambda: _settings_with_artifacts_dir(tmp_path / "data_artifacts"),
    )

    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://example.com"},
        context=ExecutionContext(trace_id="trace-p56", step_id="step-p56", session_id="sess-p56", domain="web"),
    )
    result = ExecutionResult(
        call_id=call.call_id,
        success=True,
        status="completed",
        result={
            "status": "ok",
            "current_url": "https://example.com/jobs/123",
            "policy_evaluation": {"decision": "allow", "reason_code": None},
            "sandbox_decision": {"allowed": True, "reason_code": "sandbox_allow"},
            "trust_resolution": {"allowed": True, "reason_code": "trust_allow"},
            "evidence_pack": {
                "pack_id": "evp_1",
                "artifacts": [{"ref": "shot.png", "ref_type": "screenshot"}],
            },
            "effect_fingerprint": "eff_123",
        },
        observation=Observation(current_url="https://example.com/jobs/123", screenshot_ref="shot.png"),
    )
    result.mark_completed(success=True)

    annotated = annotate_hand_execution_result(call=call, result=result)

    assert annotated.evidence_bundle_ref is not None
    assert annotated.decision_context_summary is not None
    assert annotated.root_cause_features is not None
    assert annotated.producer_compliance_summary is not None
    assert annotated.root_cause_features.failure_type == "none"
    assert annotated.decision_context_summary.decision_type == "tool_choice"
    assert annotated.producer_compliance_summary.supports_evidence_bundle_ref is True
    bundle_dir = (
        tmp_path
        / "data_artifacts"
        / "evidence"
        / annotated.evidence_bundle_ref.created_at.strftime("%Y-%m-%d")
        / "sess-p56"
        / "step-p56"
        / annotated.evidence_bundle_ref.evidence_bundle_id
    )
    assert (bundle_dir / "manifest.json").exists()
    assert (bundle_dir / "summary.json").exists()
    assert (bundle_dir / "hashes.json").exists()


def test_annotate_hand_execution_result_policy_block_classifies_root_cause(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        "aria.core.learning.producer_instrumentation.get_settings",
        lambda: _settings_with_artifacts_dir(tmp_path / "artifacts"),
    )
    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://blocked.example"},
        context=ExecutionContext(trace_id="trace-b", step_id="step-b", session_id="sess-b", domain="web"),
    )
    result = ExecutionResult(
        call_id=call.call_id,
        success=False,
        status="blocked",
        error=ExecutionError(
            code="ACTION_DOMAIN_NOT_ALLOWLISTED",
            message="Blocked by policy wall: action_domain_not_allowlisted",
            category=ErrorCategory.PERMISSION,
        ),
        result={
            "policy_evaluation": {
                "decision": "ask_user",
                "reason_code": "action_domain_not_allowlisted",
                "details": {"domain": "blocked.example"},
            },
            "safety_decision": "require_human",
            "error_code": "action_domain_not_allowlisted",
        },
    )
    result.mark_completed(success=False)

    annotated = annotate_hand_execution_result(call=call, result=result)

    assert annotated.root_cause_features is not None
    assert annotated.root_cause_features.failure_stage == "pre_execution_gate"
    assert annotated.root_cause_features.failure_type == "policy_block"
    assert annotated.root_cause_features.deterministic_vs_nondeterministic == "deterministic"
    assert "policy_approval" in annotated.root_cause_features.preconditions_missing
    assert annotated.producer_compliance_summary is not None
    assert annotated.producer_compliance_summary.supports_decision_context_summary is True

