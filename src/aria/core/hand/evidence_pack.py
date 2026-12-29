"""Phase5 execution evidence pack schema and helpers."""

from __future__ import annotations

from datetime import UTC, datetime
import hashlib
import json
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from aria.core.schemas.execution import CapabilityCall, ExecutionResult


class EvidenceIntent(BaseModel):
    """Requested action identity."""

    run_id: str
    session_id: str
    step_id: str
    trace_id: str
    action_id: str
    capability: str
    requested_at: str


class EvidenceBeforeState(BaseModel):
    """Before-state proofs."""

    context_digest: str
    before_url: str | None = None
    before_window_signature: dict[str, Any] | None = None


class EvidenceParameters(BaseModel):
    """Canonicalized and validated parameters."""

    canonical: dict[str, Any] = Field(default_factory=dict)
    schema_version: str = "v1"
    validation_status: str = "valid"


class EvidenceOutcome(BaseModel):
    """Execution outcome and digest."""

    success: bool
    status: str
    error_code: str | None = None
    result_digest: str
    completed_at: str


class EvidenceArtifactRef(BaseModel):
    """Artifact reference with digest."""

    ref: str
    ref_type: str
    sha256: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ExecutionEvidencePack(BaseModel):
    """Full immutable action evidence envelope."""

    pack_id: str = Field(default_factory=lambda: f"evp_{uuid4().hex[:12]}")
    pack_version: str = "v1"
    intent: EvidenceIntent
    before_state: EvidenceBeforeState
    parameters: EvidenceParameters
    outcome: EvidenceOutcome
    artifacts: list[EvidenceArtifactRef] = Field(default_factory=list)
    policy_evaluation: dict[str, Any] = Field(default_factory=dict)
    sandbox: dict[str, Any] = Field(default_factory=dict)
    trust: dict[str, Any] = Field(default_factory=dict)
    evidence_hash: str


class EvidencePackValidationError(ValueError):
    """Raised when evidence pack is missing mandatory fields."""


_MANDATORY_FIELDS = (
    "intent",
    "before_state",
    "parameters",
    "outcome",
    "evidence_hash",
)


def _json_digest(payload: dict[str, Any]) -> str:
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _safe_dict(payload: dict[str, Any] | None) -> dict[str, Any]:
    return dict(payload or {})


def build_execution_evidence_pack(
    *,
    call: CapabilityCall,
    execution_result: ExecutionResult,
    before_state: dict[str, Any] | None,
    parameters: dict[str, Any] | None,
    policy_evaluation: dict[str, Any] | None = None,
    sandbox: dict[str, Any] | None = None,
    trust: dict[str, Any] | None = None,
    artifact_refs: list[dict[str, Any]] | None = None,
) -> ExecutionEvidencePack:
    """Build deterministic evidence pack for one external action."""

    parameter_payload = _safe_dict(parameters)
    before_payload = _safe_dict(before_state)
    raw_result = _safe_dict(execution_result.result)
    result_digest = _json_digest(raw_result)

    intent = EvidenceIntent(
        run_id=str(call.context.session_id),
        session_id=str(call.context.session_id),
        step_id=str(call.context.step_id),
        trace_id=str(call.context.trace_id),
        action_id=str(call.call_id),
        capability=str(call.capability),
        requested_at=call.created_at.astimezone(UTC).isoformat(),
    )
    before = EvidenceBeforeState(
        context_digest=_json_digest(
            {
                "context": call.context.model_dump(mode="json"),
                "before_state": before_payload,
            },
        ),
        before_url=before_payload.get("before_url"),
        before_window_signature=before_payload.get("before_window_signature")
        if isinstance(before_payload.get("before_window_signature"), dict)
        else None,
    )
    evidence_parameters = EvidenceParameters(canonical=parameter_payload)

    error_code = None
    if execution_result.error is not None:
        error_code = str(execution_result.error.code)

    completed_at = execution_result.completed_at or datetime.now(UTC)
    outcome = EvidenceOutcome(
        success=bool(execution_result.success),
        status=str(execution_result.status),
        error_code=error_code,
        result_digest=result_digest,
        completed_at=completed_at.astimezone(UTC).isoformat(),
    )

    artifacts: list[EvidenceArtifactRef] = []
    for item in artifact_refs or []:
        ref = str(item.get("ref") or "").strip()
        if not ref:
            continue
        metadata = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
        sha = item.get("sha256") if isinstance(item.get("sha256"), str) else None
        if sha is None and ref:
            sha = hashlib.sha256(ref.encode("utf-8")).hexdigest()
        artifacts.append(
            EvidenceArtifactRef(
                ref=ref,
                ref_type=str(item.get("ref_type") or "generic"),
                sha256=sha,
                metadata=metadata,
            ),
        )

    canonical_pack = {
        "intent": intent.model_dump(mode="json"),
        "before_state": before.model_dump(mode="json"),
        "parameters": evidence_parameters.model_dump(mode="json"),
        "outcome": outcome.model_dump(mode="json"),
        "artifacts": [a.model_dump(mode="json") for a in artifacts],
        "policy_evaluation": _safe_dict(policy_evaluation),
        "sandbox": _safe_dict(sandbox),
        "trust": _safe_dict(trust),
    }
    evidence_hash = _json_digest(canonical_pack)

    pack = ExecutionEvidencePack(
        intent=intent,
        before_state=before,
        parameters=evidence_parameters,
        outcome=outcome,
        artifacts=artifacts,
        policy_evaluation=_safe_dict(policy_evaluation),
        sandbox=_safe_dict(sandbox),
        trust=_safe_dict(trust),
        evidence_hash=evidence_hash,
    )
    return pack


def validate_evidence_pack(pack: ExecutionEvidencePack | dict[str, Any]) -> list[str]:
    """Return list of missing/invalid mandatory evidence fields."""

    if isinstance(pack, dict):
        payload = pack
    else:
        payload = pack.model_dump(mode="json")
    errors: list[str] = []
    for field in _MANDATORY_FIELDS:
        value = payload.get(field)
        if value is None or value == "" or value == {}:
            errors.append(f"missing:{field}")
    intent = payload.get("intent") if isinstance(payload.get("intent"), dict) else {}
    for field in ("run_id", "session_id", "step_id", "trace_id", "action_id", "capability"):
        value = intent.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"missing:intent.{field}")
    outcome = payload.get("outcome") if isinstance(payload.get("outcome"), dict) else {}
    digest = outcome.get("result_digest")
    if not isinstance(digest, str) or len(digest) < 20:
        errors.append("invalid:outcome.result_digest")
    return errors


def ensure_evidence_pack(pack: ExecutionEvidencePack | dict[str, Any]) -> ExecutionEvidencePack:
    """Validate evidence pack and return typed value or raise."""

    typed = pack if isinstance(pack, ExecutionEvidencePack) else ExecutionEvidencePack.model_validate(pack)
    errors = validate_evidence_pack(typed)
    if errors:
        raise EvidencePackValidationError(", ".join(errors))
    return typed
