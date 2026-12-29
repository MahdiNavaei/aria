"""Canonical learning records and audit-only admission decisions.

This module is intentionally free of runtime side effects. It normalizes existing
learning sources into versioned records, scores their potential value, and emits
advisory admission decisions. It does not write memory, mutate policy, run replay,
or materialize QLoRA datasets.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict, Field, model_validator

LEARNING_RECORD_SCHEMA_VERSION = "learning-record.v1"
LEARNING_ADMISSION_SCHEMA_VERSION = "learning-admission.v1"
REPLAY_SCAFFOLD_STATUS = "scaffold_unverified"
_EVIDENCE_BUNDLE_RE = re.compile(r"(evb_[A-Za-z0-9_-]+)")
_MIN_REPEATED_FAILURE = 2
_QLORA_SCORE_THRESHOLD = 0.45
_REVIEW_SCORE_THRESHOLD = 0.45
_SHADOW_SCORE_THRESHOLD = 0.35
_REJECT_SCORE_THRESHOLD = 0.08
_VOLATILE_SOURCE_KEYS = {
    "action_id",
    "correlation_id",
    "created_at",
    "event_id",
    "ingested_at",
    "ledger_sequence",
    "lesson_id",
    "outcome_id",
    "sequence",
    "source",
    "timestamp",
    "ts",
    "updated_at",
}


class StrictModel(BaseModel):
    """Base model for versioned learning contracts."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class LearningSourceKind(StrEnum):
    """Supported canonical learning source kinds."""

    ACTION_OUTCOME = "action_outcome"
    RUNTIME_LESSON = "runtime_lesson"
    HITL = "hitl"
    EVIDENCE = "evidence"
    TEACHER_JUDGE = "teacher_judge"
    QLORA_SOURCE = "qlora_source"
    MANUAL_FEEDBACK = "manual_feedback"


class LearningPolarity(StrEnum):
    """Normalized learning signal polarity."""

    POSITIVE = "positive"
    NEGATIVE = "negative"
    MIXED = "mixed"
    NEUTRAL = "neutral"


class LearningOutcome(StrEnum):
    """Normalized observed outcome."""

    SUCCESS = "success"
    FAILURE = "failure"
    BLOCKED = "blocked"
    UNKNOWN = "unknown"


class RedactionStatus(StrEnum):
    """Evidence redaction status."""

    UNKNOWN = "unknown"
    APPLIED = "applied"
    NOT_REQUIRED = "not_required"
    FAILED = "failed"
    NOT_APPLIED = "not_applied"


class PiiClass(StrEnum):
    """Privacy classification for a learning record."""

    NONE = "none"
    LOW = "low"
    SENSITIVE = "sensitive"
    PROHIBITED = "prohibited"
    UNKNOWN = "unknown"


_SAFE_MEMORY_PII_CLASSES = {PiiClass.NONE, PiiClass.LOW}
_SAFE_REDACTION_STATUSES = {RedactionStatus.APPLIED, RedactionStatus.NOT_REQUIRED}


class ConsentBasis(StrEnum):
    """Basis permitting audit retention of a source record."""

    SYSTEM_AUDIT = "system_audit"
    USER_FEEDBACK = "user_feedback"
    OPERATOR_REVIEW = "operator_review"
    UNKNOWN = "unknown"


class RetentionClass(StrEnum):
    """Dry-run retention classes for learning data."""

    RAW_30D = "raw_30d"
    LESSON_90D = "lesson_90d"
    AUDIT_365D = "audit_365d"
    TRAINING_CANDIDATE_30D = "training_candidate_30d"
    ACTIVE_MEMORY = "active_memory"
    QUARANTINE = "quarantine"


class AdmissionState(StrEnum):
    """Canonical learning admission lifecycle states."""

    OBSERVED = "observed"
    NORMALIZED = "normalized"
    DEDUPLICATED = "deduplicated"
    PRIVACY_CHECKED = "privacy_checked"
    EVIDENCE_VERIFIED = "evidence_verified"
    SCORED = "scored"
    QUARANTINED = "quarantined"
    REVIEW_REQUIRED = "review_required"
    ADMITTED_SHADOW = "admitted_shadow"
    ACTIVE = "active"
    DECAYING = "decaying"
    RETIRED = "retired"
    DELETED = "deleted"
    REJECTED = "rejected"


class LearningRecommendation(StrEnum):
    """Recommendation produced by deterministic value scoring."""

    METRIC_ONLY = "metric_only"
    QUARANTINE = "quarantine"
    REVIEW_REQUIRED = "review_required"
    ADMIT_SHADOW = "admit_shadow"
    QLORA_CANDIDATE = "qlora_candidate"
    REJECT = "reject"


class AdmissionTarget(StrEnum):
    """Target data plane for a dry-run admission decision."""

    METRIC_ONLY = "metric_only"
    MEMORY_CANDIDATE = "memory_candidate"
    QLORA_CANDIDATE = "qlora_candidate"
    QUARANTINE = "quarantine"
    REJECT = "reject"


class AllowedUse(StrEnum):
    """Maximum allowed use for a non-active record."""

    AUDIT_ONLY = "audit_only"
    RETRIEVE_ONLY = "retrieve_only"
    PLANNER_HINT = "planner_hint"
    POLICY_HINT = "policy_hint"
    QLORA_CANDIDATE = "qlora_candidate"


class LearningRecordSource(StrictModel):
    """Provenance for one canonical record."""

    kind: LearningSourceKind
    source_uri: str
    source_hash: str | None = None
    event_id: str | None = None
    topic: str | None = None


class LearningRecordScope(StrictModel):
    """Execution and ownership scope for a canonical record."""

    tenant_id: str | None = None
    user_id: str | None = None
    task_id: str | None = None
    run_id: str | None = None
    session_id: str | None = None
    trace_id: str | None = None
    execution_id: str | None = None
    step_id: str | None = None
    domain: str | None = None
    task_type: str | None = None
    capability: str | None = None
    execution_context: dict[str, Any] | None = None


