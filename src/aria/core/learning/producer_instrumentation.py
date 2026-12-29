"""Phase C producer instrumentation for cause-rich learning-plane summaries.

This module enriches `ExecutionResult` with additive, compact summaries derived from
runtime producer outputs (primarily Hand/adapter executions). It intentionally keeps
Kafka envelope/topic contracts unchanged and writes raw-ish evidence into artifact
bundles on disk, returning only refs in the execution payload/result path.
"""

from __future__ import annotations

from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from aria.config import get_settings
from aria.core.artifacts.evidence_bundle import write_evidence_bundle
from aria.core.learning.producer_compliance import evaluate_producer_compliance
from aria.core.schemas.execution import (
    CapabilityCall,
    DecisionContextSummary,
    ErrorCategory,
    EvidenceBundleRef,
    EvidenceLevel,
    ExecutionError,
    ExecutionResult,
    Observation,
    ProducerComplianceSummary,
    RootCauseFeatures,
)


def annotate_hand_execution_result(
    *,
    call: CapabilityCall,
    result: ExecutionResult,
) -> ExecutionResult:
    """Annotate `ExecutionResult` with producer-side cause-rich summaries.

    The function is deterministic relative to the supplied `call/result` and current
    settings path. It mutates and returns the same `result` object.
    """

    if not isinstance(result, ExecutionResult):
        return result

    payload = dict(result.result or {})
    domain = _domain_from_capability(call.capability)
    producer_name = _producer_name(call.capability)
    runtime_url = _runtime_url(payload=payload, observation=result.observation)

    evidence_ref = result.evidence_bundle_ref
    if evidence_ref is None and call.execution_config.evidence_level != EvidenceLevel.NONE:
        evidence_ref = _maybe_write_evidence_bundle(
            call=call,
            result=result,
            payload=payload,
            domain=domain,
            producer_name=producer_name,
            runtime_url=runtime_url,
        )

    root_cause = result.root_cause_features or _build_root_cause_features(
        call=call,
        result=result,
        payload=payload,
        runtime_url=runtime_url,
        domain=domain,
        producer_name=producer_name,
        evidence_ref=evidence_ref,
    )

    decision = result.decision_context_summary or _build_decision_context_summary(
        call=call,
        result=result,
        payload=payload,
        runtime_url=runtime_url,
        evidence_ref=evidence_ref,
    )

    compliance_payload = {
        "evidence_bundle_ref": evidence_ref.model_dump(mode="json") if isinstance(evidence_ref, EvidenceBundleRef) else None,
        "decision_context_summary": decision.model_dump(mode="json"),
        "root_cause_features": root_cause.model_dump(mode="json"),
    }
    compliance = result.producer_compliance_summary or evaluate_producer_compliance(
        producer_name=producer_name,
        payload=compliance_payload,
        supports_teacher_trigger_trace=False,
        supports_learning_effect_trace=False,
    )

    result.evidence_bundle_ref = evidence_ref
    result.decision_context_summary = decision
    result.root_cause_features = root_cause
    result.producer_compliance_summary = compliance
    return result


def _domain_from_capability(capability: str) -> str:
    prefix = str(capability or "unknown").split(".", maxsplit=1)[0].strip().lower()
    if prefix in {"web", "desktop", "cursor", "ml", "api", "file"}:
        return prefix
    if prefix == "document":
        return "file"
    return "unknown"


def _producer_name(capability: str) -> str:
    return f"hand.{_domain_from_capability(capability)}"


def _runtime_url(*, payload: dict[str, Any], observation: Observation | None) -> str | None:
    candidates = [
        payload.get("current_url"),
        payload.get("page_url"),
        payload.get("url"),
        observation.current_url if isinstance(observation, Observation) else None,
    ]
    for value in candidates:
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _json_canonical(payload: Any) -> str:  # noqa: ANN401
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))


def _stable_short_hash(payload: Any) -> str:  # noqa: ANN401
    return hashlib.sha256(_json_canonical(payload).encode("utf-8")).hexdigest()[:16]


def _safe_error_payload(error: ExecutionError | None) -> dict[str, Any] | None:
    if error is None:
        return None
    return {
        "code": error.code,
        "message": error.message[:400],
        "recoverable": bool(error.recoverable),
        "category": str(error.category.value if isinstance(error.category, ErrorCategory) else error.category),
        "details": dict(error.details or {}),
        "why_not_response_id": error.why_not_response_id,
    }


def _compact_payload_for_artifact(payload: dict[str, Any]) -> dict[str, Any]:
    compact = dict(payload)
    # Avoid duplicating nested evidence pack recursively.
    compact.pop("evidence_pack", None)
    # Keep list payloads bounded for artifact summary.
    for key, value in list(compact.items()):
        if isinstance(value, list) and len(value) > 50:
            compact[key] = value[:50]
            compact[f"{key}_truncated_count"] = len(value) - 50
    return compact