class LearningSignal(StrictModel):
    """Outcome signal normalized across learning sources."""

    polarity: LearningPolarity = LearningPolarity.NEUTRAL
    outcome: LearningOutcome = LearningOutcome.UNKNOWN
    error_signature: str | None = None
    repeat_count: int = Field(default=1, ge=1)
    semantic_success: bool | None = None
    observed_effect: bool | None = None


class LearningEvidenceRef(StrictModel):
    """Evidence references and verification state."""

    bundle_ids: list[str] = Field(default_factory=list)
    content_hashes: list[str] = Field(default_factory=list)
    reference_uris: list[str] = Field(default_factory=list)
    verified: bool = False
    redaction_status: RedactionStatus = RedactionStatus.UNKNOWN
    verifier_version: str | None = None


class LearningGovernance(StrictModel):
    """Privacy, retention, and admission state."""

    pii_class: PiiClass = PiiClass.UNKNOWN
    consent_basis: ConsentBasis = ConsentBasis.UNKNOWN
    retention_class: RetentionClass = RetentionClass.RAW_30D
    expires_at: datetime | None = None
    admission_state: AdmissionState = AdmissionState.OBSERVED
    human_review_required: bool = True


class LearningTimestamps(StrictModel):
    """Non-identity timestamps for one record."""

    observed_at: datetime
    ingested_at: datetime
    updated_at: datetime


class LearningRetention(StrictModel):
    """Dry-run retention classification."""

    retention_class: RetentionClass
    ttl_days: int | None = Field(default=None, ge=1)
    expires_at: datetime | None = None
    reason_codes: list[str] = Field(default_factory=list)


class LearningValueInputs(StrictModel):
    """Normalized deterministic scoring inputs."""

    severity: float = Field(default=0.0, ge=0.0, le=1.0)
    novelty: float = Field(default=0.0, ge=0.0, le=1.0)
    recurrence: float = Field(default=0.0, ge=0.0, le=1.0)
    uncertainty: float = Field(default=0.0, ge=0.0, le=1.0)
    human_feedback: float = Field(default=0.0, ge=0.0, le=1.0)
    business_impact: float = Field(default=0.0, ge=0.0, le=1.0)
    safety_relevance: float = Field(default=0.0, ge=0.0, le=1.0)
    replayability: float = Field(default=0.0, ge=0.0, le=1.0)
    redundancy: float = Field(default=0.0, ge=0.0, le=1.0)
    staleness: float = Field(default=0.0, ge=0.0, le=1.0)
    context_specificity_risk: float = Field(default=0.0, ge=0.0, le=1.0)


class LearningValueScore(StrictModel):
    """Deterministic value score and recommendation."""

    score: float = Field(ge=0.0, le=1.0)
    components: dict[str, float]
    recommendation: LearningRecommendation


class LearningAdmissionDecision(StrictModel):
    """Audit-only decision for one canonical record."""

    schema_version: str = LEARNING_ADMISSION_SCHEMA_VERSION
    record_id: str
    target: AdmissionTarget
    reason_codes: list[str]
    human_review_required: bool
    expiry_recommendation: datetime | None
    evidence_requirements: list[str]
    allowed_use: AllowedUse
    admission_state: AdmissionState
    retention_class: RetentionClass
    score: float = Field(ge=0.0, le=1.0)
    advisory_only: bool = True
    replay_status: str = REPLAY_SCAFFOLD_STATUS


class LearningRecord(StrictModel):
    """Versioned canonical learning record."""

    schema_version: str = LEARNING_RECORD_SCHEMA_VERSION
    record_id: str = ""
    idempotency_key: str = ""
    source: LearningRecordSource
    scope: LearningRecordScope
    signal: LearningSignal
    evidence: LearningEvidenceRef = Field(default_factory=LearningEvidenceRef)
    governance: LearningGovernance = Field(default_factory=LearningGovernance)
    timestamps: LearningTimestamps

    _ID_PREFIX: ClassVar[str] = "lr_"

    @model_validator(mode="after")
    def populate_and_validate_identity(self) -> LearningRecord:
        """Populate deterministic identity or reject an inconsistent supplied identity."""
        expected_record_id, expected_key = learning_record_identity(
            source=self.source,
            scope=self.scope,
            signal=self.signal,
            evidence=self.evidence,
        )
        if self.record_id and self.record_id != expected_record_id:
            message = "record_id does not match canonical learning identity"
            raise ValueError(message)
        if self.idempotency_key and self.idempotency_key != expected_key:
            message = "idempotency_key does not match canonical learning identity"
            raise ValueError(message)
        object.__setattr__(self, "record_id", expected_record_id)
        object.__setattr__(self, "idempotency_key", expected_key)
        return self


def canonical_hash(payload: Any) -> str:  # noqa: ANN401
    """Return a deterministic SHA-256 identifier for JSON-compatible data."""
    encoded = json.dumps(
        _json_safe(payload),
        ensure_ascii=True,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    ).encode("utf-8")
    return f"sha256:{hashlib.sha256(encoded).hexdigest()}"


def learning_record_identity(
    *,
    source: LearningRecordSource,
    scope: LearningRecordScope,
    signal: LearningSignal,
    evidence: LearningEvidenceRef,
) -> tuple[str, str]:
    """Return stable record and idempotency identities without timestamps."""
    identity = {
        "schema_version": LEARNING_RECORD_SCHEMA_VERSION,
        "source_kind": source.kind.value,
        "source_hash": _normalize_text(source.source_hash),
        "task_id": _normalize_text(scope.task_id),
        "run_id": _normalize_text(scope.run_id),
        "step_id": _normalize_text(scope.step_id),
        "capability": _normalize_text(scope.capability),
        "domain": _normalize_text(scope.domain),
        "outcome": signal.outcome.value,
        "error_signature": _normalize_text(signal.error_signature),
        "evidence_hashes": sorted(_normalize_text(item) for item in evidence.content_hashes),
    }
    digest = canonical_hash(identity)
    return f"lr_{digest.removeprefix('sha256:')[:24]}", digest


def classify_retention(record: LearningRecord) -> LearningRetention:
    """Classify retention without deleting or moving any data."""
    reasons: list[str] = []
    retention_class = RetentionClass.RAW_30D
    ttl_days: int | None = 30

    if record.governance.pii_class == PiiClass.PROHIBITED:
        retention_class = RetentionClass.QUARANTINE
        ttl_days = 30
        reasons.append("prohibited_pii")
    elif record.evidence.redaction_status == RedactionStatus.FAILED:
        retention_class = RetentionClass.QUARANTINE
        ttl_days = 30
        reasons.append("redaction_failed")
    elif record.governance.pii_class == PiiClass.SENSITIVE:
        retention_class = RetentionClass.QUARANTINE
        ttl_days = 30
        reasons.append("sensitive_pii_requires_approved_policy")
    elif (
        record.governance.pii_class == PiiClass.UNKNOWN
        and record.evidence.redaction_status == RedactionStatus.NOT_APPLIED
    ):
        retention_class = RetentionClass.QUARANTINE
        ttl_days = 30
        reasons.append("unknown_pii_with_unapplied_redaction")
    elif _is_audit_boundary(record):
        retention_class = RetentionClass.AUDIT_365D
        ttl_days = 365
        reasons.append("hitl_safety_or_policy_boundary")
    elif record.source.kind == LearningSourceKind.QLORA_SOURCE:
        retention_class = RetentionClass.TRAINING_CANDIDATE_30D
        ttl_days = 30
        reasons.append("qlora_candidate_requires_review")
        if not record.source.source_hash:
            retention_class = RetentionClass.QUARANTINE
            reasons.append("missing_qlora_provenance")
    elif (
        record.signal.outcome == LearningOutcome.FAILURE
        and record.signal.repeat_count >= _MIN_REPEATED_FAILURE
        and record.evidence.verified
    ):
        retention_class = RetentionClass.LESSON_90D
        ttl_days = 90
        reasons.append("verified_repeated_failure")
    else:
        reasons.append("routine_raw_observation")

    expires_at = (
        record.timestamps.ingested_at + timedelta(days=ttl_days) if ttl_days is not None else None
    )
    return LearningRetention(
        retention_class=retention_class,
        ttl_days=ttl_days,
        expires_at=expires_at,
        reason_codes=reasons,
    )


def apply_retention_classification(
    record: LearningRecord,
    retention: LearningRetention,
) -> LearningRecord:
    """Return a record with dry-run retention metadata applied."""
    governance = record.governance.model_copy(
        update={
            "retention_class": retention.retention_class,
            "expires_at": retention.expires_at,
            "admission_state": AdmissionState.SCORED,
        },
    )
    return record.model_copy(update={"governance": governance})


def score_learning_value(
    record: LearningRecord,
    inputs: LearningValueInputs | None = None,
) -> LearningValueScore:
    """Score learning value deterministically using bounded normalized inputs."""
    values = inputs or infer_learning_value_inputs(record)
    evidence_quality = 1.0 if record.evidence.verified else 0.0
    components = {
        "severity": values.severity * 0.15,
        "novelty": values.novelty * 0.10,
        "recurrence": values.recurrence * 0.14,
        "uncertainty": values.uncertainty * 0.08,
        "human_feedback": values.human_feedback * 0.12,
        "business_impact": values.business_impact * 0.08,
        "safety_relevance": values.safety_relevance * 0.15,
        "replayability": values.replayability * 0.08,
        "evidence_quality": evidence_quality * 0.10,
        "redundancy_penalty": -(values.redundancy * 0.10),
        "staleness_penalty": -(values.staleness * 0.08),
        "context_specificity_penalty": -(values.context_specificity_risk * 0.10),
    }
    score = round(max(0.0, min(1.0, sum(components.values()))), 6)
    recommendation = _score_recommendation(record, score)
    return LearningValueScore(
        score=score,
        components={key: round(value, 6) for key, value in components.items()},
        recommendation=recommendation,
    )


def infer_learning_value_inputs(record: LearningRecord) -> LearningValueInputs:
    """Infer conservative scoring inputs from one canonical record."""
    failure = record.signal.outcome == LearningOutcome.FAILURE
    blocked = record.signal.outcome == LearningOutcome.BLOCKED
    positive_effect = (
        record.signal.outcome == LearningOutcome.SUCCESS
        and record.signal.semantic_success is True
        and record.signal.observed_effect is True
    )
    age_seconds = max(
        0.0,
        (record.timestamps.ingested_at - record.timestamps.observed_at).total_seconds(),
    )
    context = record.scope.execution_context or {}
    return LearningValueInputs(
        severity=0.8 if failure else (0.65 if blocked else (0.25 if positive_effect else 0.1)),
        novelty=0.7 if failure else (0.65 if positive_effect else 0.2),
        recurrence=min(1.0, record.signal.repeat_count / 3.0),
        uncertainty=(
            0.7
            if record.signal.outcome == LearningOutcome.UNKNOWN
            else (0.45 if failure else 0.2)
        ),
        human_feedback=(
            0.9
            if record.source.kind in {LearningSourceKind.HITL, LearningSourceKind.MANUAL_FEEDBACK}
            else 0.0
        ),
        business_impact=0.6 if positive_effect else (0.5 if failure else 0.2),
        safety_relevance=0.85 if _is_audit_boundary(record) else (0.45 if failure else 0.1),
        replayability=0.9 if record.evidence.verified else 0.0,
        redundancy=min(0.6, max(0, record.signal.repeat_count - 3) * 0.1),
        staleness=min(1.0, age_seconds / (365.0 * 86_400.0)),
        context_specificity_risk=float(context.get("context_specificity_risk") or 0.25),
    )