def _evidence_quality(*, payload: dict[str, Any], runtime_url: str | None, result: ExecutionResult) -> float:
    score = 0.15
    if isinstance(payload.get("evidence_pack"), dict):
        score += 0.35
        artifacts = payload.get("evidence_pack", {}).get("artifacts")
        if isinstance(artifacts, list) and artifacts:
            score += 0.1
    if runtime_url:
        score += 0.15
    if isinstance(result.observation, Observation):
        score += 0.1
        if result.observation.screenshot_ref:
            score += 0.05
        if result.observation.observation_ref:
            score += 0.05
    if result.success:
        score += 0.05
    if result.error is not None and result.error.details:
        score += 0.05
    return round(max(0.0, min(1.0, score)), 4)


def _evidence_capture_stage(result: ExecutionResult) -> str:
    if result.status == "blocked":
        return "hand_execution_blocked"
    if result.success:
        return "hand_execution_completed"
    return "hand_execution_failed"


def _maybe_write_evidence_bundle(
    *,
    call: CapabilityCall,
    result: ExecutionResult,
    payload: dict[str, Any],
    domain: str,
    producer_name: str,
    runtime_url: str | None,
) -> EvidenceBundleRef | None:
    # Evidence bundles are compact by design; no raw DOM/network blobs are written here.
    now = datetime.now(UTC)
    date_bucket = now.strftime("%Y-%m-%d")
    base_dir = Path(get_settings().learning.artifacts_dir) / "evidence" / date_bucket / str(call.context.session_id) / str(
        call.context.step_id,
    )
    summary = {
        "schema_version": "learning_plane.producer_evidence.summary.v1",
        "execution_id": result.execution_id,
        "call_id": result.call_id,
        "capability": call.capability,
        "domain": domain,
        "producer": producer_name,
        "status": result.status,
        "success": bool(result.success),
        "runtime_url": runtime_url,
        "error_category": (
            result.error.category.value
            if isinstance(result.error, ExecutionError) and isinstance(result.error.category, ErrorCategory)
            else None
        ),
        "error_code": result.error.code if isinstance(result.error, ExecutionError) else None,
        "has_evidence_pack": isinstance(payload.get("evidence_pack"), dict),
        "result_keys": sorted(list(payload.keys())),
        "created_from_execution_result": True,
    }
    artifact_payloads: dict[str, Any] = {
        "result_payload_compact.json": _compact_payload_for_artifact(payload),
    }
    if isinstance(payload.get("evidence_pack"), dict):
        artifact_payloads["evidence_pack.json"] = payload.get("evidence_pack")
    if isinstance(result.observation, Observation):
        artifact_payloads["observation_summary.json"] = result.observation.model_dump(mode="json")
    if result.error is not None:
        artifact_payloads["execution_error.json"] = _safe_error_payload(result.error)

    error_stub = _safe_error_payload(result.error)
    bundle_seed = {
        "trace_id": call.context.trace_id,
        "step_id": call.context.step_id,
        "call_id": call.call_id,
        "capability": call.capability,
        "status": result.status,
        "payload_digest": _stable_short_hash(_compact_payload_for_artifact(payload)),
        "error_code": (error_stub or {}).get("code"),
    }
    bundle_id = f"evb_{_stable_short_hash(bundle_seed)}"
    return write_evidence_bundle(
        base_dir=base_dir,
        evidence_bundle_id=bundle_id,
        execution_id=result.execution_id,
        step_id=call.context.step_id,
        trace_id=call.context.trace_id,
        run_id=call.context.session_id,
        domain=domain,
        capability=call.capability,
        capture_stage=_evidence_capture_stage(result),
        producer=producer_name,
        redaction_status="not_applied",
        evidence_quality_score=_evidence_quality(payload=payload, runtime_url=runtime_url, result=result),
        summary=summary,
        redaction_report={"status": "not_applied", "notes": ["phase_c_foundation_minimal_redaction_report"]},
        artifacts=artifact_payloads,
    )


def _build_decision_context_summary(
    *,
    call: CapabilityCall,
    result: ExecutionResult,
    payload: dict[str, Any],
    runtime_url: str | None,
    evidence_ref: EvidenceBundleRef | None,
) -> DecisionContextSummary:
    policy_eval = payload.get("policy_evaluation") if isinstance(payload.get("policy_evaluation"), dict) else {}
    sandbox_decision = payload.get("sandbox_decision") if isinstance(payload.get("sandbox_decision"), dict) else {}
    trust_resolution = payload.get("trust_resolution") if isinstance(payload.get("trust_resolution"), dict) else {}
    reason_codes = [
        str(v).strip()
        for v in (
            policy_eval.get("reason_code"),
            sandbox_decision.get("reason_code"),
            trust_resolution.get("reason_code"),
            result.error.code if result.error is not None else None,
            payload.get("error_code"),
        )
        if isinstance(v, str) and str(v).strip()
    ]
    unique_reason_codes = list(dict.fromkeys(reason_codes))

    if result.status == "blocked":
        selection_confidence = 0.95
    elif result.success:
        selection_confidence = 0.85
    elif result.error is not None and result.error.category in {ErrorCategory.NETWORK, ErrorCategory.TIMEOUT}:
        selection_confidence = 0.35
    else:
        selection_confidence = 0.55

    idempotency_path = bool(payload.get("idempotency_cache_hit")) or result.status in {"already_applied", "duplicate_prevented"}
    fallback_reason = "idempotency_cache" if bool(payload.get("idempotency_cache_hit")) else None
    if result.status == "already_applied":
        fallback_reason = "effect_already_applied"
    if result.status == "duplicate_prevented":
        fallback_reason = "duplicate_prevented"

    decision_seed = {
        "trace_id": call.context.trace_id,
        "step_id": call.context.step_id,
        "call_id": call.call_id,
        "capability": call.capability,
        "status": result.status,
    }
    return DecisionContextSummary(
        decision_id=f"dec_{_stable_short_hash(decision_seed)}",
        decision_type="tool_choice",
        inputs_summary={
            "capability": call.capability,
            "domain": call.context.domain or _domain_from_capability(call.capability),
            "attempt": int(call.context.attempt),
            "evidence_level": str(call.execution_config.evidence_level.value),
            "parameter_keys": sorted(list((call.parameters or {}).keys())),
            "runtime_url_present": bool(runtime_url),
            "policy_decision": policy_eval.get("decision"),
            "sandbox_allowed": sandbox_decision.get("allowed"),
            "result_status": result.status,
        },
        selected_option=call.capability,
        selection_confidence=round(float(selection_confidence), 4),
        selection_reason_codes=unique_reason_codes,
        alternatives_count=0,
        top_alternatives=[],
        fallback_used=idempotency_path,
        fallback_reason=fallback_reason,
        score_breakdown_ref=None,
        evidence_bundle_ref=evidence_ref,
    )


def _determinism_from_failure_type(failure_type: str) -> str:
    deterministic = {
        "policy_block",
        "sandbox_block",
        "trust_block",
        "permission_gate",
        "output_contract_violation",
        "idempotency_block",
        "duplicate_prevented",
    }
    nondeterministic = {
        "network_error",
        "timeout",
        "anti_bot_or_challenge",
    }
    if failure_type in deterministic:
        return "deterministic"
    if failure_type in nondeterministic:
        return "nondeterministic"
    if failure_type == "none":
        return "n/a"
    return "unknown"


def _web_host(runtime_url: str | None) -> str | None:
    if not runtime_url:
        return None
    try:
        return urlparse(runtime_url).hostname
    except Exception:  # noqa: BLE001
        return None