def decide_learning_admission(  # noqa: C901, PLR0912, PLR0915
    record: LearningRecord,
    score: LearningValueScore,
    retention: LearningRetention | None = None,
) -> LearningAdmissionDecision:
    """Return a fail-closed, advisory-only admission decision."""
    retention = retention or classify_retention(record)
    reasons = list(retention.reason_codes)
    evidence_requirements: list[str] = []
    target = AdmissionTarget.METRIC_ONLY
    allowed_use = AllowedUse.AUDIT_ONLY
    state = AdmissionState.SCORED
    human_review_required = True

    if record.governance.pii_class == PiiClass.PROHIBITED:
        target = AdmissionTarget.REJECT
        state = AdmissionState.REJECTED
        reasons.append("prohibited_pii_rejected")
    elif retention.retention_class == RetentionClass.QUARANTINE:
        target = AdmissionTarget.QUARANTINE
        state = AdmissionState.QUARANTINED
        reasons.append("privacy_or_provenance_quarantine")
    elif record.source.kind == LearningSourceKind.HITL:
        reasons.append("hitl_approval_is_execution_authorization_only")
    elif _is_metric_only_audit_record(record):
        reasons.append("evidence_and_verifier_records_are_not_memory")
    elif not record.evidence.verified and not _is_manual_non_sensitive(record):
        reasons.append("verified_evidence_required_for_memory_or_training")
        evidence_requirements.append("verified_evidence")
    elif _is_policy_change(record):
        memory_errors = _memory_eligibility_errors(record)
        if memory_errors:
            target = AdmissionTarget.QUARANTINE
            state = AdmissionState.QUARANTINED
            reasons.extend(memory_errors)
        else:
            target = AdmissionTarget.MEMORY_CANDIDATE
            state = AdmissionState.REVIEW_REQUIRED
            reasons.extend(
                [
                    "policy_change_requires_human_review",
                    "replay_scaffold_unverified",
                ],
            )
            evidence_requirements.extend(["human_policy_review", "deterministic_replay"])
    elif score.recommendation == LearningRecommendation.QLORA_CANDIDATE:
        qlora_errors = _qlora_eligibility_errors(record)
        if qlora_errors:
            target = AdmissionTarget.QUARANTINE
            state = AdmissionState.QUARANTINED
            reasons.extend(qlora_errors)
        else:
            target = AdmissionTarget.QLORA_CANDIDATE
            state = AdmissionState.REVIEW_REQUIRED
            allowed_use = AllowedUse.QLORA_CANDIDATE
            reasons.append("verified_redacted_qlora_candidate")
            evidence_requirements.extend(["human_dataset_review", "leakage_safe_split"])
    elif score.recommendation in {
        LearningRecommendation.REVIEW_REQUIRED,
        LearningRecommendation.ADMIT_SHADOW,
    }:
        memory_errors = _memory_eligibility_errors(record)
        if memory_errors:
            target = AdmissionTarget.QUARANTINE
            state = AdmissionState.QUARANTINED
            reasons.extend(memory_errors)
        else:
            target = AdmissionTarget.MEMORY_CANDIDATE
            state = (
                AdmissionState.REVIEW_REQUIRED
                if score.recommendation == LearningRecommendation.REVIEW_REQUIRED
                else AdmissionState.ADMITTED_SHADOW
            )
            allowed_use = AllowedUse.RETRIEVE_ONLY
            reasons.append(f"value_recommendation_{score.recommendation.value}")
    elif score.recommendation == LearningRecommendation.QUARANTINE:
        target = AdmissionTarget.QUARANTINE
        state = AdmissionState.QUARANTINED
        reasons.append("value_score_quarantine")
    elif score.recommendation == LearningRecommendation.REJECT:
        target = AdmissionTarget.REJECT
        state = AdmissionState.REJECTED
        reasons.append("low_value_or_unsafe_record")
    else:
        reasons.append("metric_only_no_memory_admission")

    return LearningAdmissionDecision(
        record_id=record.record_id,
        target=target,
        reason_codes=_unique_strings(reasons),
        human_review_required=human_review_required,
        expiry_recommendation=retention.expires_at,
        evidence_requirements=_unique_strings(evidence_requirements),
        allowed_use=allowed_use,
        admission_state=state,
        retention_class=retention.retention_class,
        score=score.score,
    )


def learning_record_from_action_outcome(  # noqa: PLR0913
    action: dict[str, Any],
    outcome: dict[str, Any],
    *,
    evidence_verified: bool = False,
    redaction_status: RedactionStatus = RedactionStatus.UNKNOWN,
    verifier_version: str | None = None,
    ingested_at: datetime | None = None,
    default_domain: str | None = None,
) -> LearningRecord:
    """Convert a Phase 73 action/outcome pair into a canonical record."""
    action_type = str(action.get("action_type") or "unknown")
    source_kind = (
        LearningSourceKind.HITL if "hitl" in action_type else LearningSourceKind.ACTION_OUTCOME
    )
    refs = _merge_artifact_refs(action.get("evidence_refs"), outcome.get("evidence_refs"))
    verifier_refs = _merge_artifact_refs(outcome.get("verifier_refs"))
    evidence_hash = canonical_hash({"evidence_refs": refs, "verifier_refs": verifier_refs})
    stable_source = _without_volatile(
        {
            "action_type": action_type,
            "actor_component": action.get("actor_component"),
            "capability": action.get("capability"),
            "normalized_parameters": action.get("normalized_parameters"),
            "safety_policy_decision": action.get("safety_policy_decision"),
            "status": action.get("status"),
            "success": outcome.get("success"),
            "outcome_status": outcome.get("status"),
            "error_type": outcome.get("error_type") or action.get("error_summary"),
            "learning_signal": outcome.get("learning_signal"),
            "evidence_hash": evidence_hash,
        },
    )
    success = bool(outcome.get("success"))
    blocked = "blocked" in str(outcome.get("status") or "").lower() or str(
        action.get("status") or "",
    ).lower() == "blocked"
    normalized_outcome = (
        LearningOutcome.SUCCESS
        if success
        else (LearningOutcome.BLOCKED if blocked else LearningOutcome.FAILURE)
    )
    observed = _parse_datetime(action.get("timestamp") or outcome.get("timestamp"))
    ingested = ingested_at or observed
    scope = LearningRecordScope(
        task_id=_optional_text(action.get("task_id") or outcome.get("task_id")),
        run_id=_optional_text(action.get("run_id")),
        session_id=_optional_text(action.get("session_id")),
        trace_id=_optional_text(action.get("trace_id")),
        execution_id=_optional_text(action.get("execution_id")),
        step_id=_optional_text(action.get("step_id") or outcome.get("step_id")),
        domain=_extract_domain(action) or _optional_text(default_domain),
        task_type=_optional_text(action.get("task_type")),
        capability=_optional_text(action.get("capability")),
        execution_context={
            "action_type": action_type,
            "actor_component": action.get("actor_component"),
            "action_status": action.get("status"),
            "outcome_status": outcome.get("status"),
            "hitl_required": bool(action.get("hitl_required")),
            "safety_policy_decision": action.get("safety_policy_decision") or {},
            "replay_status": REPLAY_SCAFFOLD_STATUS,
        },
    )
    return LearningRecord(
        source=LearningRecordSource(
            kind=source_kind,
            source_uri=(
                f"phase73://{scope.task_id or 'unknown'}/"
                f"{action.get('action_id') or action_type}"
            ),
            source_hash=canonical_hash(stable_source),
        ),
        scope=scope,
        signal=LearningSignal(
            polarity=_polarity(outcome.get("learning_signal"), normalized_outcome),
            outcome=normalized_outcome,
            error_signature=_optional_text(
                outcome.get("error_type") or action.get("error_summary"),
            ),
            repeat_count=max(1, int(outcome.get("retry_count") or 0) + 1),
            semantic_success=success,
            observed_effect=success
            and action_type
            in {
                "browser_extract",
                "structured_result_verification",
                "evidence_hash_verification",
            },
        ),
        evidence=LearningEvidenceRef(
            bundle_ids=_extract_bundle_ids(refs),
            content_hashes=[evidence_hash],
            reference_uris=refs + verifier_refs,
            verified=evidence_verified,
            redaction_status=redaction_status,
            verifier_version=verifier_version,
        ),
        governance=LearningGovernance(
            pii_class=PiiClass.UNKNOWN,
            consent_basis=(
                ConsentBasis.OPERATOR_REVIEW
                if source_kind == LearningSourceKind.HITL
                else ConsentBasis.SYSTEM_AUDIT
            ),
        ),
        timestamps=LearningTimestamps(
            observed_at=observed,
            ingested_at=ingested,
            updated_at=ingested,
        ),
    )


def learning_record_from_runtime_lesson(
    row: dict[str, Any],
    *,
    source_uri: str = "runtime-lessons://row",
    ingested_at: datetime | None = None,
) -> LearningRecord:
    """Convert a runtime lesson row using a timestamp-independent source hash."""
    stable_source = _without_volatile(row)
    success_value = row.get("success")
    error = _optional_text(
        row.get("error_signature")
        or row.get("last_error")
        or row.get("error")
        or row.get("error_type"),
    )
    if success_value is True:
        outcome = LearningOutcome.SUCCESS
    elif success_value is False or error:
        outcome = LearningOutcome.FAILURE
    else:
        outcome = LearningOutcome.UNKNOWN
    refs = _merge_artifact_refs(
        row.get("evidence_refs"),
        [row.get("screenshot_path")] if row.get("screenshot_path") else None,
    )
    observed = _parse_datetime(row.get("observed_at") or row.get("timestamp") or row.get("ts"))
    ingested = ingested_at or observed
    return LearningRecord(
        source=LearningRecordSource(
            kind=LearningSourceKind.RUNTIME_LESSON,
            source_uri=source_uri,
            source_hash=canonical_hash(stable_source),
        ),
        scope=LearningRecordScope(
            tenant_id=_optional_text(row.get("tenant_id")),
            user_id=_optional_text(row.get("user_id")),
            task_id=_optional_text(row.get("task_id")),
            run_id=_optional_text(row.get("run_id")),
            session_id=_optional_text(row.get("session_id")),
            trace_id=_optional_text(row.get("trace_id")),
            execution_id=_optional_text(row.get("execution_id")),
            step_id=_optional_text(row.get("step_id") or row.get("failed_step")),
            domain=_optional_text(row.get("domain")),
            task_type=_optional_text(row.get("task_type")),
            capability=_optional_text(row.get("capability") or row.get("failed_capability")),
            execution_context={
                "goal": row.get("goal") or row.get("instruction"),
                "suggestion": row.get("suggestion"),
                "parameters_fingerprint": row.get("parameters_fingerprint"),
                "replay_status": REPLAY_SCAFFOLD_STATUS,
            },
        ),
        signal=LearningSignal(
            polarity=_polarity(row.get("polarity"), outcome),
            outcome=outcome,
            error_signature=error,
            repeat_count=max(1, int(row.get("repeat_count") or row.get("count") or 1)),
            semantic_success=row.get("semantic_success"),
            observed_effect=row.get("observed_effect"),
        ),
        evidence=LearningEvidenceRef(
            bundle_ids=_extract_bundle_ids(refs),
            content_hashes=[canonical_hash(refs)] if refs else [],
            reference_uris=refs,
            verified=bool(row.get("evidence_verified")),
            redaction_status=_redaction_status(row.get("redaction_status")),
            verifier_version=_optional_text(row.get("verifier_version")),
        ),
        governance=LearningGovernance(
            pii_class=_pii_class(row.get("pii_class")),
            consent_basis=ConsentBasis.SYSTEM_AUDIT,
        ),
        timestamps=LearningTimestamps(
            observed_at=observed,
            ingested_at=ingested,
            updated_at=ingested,
        ),
    )