def _build_root_cause_features(
    *,
    call: CapabilityCall,
    result: ExecutionResult,
    payload: dict[str, Any],
    runtime_url: str | None,
    domain: str,
    producer_name: str,
    evidence_ref: EvidenceBundleRef | None,
) -> RootCauseFeatures:
    policy_eval = payload.get("policy_evaluation") if isinstance(payload.get("policy_evaluation"), dict) else {}
    sandbox_decision = payload.get("sandbox_decision") if isinstance(payload.get("sandbox_decision"), dict) else {}
    trust_resolution = payload.get("trust_resolution") if isinstance(payload.get("trust_resolution"), dict) else {}
    safety_decision = str(payload.get("safety_decision") or "").strip().lower()
    error = result.error
    error_code = str(error.code if error is not None else payload.get("error_code") or "").strip()
    error_message = str(error.message if error is not None else payload.get("reason") or "").strip().lower()

    failure_stage = "completed"
    failure_type = "none"
    failure_subtype: str | None = None
    readiness_state = "ready" if result.success else "unknown"
    effect_observed: bool | None = True if (result.success and payload.get("effect_fingerprint")) else None
    preconditions_missing: list[str] = []
    hypotheses: list[str] = []

    if result.status == "blocked":
        failure_stage = "pre_execution_gate"
        readiness_state = "not_executed"
        effect_observed = False
        if policy_eval:
            failure_type = "policy_block"
            failure_subtype = str(policy_eval.get("reason_code") or error_code or "policy_block")
            hypotheses.append("Action firewall denied or required human approval before producer execution.")
            if safety_decision in {"require_human", "block"}:
                preconditions_missing.append("policy_approval")
        elif sandbox_decision:
            failure_type = "sandbox_block"
            failure_subtype = str(sandbox_decision.get("reason_code") or error_code or "sandbox_block")
            hypotheses.append("Sandbox policy prevented producer execution.")
        elif error is not None and error.category == ErrorCategory.TRUST_BLOCKED:
            failure_type = "trust_block"
            failure_subtype = error_code or "trust_blocked"
            hypotheses.append("Trust gate blocked execution before adapter call.")
        else:
            failure_type = "permission_gate"
            failure_subtype = error_code or "blocked"
            hypotheses.append("Execution was blocked before or at producer boundary.")
    elif not result.success:
        failure_stage = "execution"
        if error is not None and error.category == ErrorCategory.NETWORK:
            failure_type = "network_error"
            readiness_state = "unstable"
            hypotheses.append("Producer execution failed due to network instability or remote endpoint issue.")
        elif error is not None and error.category == ErrorCategory.TIMEOUT:
            failure_type = "timeout"
            readiness_state = "timeout_or_not_ready"
            hypotheses.append("Producer timed out before expected observable effect/output was available.")
        elif error is not None and error.category == ErrorCategory.VALIDATION and error.code == "UNEXPECTED_TOOL_OUTPUT":
            failure_type = "output_contract_violation"
            readiness_state = "output_incomplete"
            if isinstance(error.details, dict):
                missing = error.details.get("missing_output_keys")
                if isinstance(missing, list):
                    preconditions_missing.extend([str(x) for x in missing])
            hypotheses.append("Producer returned payload missing required runtime output keys.")
        elif "captcha" in error_message or "challenge" in error_message or "blocked" in error_message and domain == "web":
            failure_type = "anti_bot_or_challenge"
            readiness_state = "challenge_page_or_partial_shell"
            hypotheses.append("Web page may be challenge/anti-bot gated without complete target content.")
        elif result.status == "duplicate_prevented":
            failure_type = "duplicate_prevented"
            readiness_state = "idempotency_blocked"
            effect_observed = False
            hypotheses.append("Idempotency guard prevented duplicate side-effect execution.")
        else:
            failure_type = "execution_failed"
            readiness_state = "unknown"
            hypotheses.append("Producer execution failed without typed root-cause detail from adapter payload.")
        failure_subtype = error_code or (str(payload.get("error_code")) if payload.get("error_code") else None)
    else:
        if domain == "web" and not runtime_url:
            readiness_state = "success_without_runtime_url"
        elif domain == "web":
            readiness_state = "web_runtime_url_present"
        elif domain == "desktop":
            readiness_state = "desktop_payload_returned"
        hypotheses.append("Producer execution completed successfully.")

    missing_evidence_flags: list[str] = []
    if evidence_ref is None:
        missing_evidence_flags.append("missing_evidence_bundle_ref")
    if not isinstance(payload.get("evidence_pack"), dict):
        missing_evidence_flags.append("missing_evidence_pack_payload")
    if domain == "web" and not runtime_url:
        missing_evidence_flags.append("missing_runtime_url")
    if result.observation is None:
        missing_evidence_flags.append("missing_observation")

    if failure_type == "none":
        confidence = 0.9 if evidence_ref is not None else 0.75
    elif missing_evidence_flags:
        confidence = 0.55
    else:
        confidence = 0.8

    return RootCauseFeatures(
        failure_stage=failure_stage,
        failure_type=failure_type,
        failure_subtype=failure_subtype,
        deterministic_vs_nondeterministic=_determinism_from_failure_type(failure_type),
        readiness_state=readiness_state,
        effect_observed=effect_observed,
        preconditions_missing=sorted(set(preconditions_missing)),
        root_cause_hypotheses=hypotheses[:3],
        missing_evidence_flags=missing_evidence_flags,
        classification_confidence=round(max(0.0, min(1.0, confidence)), 4),
        domain_facet={
            "domain": domain,
            "runtime_url": runtime_url,
            "runtime_host": _web_host(runtime_url) if domain == "web" else None,
            "policy_decision": policy_eval.get("decision") if policy_eval else None,
            "sandbox_allowed": sandbox_decision.get("allowed") if sandbox_decision else None,
        },
        tool_facet={
            "capability": call.capability,
            "producer": producer_name,
            "status": result.status,
            "error_category": (
                error.category.value
                if isinstance(error, ExecutionError) and isinstance(error.category, ErrorCategory)
                else None
            ),
        },
        ui_state_facet={
            "screenshot_ref_present": bool(result.observation.screenshot_ref) if isinstance(result.observation, Observation) else False,
            "visible_ui_refs_count": (
                len(result.observation.visible_ui_refs)
                if isinstance(result.observation, Observation) and isinstance(result.observation.visible_ui_refs, list)
                else 0
            ),
        },
        network_facet={
            "category": "network"
            if isinstance(error, ExecutionError) and error.category in {ErrorCategory.NETWORK, ErrorCategory.TIMEOUT}
            else None,
        },
    )