def learning_record_from_evidence_bundle_ref(
    ref: dict[str, Any],
    *,
    source_uri: str,
    verified: bool,
    verifier_version: str | None = None,
    ingested_at: datetime | None = None,
) -> LearningRecord:
    """Convert an evidence bundle reference into an audit-only canonical record."""
    stable_ref = _without_volatile(ref)
    hashes = sorted(str(value) for value in (ref.get("artifact_hashes") or {}).values())
    observed = _parse_datetime(ref.get("created_at"))
    ingested = ingested_at or observed
    bundle_id = _optional_text(ref.get("evidence_bundle_id"))
    return LearningRecord(
        source=LearningRecordSource(
            kind=LearningSourceKind.EVIDENCE,
            source_uri=source_uri,
            source_hash=canonical_hash(stable_ref),
        ),
        scope=LearningRecordScope(
            run_id=_optional_text(ref.get("run_id")),
            trace_id=_optional_text(ref.get("trace_id")),
            execution_id=_optional_text(ref.get("execution_id")),
            step_id=_optional_text(ref.get("step_id")),
            domain=_optional_text(ref.get("domain")),
            capability=_optional_text(ref.get("capability")),
            execution_context={
                "capture_stage": ref.get("capture_stage"),
                "producer": ref.get("producer"),
            },
        ),
        signal=LearningSignal(),
        evidence=LearningEvidenceRef(
            bundle_ids=[bundle_id] if bundle_id else [],
            content_hashes=hashes or [canonical_hash(stable_ref)],
            reference_uris=[source_uri],
            verified=verified,
            redaction_status=_redaction_status(ref.get("redaction_status")),
            verifier_version=verifier_version,
        ),
        governance=LearningGovernance(
            pii_class=PiiClass.UNKNOWN,
            consent_basis=ConsentBasis.SYSTEM_AUDIT,
        ),
        timestamps=LearningTimestamps(
            observed_at=observed,
            ingested_at=ingested,
            updated_at=ingested,
        ),
    )


def learning_record_from_hitl_response(
    metadata: dict[str, Any],
    *,
    evidence_verified: bool = False,
    ingested_at: datetime | None = None,
) -> LearningRecord:
    """Convert HITL response metadata without treating approval as promotion."""
    stable_source = _without_volatile(metadata)
    applied = bool(metadata.get("applied")) or str(metadata.get("status") or "").lower() in {
        "accepted",
        "approved",
        "completed",
    }
    observed = _parse_datetime(metadata.get("observed_at") or metadata.get("timestamp"))
    ingested = ingested_at or observed
    refs = _merge_artifact_refs(metadata.get("evidence_refs"))
    return LearningRecord(
        source=LearningRecordSource(
            kind=LearningSourceKind.HITL,
            source_uri=f"hitl://{metadata.get('request_id') or 'unknown'}",
            source_hash=canonical_hash(stable_source),
        ),
        scope=LearningRecordScope(
            user_id=_optional_text(metadata.get("user_id")),
            task_id=_optional_text(metadata.get("task_id")),
            run_id=_optional_text(metadata.get("run_id")),
            session_id=_optional_text(metadata.get("session_id")),
            trace_id=_optional_text(metadata.get("trace_id")),
            execution_id=_optional_text(metadata.get("execution_id")),
            step_id=_optional_text(metadata.get("step_id")),
            domain=_optional_text(metadata.get("domain")),
            capability=_optional_text(metadata.get("capability")),
            execution_context={
                "request_id": metadata.get("request_id"),
                "action": metadata.get("action"),
                "auto_approve": bool(metadata.get("auto_approve")),
                "automation_mode": bool(metadata.get("automation_mode")),
                "hidden_approval": bool(metadata.get("hidden_approval")),
                "replay_status": REPLAY_SCAFFOLD_STATUS,
            },
        ),
        signal=LearningSignal(
            polarity=LearningPolarity.POSITIVE if applied else LearningPolarity.NEUTRAL,
            outcome=LearningOutcome.SUCCESS if applied else LearningOutcome.BLOCKED,
            semantic_success=applied,
            observed_effect=False,
        ),
        evidence=LearningEvidenceRef(
            bundle_ids=_extract_bundle_ids(refs),
            content_hashes=[canonical_hash(refs)] if refs else [],
            reference_uris=refs,
            verified=evidence_verified,
            redaction_status=_redaction_status(metadata.get("redaction_status")),
            verifier_version=_optional_text(metadata.get("verifier_version")),
        ),
        governance=LearningGovernance(
            pii_class=_pii_class(metadata.get("pii_class")),
            consent_basis=ConsentBasis.OPERATOR_REVIEW,
        ),
        timestamps=LearningTimestamps(
            observed_at=observed,
            ingested_at=ingested,
            updated_at=ingested,
        ),
    )


def learning_record_from_qlora_source(
    row: dict[str, Any],
    *,
    source_uri: str = "qlora-source://row",
    ingested_at: datetime | None = None,
) -> LearningRecord:
    """Convert QLoRA row metadata into a candidate-only canonical record."""
    metadata = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
    explicit_hash = _optional_text(metadata.get("source_hash") or row.get("source_hash"))
    stable_source = _without_volatile(
        {
            "prompt": row.get("prompt"),
            "completion": row.get("completion"),
            "source": row.get("source"),
            "metadata": metadata,
        },
    )
    observed = _parse_datetime(metadata.get("observed_at") or row.get("timestamp"))
    ingested = ingested_at or observed
    refs = _merge_artifact_refs(metadata.get("evidence_refs"))
    verified = bool(metadata.get("evidence_verified"))
    success = str(metadata.get("polarity") or row.get("polarity") or "").lower() == "success"
    return LearningRecord(
        source=LearningRecordSource(
            kind=LearningSourceKind.QLORA_SOURCE,
            source_uri=source_uri,
            source_hash=explicit_hash or canonical_hash(stable_source),
        ),
        scope=LearningRecordScope(
            tenant_id=_optional_text(metadata.get("tenant_id")),
            user_id=_optional_text(metadata.get("user_id")),
            task_id=_optional_text(metadata.get("task_id")),
            run_id=_optional_text(metadata.get("run_id")),
            trace_id=_optional_text(metadata.get("trace_id")),
            step_id=_optional_text(metadata.get("step_id")),
            domain=_optional_text(metadata.get("domain")),
            task_type=_optional_text(metadata.get("task_type")),
            capability=_optional_text(metadata.get("capability")),
            execution_context={"dataset_source": row.get("source")},
        ),
        signal=LearningSignal(
            polarity=LearningPolarity.POSITIVE if success else LearningPolarity.NEUTRAL,
            outcome=LearningOutcome.SUCCESS if success else LearningOutcome.UNKNOWN,
            error_signature=_optional_text(metadata.get("error_signature")),
            repeat_count=max(1, int(metadata.get("repeat_count") or 1)),
            semantic_success=metadata.get("semantic_success"),
            observed_effect=metadata.get("observed_effect"),
        ),
        evidence=LearningEvidenceRef(
            bundle_ids=_extract_bundle_ids(refs),
            content_hashes=[canonical_hash(refs)] if refs else [],
            reference_uris=refs,
            verified=verified,
            redaction_status=_redaction_status(metadata.get("redaction_status")),
            verifier_version=_optional_text(metadata.get("verifier_version")),
        ),
        governance=LearningGovernance(
            pii_class=_pii_class(metadata.get("pii_class")),
            consent_basis=_consent_basis(metadata.get("consent_basis")),
            retention_class=RetentionClass.TRAINING_CANDIDATE_30D,
        ),
        timestamps=LearningTimestamps(
            observed_at=observed,
            ingested_at=ingested,
            updated_at=ingested,
        ),
    )


def aggregate_learning_records(records: list[LearningRecord]) -> list[LearningRecord]:
    """Aggregate duplicate records by stable idempotency key."""
    aggregated: dict[str, LearningRecord] = {}
    for record in records:
        existing = aggregated.get(record.idempotency_key)
        if existing is None:
            aggregated[record.idempotency_key] = record
            continue
        signal = existing.signal.model_copy(
            update={
                "repeat_count": existing.signal.repeat_count + record.signal.repeat_count,
            },
        )
        evidence = existing.evidence.model_copy(
            update={
                "bundle_ids": _unique_strings(
                    [*existing.evidence.bundle_ids, *record.evidence.bundle_ids],
                ),
                "content_hashes": _unique_strings(
                    [*existing.evidence.content_hashes, *record.evidence.content_hashes],
                ),
                "reference_uris": _unique_strings(
                    [*existing.evidence.reference_uris, *record.evidence.reference_uris],
                ),
                "verified": existing.evidence.verified or record.evidence.verified,
            },
        )
        timestamps = existing.timestamps.model_copy(
            update={
                "observed_at": min(
                    existing.timestamps.observed_at,
                    record.timestamps.observed_at,
                ),
                "ingested_at": min(
                    existing.timestamps.ingested_at,
                    record.timestamps.ingested_at,
                ),
                "updated_at": max(
                    existing.timestamps.updated_at,
                    record.timestamps.updated_at,
                ),
            },
        )
        aggregated[record.idempotency_key] = existing.model_copy(
            update={"signal": signal, "evidence": evidence, "timestamps": timestamps},
        )
    return sorted(aggregated.values(), key=lambda item: item.record_id)


def _score_recommendation(  # noqa: PLR0911
    record: LearningRecord,
    score: float,
) -> LearningRecommendation:
    if record.governance.pii_class == PiiClass.PROHIBITED:
        return LearningRecommendation.REJECT
    if (
        record.governance.pii_class in {PiiClass.SENSITIVE, PiiClass.UNKNOWN}
        and record.evidence.redaction_status
        in {
            RedactionStatus.FAILED,
            RedactionStatus.NOT_APPLIED,
        }
    ):
        return LearningRecommendation.QUARANTINE
    if record.source.kind == LearningSourceKind.QLORA_SOURCE:
        return (
            LearningRecommendation.QLORA_CANDIDATE
            if score >= _QLORA_SCORE_THRESHOLD
            else LearningRecommendation.QUARANTINE
        )
    if (
        record.signal.outcome == LearningOutcome.FAILURE
        and record.signal.repeat_count >= _MIN_REPEATED_FAILURE
        and record.evidence.verified
        and score >= _REVIEW_SCORE_THRESHOLD
    ):
        return LearningRecommendation.REVIEW_REQUIRED
    if (
        record.signal.outcome == LearningOutcome.SUCCESS
        and record.signal.semantic_success is True
        and record.signal.observed_effect is True
        and (record.evidence.verified or _is_manual_non_sensitive(record))
        and score >= _SHADOW_SCORE_THRESHOLD
    ):
        return LearningRecommendation.ADMIT_SHADOW
    if score < _REJECT_SCORE_THRESHOLD and record.signal.outcome == LearningOutcome.UNKNOWN:
        return LearningRecommendation.REJECT
    return LearningRecommendation.METRIC_ONLY


def _qlora_eligibility_errors(record: LearningRecord) -> list[str]:
    errors: list[str] = []
    if not record.evidence.verified:
        errors.append("qlora_requires_verified_evidence")
    if not record.source.source_hash:
        errors.append("qlora_requires_source_hash")
    if record.governance.retention_class != RetentionClass.TRAINING_CANDIDATE_30D:
        errors.append("qlora_requires_training_retention_class")
    if record.governance.pii_class not in _SAFE_MEMORY_PII_CLASSES:
        errors.append("qlora_requires_none_or_low_pii")
    if record.evidence.redaction_status not in _SAFE_REDACTION_STATUSES:
        errors.append("qlora_requires_safe_redaction_status")
    if record.governance.consent_basis == ConsentBasis.UNKNOWN:
        errors.append("qlora_requires_consent_basis")
    return errors


def _memory_eligibility_errors(record: LearningRecord) -> list[str]:
    errors: list[str] = []
    manual_non_sensitive = _is_manual_non_sensitive(record)
    if not record.evidence.verified and not manual_non_sensitive:
        errors.append("memory_requires_verified_evidence")
    if record.governance.pii_class not in _SAFE_MEMORY_PII_CLASSES:
        errors.append("memory_requires_none_or_low_pii")
    if record.evidence.redaction_status not in _SAFE_REDACTION_STATUSES:
        errors.append("memory_requires_safe_redaction_status")
    return errors


def _is_manual_non_sensitive(record: LearningRecord) -> bool:
    return (
        record.source.kind == LearningSourceKind.MANUAL_FEEDBACK
        and record.governance.pii_class == PiiClass.NONE
        and record.governance.consent_basis != ConsentBasis.UNKNOWN
        and record.evidence.redaction_status == RedactionStatus.NOT_REQUIRED
    )


def _is_audit_boundary(record: LearningRecord) -> bool:
    if record.source.kind in {LearningSourceKind.HITL, LearningSourceKind.TEACHER_JUDGE}:
        return True
    context = record.scope.execution_context or {}
    action_type = str(context.get("action_type") or "").lower()
    capability = str(record.scope.capability or "").lower()
    return any(
        marker in f"{action_type} {capability}"
        for marker in ("hitl", "policy", "safety", "approval", "verification")
    )


def _is_policy_change(record: LearningRecord) -> bool:
    if record.source.kind == LearningSourceKind.TEACHER_JUDGE:
        return True
    context = record.scope.execution_context or {}
    text = " ".join(
        [
            str(record.scope.capability or ""),
            str(context.get("action_type") or ""),
            str(context.get("candidate_type") or ""),
        ],
    ).lower()
    return "policy" in text


def _is_metric_only_audit_record(record: LearningRecord) -> bool:
    if record.source.kind == LearningSourceKind.EVIDENCE:
        return True
    return str(record.scope.capability or "").lower().startswith("verifier.")


def _without_volatile(value: Any) -> Any:  # noqa: ANN401
    if isinstance(value, dict):
        return {
            str(key): _without_volatile(item)
            for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))
            if str(key).lower() not in _VOLATILE_SOURCE_KEYS
        }
    if isinstance(value, (list, tuple)):
        return [_without_volatile(item) for item in value]
    return value


def _json_safe(value: Any) -> Any:  # noqa: ANN401
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, datetime):
        return value.astimezone(UTC).isoformat()
    if isinstance(value, dict):
        return {
            str(key): _json_safe(item)
            for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))
        }
    if isinstance(value, (list, tuple, set)):
        return [_json_safe(item) for item in value]
    return value


def _normalize_text(value: Any) -> str:  # noqa: ANN401
    return " ".join(str(value or "").strip().lower().split())


def _optional_text(value: Any) -> str | None:  # noqa: ANN401
    text = str(value or "").strip()
    return text or None


def _parse_datetime(value: Any) -> datetime:  # noqa: ANN401
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(float(value), tz=UTC)
    text = str(value or "").strip()
    if text:
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            pass
        else:
            return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)
    return datetime.fromtimestamp(0, tz=UTC)


def _extract_domain(action: dict[str, Any]) -> str | None:
    direct = _optional_text(action.get("domain"))
    if direct:
        return direct.lower()
    parameters = action.get("normalized_parameters")
    if isinstance(parameters, dict):
        value = _optional_text(parameters.get("domain"))
        return value.lower() if value else None
    return None


def _merge_artifact_refs(*values: Any) -> list[str]:  # noqa: ANN401
    refs: list[str] = []
    for value in values:
        items = value if isinstance(value, list) else ([value] if value else [])
        for item in items:
            if isinstance(item, dict):
                text = _optional_text(item.get("path") or item.get("uri"))
            else:
                text = _optional_text(item)
            if text:
                refs.append(text.replace("\\", "/"))
    return _unique_strings(refs)


def _extract_bundle_ids(refs: list[str]) -> list[str]:
    bundle_ids: list[str] = []
    for ref in refs:
        bundle_ids.extend(_EVIDENCE_BUNDLE_RE.findall(ref))
    return _unique_strings(bundle_ids)


def _polarity(value: Any, outcome: LearningOutcome) -> LearningPolarity:  # noqa: ANN401
    normalized = _normalize_text(value)
    aliases = {
        "success": LearningPolarity.POSITIVE,
        "positive": LearningPolarity.POSITIVE,
        "failure": LearningPolarity.NEGATIVE,
        "negative": LearningPolarity.NEGATIVE,
        "mixed": LearningPolarity.MIXED,
        "neutral": LearningPolarity.NEUTRAL,
        "unknown": LearningPolarity.NEUTRAL,
    }
    if normalized in aliases:
        return aliases[normalized]
    if outcome == LearningOutcome.SUCCESS:
        return LearningPolarity.POSITIVE
    if outcome == LearningOutcome.FAILURE:
        return LearningPolarity.NEGATIVE
    return LearningPolarity.NEUTRAL


def _redaction_status(value: Any) -> RedactionStatus:  # noqa: ANN401
    normalized = _normalize_text(value)
    aliases = {
        "redacted": RedactionStatus.APPLIED,
        "applied": RedactionStatus.APPLIED,
        "not_required": RedactionStatus.NOT_REQUIRED,
        "failed": RedactionStatus.FAILED,
        "not_applied": RedactionStatus.NOT_APPLIED,
        "unknown": RedactionStatus.UNKNOWN,
    }
    return aliases.get(normalized, RedactionStatus.UNKNOWN)


def _pii_class(value: Any) -> PiiClass:  # noqa: ANN401
    normalized = _normalize_text(value)
    try:
        return PiiClass(normalized)
    except ValueError:
        return PiiClass.UNKNOWN


def _consent_basis(value: Any) -> ConsentBasis:  # noqa: ANN401
    normalized = _normalize_text(value)
    try:
        return ConsentBasis(normalized)
    except ValueError:
        return ConsentBasis.UNKNOWN


def _unique_strings(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if value))


__all__ = [
    "LEARNING_ADMISSION_SCHEMA_VERSION",
    "LEARNING_RECORD_SCHEMA_VERSION",
    "REPLAY_SCAFFOLD_STATUS",
    "AdmissionState",
    "AdmissionTarget",
    "AllowedUse",
    "ConsentBasis",
    "LearningAdmissionDecision",
    "LearningEvidenceRef",
    "LearningGovernance",
    "LearningOutcome",
    "LearningPolarity",
    "LearningRecommendation",
    "LearningRecord",
    "LearningRecordScope",
    "LearningRecordSource",
    "LearningRetention",
    "LearningSignal",
    "LearningSourceKind",
    "LearningTimestamps",
    "LearningValueInputs",
    "LearningValueScore",
    "PiiClass",
    "RedactionStatus",
    "RetentionClass",
    "aggregate_learning_records",
    "apply_retention_classification",
    "canonical_hash",
    "classify_retention",
    "decide_learning_admission",
    "infer_learning_value_inputs",
    "learning_record_from_action_outcome",
    "learning_record_from_evidence_bundle_ref",
    "learning_record_from_hitl_response",
    "learning_record_from_qlora_source",
    "learning_record_from_runtime_lesson",
    "learning_record_identity",
    "score_learning_value",
]
