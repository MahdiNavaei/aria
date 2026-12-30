"""Execution schemas for Brain <-> Hand contract."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class EvidenceLevel(str, Enum):
    """Evidence collection intensity."""

    NONE = "none"
    BASIC = "basic"
    FULL = "full"


class ErrorCategory(str, Enum):
    """Normalized execution error categories."""

    NETWORK = "network"
    TIMEOUT = "timeout"
    ELEMENT_NOT_FOUND = "element_not_found"
    VALIDATION = "validation"
    PERMISSION = "permission"
    TRUST_BLOCKED = "trust_blocked"
    ETAC_REJECTED = "etac_rejected"
    SEMANTIC_EMPTY_SUCCESS = "semantic_empty_success"
    SIDE_EFFECT_NOT_OBSERVED = "side_effect_not_observed"
    SYSTEM = "system"
    UNKNOWN = "unknown"


class UnifiedFailureType(str, Enum):
    """Domain-agnostic unified execution/planner outcome classification."""

    NONE = "none"
    PLAN_ERROR = "plan_error"
    STRUCTURAL_AMBIGUITY = "structural_ambiguity"
    ENVIRONMENT_MISMATCH = "environment_mismatch"
    EXTERNAL_BLOCK = "external_block"
    SIDE_EFFECT_NOT_OBSERVED = "side_effect_not_observed"
    SEMANTIC_EMPTY_SUCCESS = "semantic_empty_success"


class ExecutionContext(BaseModel):
    """Request-scoped context for execution."""

    trace_id: str = "unknown"
    step_id: str = "unknown"
    session_id: str
    domain: str = "unknown"
    timeout: int = 30
    retry_count: int = 0
    attempt: int = 1
    trust_level: str | None = None
    routing_decision_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ExecutionConfig(BaseModel):
    """Execution configuration knobs."""

    timeout_ms: int = 30_000
    retry_count: int = 2
    evidence_level: EvidenceLevel = EvidenceLevel.BASIC
    require_confirmation: bool = False
    windows_reliability_enabled: bool = True
    idempotency_ttl_seconds: int = 3600
    idempotency_wait_timeout_ms: int = 2500


class CapabilityCall(BaseModel):
    """Capability request from Brain to Hand."""

    call_id: str = Field(default_factory=lambda: f"call_{uuid4().hex[:12]}")
    capability: str
    parameters: dict[str, Any] = Field(default_factory=dict)
    ui_refs: list[str] = Field(default_factory=list)
    context: ExecutionContext
    execution_config: ExecutionConfig = Field(default_factory=ExecutionConfig)
    confirmation_token: str | None = None
    idempotency_key: str | None = None
    intent_id: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    def ensure_idempotency_key(self) -> str:
        """Generate idempotency key when absent."""
        if not self.idempotency_key:
            try:
                params_blob = json.dumps(
                    self.parameters or {},
                    sort_keys=True,
                    ensure_ascii=False,
                    default=str,
                )
            except Exception:  # noqa: BLE001
                params_blob = str(self.parameters)
            params_fingerprint = hashlib.sha256(params_blob.encode("utf-8")).hexdigest()[:12]
            self.idempotency_key = (
                f"{self.context.trace_id}:{self.context.step_id}:{int(self.context.attempt)}:"
                f"{self.capability}:{params_fingerprint}"
            )
        return self.idempotency_key


class ExecutionError(BaseModel):
    """Failure details for failed execution."""

    code: str
    message: str
    recoverable: bool = False
    category: ErrorCategory = ErrorCategory.UNKNOWN
    details: dict[str, Any] | None = None
    why_not_response_id: str | None = None


class Observation(BaseModel):
    """Observation payload captured by Hand."""

    observation_ref: str | None = None
    screenshot_ref: str | None = None
    dom_snapshot_ref: str | None = None
    current_url: str | None = None
    page_signature: str | None = None
    blockers: list[str] = Field(default_factory=list)
    visible_ui_refs: list[str] = Field(default_factory=list)
    window_title: str | None = None
    process_name: str | None = None


class RawObservation(BaseModel):
    """Deterministic, domain-agnostic raw signal snapshot for structural modeling."""

    domain: str = "unknown"
    capability: str | None = None
    source_kind: str = "execution_result"
    result_keys: list[str] = Field(default_factory=list)
    observation_keys: list[str] = Field(default_factory=list)
    text_tokens: list[str] = Field(default_factory=list)
    scalar_signals: dict[str, Any] = Field(default_factory=dict)
    collection_candidates: list[dict[str, Any]] = Field(default_factory=list)
    linkage_points: list[str] = Field(default_factory=list)
    affordance_hints: list[str] = Field(default_factory=list)
    raw_fingerprint: str | None = None


class StructureRepresentation(BaseModel):
    """Normalized structural representation inferred from raw observations."""

    domain: str = "unknown"
    hierarchy_identifiers: list[str] = Field(default_factory=list)
    collection_candidates: list[dict[str, Any]] = Field(default_factory=list)
    affinity_scores: dict[str, float] = Field(default_factory=dict)
    linkage_points: list[dict[str, Any]] = Field(default_factory=list)
    interaction_affordances: list[dict[str, Any]] = Field(default_factory=list)
    representation_fingerprint: str | None = None
    summary: dict[str, Any] = Field(default_factory=dict)


class SchemaModel(BaseModel):
    """Inferred schema model from structure representation."""

    domain: str = "unknown"
    inferred_entity_types: list[dict[str, Any]] = Field(default_factory=list)
    primary_key_candidates: list[str] = Field(default_factory=list)
    collection_boundaries: list[dict[str, Any]] = Field(default_factory=list)
    interaction_hypotheses: list[dict[str, Any]] = Field(default_factory=list)
    confidence_scores: dict[str, float] = Field(default_factory=dict)
    domain_hints: list[str] = Field(default_factory=list)
    schema_fingerprint: str | None = None


class DriftReport(BaseModel):
    """Deterministic structural drift comparison report."""

    changed: bool = False
    drift_kind: str = "none"
    topology_changed: bool = False
    schema_changed: bool = False
    affordance_changed: bool = False
    topology_change_score: float = Field(default=0.0, ge=0.0, le=1.0)
    entity_change_score: float = Field(default=0.0, ge=0.0, le=1.0)
    affordance_change_score: float = Field(default=0.0, ge=0.0, le=1.0)
    significance_score: float = Field(default=0.0, ge=0.0, le=1.0)
    added_identifiers: list[str] = Field(default_factory=list)
    removed_identifiers: list[str] = Field(default_factory=list)
    changed_collections: list[str] = Field(default_factory=list)
    changed_affordances: list[str] = Field(default_factory=list)
    summary: str | None = None


class StateSnapshot(BaseModel):
    """Domain-agnostic observable state snapshot."""

    domain: str = "unknown"
    snapshot_type: str = "generic"
    state_fingerprint: str | None = None
    primary_signature: str | None = None
    visible_content_hash: str | None = None
    affordance_signature: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class WebStateSnapshot(StateSnapshot):
    """Web/browser observable state snapshot."""

    snapshot_type: str = "web"
    url: str | None = None
    title: str | None = None
    frame_signature: str | None = None
    dom_tree_signature: str | None = None
    dom_topology_hash: str | None = None
    network_signature: str | None = None
    network_response_signature: str | None = None


class UIStateSnapshot(StateSnapshot):
    """Windows/desktop UI observable state snapshot."""

    snapshot_type: str = "ui"
    window_title: str | None = None
    ui_tree_signature: str | None = None
    control_hierarchy_signature: str | None = None
    control_count: int = 0
    label_hash: str | None = None


class DocStateSnapshot(StateSnapshot):
    """Document observable state snapshot (word/pdf/text structures)."""

    snapshot_type: str = "document"
    outline_signature: str | None = None
    section_signature: str | None = None
    body_structure_hash: str | None = None
    section_count: int = 0


class CLIStateSnapshot(StateSnapshot):
    """CLI observable state snapshot."""

    snapshot_type: str = "cli"
    stdout_hash: str | None = None
    stderr_hash: str | None = None
    token_pattern_signature: str | None = None
    structured_parse_signature: str | None = None
    exit_code: int | None = None


class APIStateSnapshot(StateSnapshot):
    """Vendor/API observable state snapshot."""

    snapshot_type: str = "api"
    status_code: int | None = None
    json_schema_signature: str | None = None
    payload_entity_signature: str | None = None
    payload_hash: str | None = None
    entity_count: int = 0


class StateDiffReport(BaseModel):
    """Domain-agnostic observable state diff report."""

    effect_occurred: bool = False
    changes: dict[str, Any] = Field(default_factory=dict)
    domain_hint: str = "unknown"
    diff_fingerprint: str | None = None
    diff_type: str = "generic"
    significance_score: float = Field(default=0.0, ge=0.0, le=1.0)
    summary: str | None = None


class WebStateDiff(StateDiffReport):
    """Web state diff details."""

    diff_type: str = "web"
    dom_topology_changed: bool = False
    network_changed: bool = False
    visible_content_changed: bool = False
    affordance_changed: bool = False


class UIStateDiff(StateDiffReport):
    """Desktop UI state diff details."""

    diff_type: str = "ui"
    controls_changed: bool = False
    labels_changed: bool = False
    hierarchy_changed: bool = False
    affordance_changed: bool = False


class DocStateDiff(StateDiffReport):
    """Document state diff details."""

    diff_type: str = "document"
    outline_changed: bool = False
    sections_changed: bool = False
    body_structure_changed: bool = False


class CLIStateDiff(StateDiffReport):
    """CLI state diff details."""

    diff_type: str = "cli"
    stdout_changed: bool = False
    stderr_changed: bool = False
    exit_code_changed: bool = False
    semantic_structure_changed: bool = False


class APIStateDiff(StateDiffReport):
    """API/vendor response state diff details."""

    diff_type: str = "api"
    status_code_changed: bool = False
    schema_changed: bool = False
    entity_count_changed: bool = False
    payload_changed: bool = False


class PredictedTrajectory(BaseModel):
    """Predicted multi-step imagined rollout summary from world model."""

    horizon: int = 0
    initial_state_signature: str | None = None
    predicted_states: list[dict[str, Any]] = Field(default_factory=list)
    predicted_diffs: list[dict[str, Any]] = Field(default_factory=list)
    predicted_semantic_success_likelihood: float = Field(default=0.0, ge=0.0, le=1.0)
    predicted_failure_risk: float = Field(default=0.0, ge=0.0, le=1.0)
    predicted_effect_score: float = Field(default=0.0, ge=0.0, le=1.0)
    trajectory_fingerprint: str | None = None


class ActionSequenceScore(BaseModel):
    """Score for a predicted candidate action sequence."""

    action_sequence: list[dict[str, Any]] = Field(default_factory=list)
    horizon: int = 0
    score: float = 0.0
    semantic_success_likelihood: float = Field(default=0.0, ge=0.0, le=1.0)
    unified_failure_risk: float = Field(default=0.0, ge=0.0, le=1.0)
    structural_drift_risk: float = Field(default=0.0, ge=0.0, le=1.0)
    environment_effect_score: float = Field(default=0.0, ge=0.0, le=1.0)
    predicted_trajectory: PredictedTrajectory | None = None
    rationale: str | None = None


class WorldModelSummary(BaseModel):
    """Summary of world-model update/prediction state (deterministic advisory metadata)."""

    model_version: str = "phase47.world_model.v1"
    transition_count: int = 0
    domain_transition_counts: dict[str, int] = Field(default_factory=dict)
    action_pattern_count: int = 0
    mean_prediction_similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    recent_prediction_similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    memory_retrieval_count: int = 0
    update_fingerprint: str | None = None
    notes: list[str] = Field(default_factory=list)


class EvidenceBundleRef(BaseModel):
    """Reference to raw evidence bundle persisted in artifact store."""

    evidence_bundle_id: str
    execution_id: str | None = None
    step_id: str | None = None
    trace_id: str | None = None
    run_id: str | None = None
    domain: str = "unknown"
    capability: str = "unknown"
    capture_stage: str = "unknown"
    producer: str = "unknown"
    artifact_paths: list[str] = Field(default_factory=list)
    artifact_hashes: dict[str, str] = Field(default_factory=dict)
    artifact_types: dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    redaction_status: str = "unknown"
    evidence_quality_score: float = Field(default=0.0, ge=0.0, le=1.0)


class DecisionContextSummary(BaseModel):
    """Compact, machine-readable summary of a runtime decision."""

    decision_id: str
    decision_type: str
    inputs_summary: dict[str, Any] = Field(default_factory=dict)
    selected_option: str | None = None
    selection_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    selection_reason_codes: list[str] = Field(default_factory=list)
    alternatives_count: int = 0
    top_alternatives: list[dict[str, Any]] = Field(default_factory=list)
    fallback_used: bool = False
    fallback_reason: str | None = None
    score_breakdown_ref: str | None = None
    evidence_bundle_ref: EvidenceBundleRef | None = None


class RootCauseFeatures(BaseModel):
    """Typed root-cause and readiness/effect classification for outcomes."""

    failure_stage: str = "unknown"
    failure_type: str = "unknown"
    failure_subtype: str | None = None
    deterministic_vs_nondeterministic: str = "unknown"
    readiness_state: str = "unknown"
    effect_observed: bool | None = None
    preconditions_missing: list[str] = Field(default_factory=list)
    root_cause_hypotheses: list[str] = Field(default_factory=list)
    missing_evidence_flags: list[str] = Field(default_factory=list)
    classification_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    domain_facet: dict[str, Any] | None = None
    tool_facet: dict[str, Any] | None = None
    ui_state_facet: dict[str, Any] | None = None
    network_facet: dict[str, Any] | None = None


class TeacherCritiqueConsumptionRecord(BaseModel):
    """Traceable linkage between teacher critique, judge verdict, and runtime use."""

    teacher_request_id: str
    teacher_critique_id: str
    trigger_reason: str
    evidence_bundle_refs_shown_to_teacher: list[EvidenceBundleRef] = Field(default_factory=list)
    consumed_by_brain: bool = False
    consumed_by_executor_policy: bool = False
    affected_decision_ids: list[str] = Field(default_factory=list)
    applied_suggestion_ids: list[str] = Field(default_factory=list)
    outcome_after_apply: str = "inconclusive"
    judge_verdict_id: str | None = None
    judge_required: bool = False


class TeacherTriggerSummary(BaseModel):
    """Deterministic summary of teacher-trigger evaluation and linkage availability."""

    should_trigger: bool = False
    trigger_reason_codes: list[str] = Field(default_factory=list)
    selected_trigger_reason: str | None = None
    suppressed_by_backoff: bool = False
    suppressed_by_run_limit: bool = False
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    diagnostics: dict[str, Any] = Field(default_factory=dict)
    trigger_event_id: str | None = None
    evidence_bundle_refs: list[EvidenceBundleRef] = Field(default_factory=list)
    decision_ids: list[str] = Field(default_factory=list)
    teacher_request_id: str | None = None
    teacher_critique_id: str | None = None
    judge_verdict_id: str | None = None


class LearningEffectRecord(BaseModel):
    """Close-the-loop record that proves whether learning improved runtime behavior."""

    learning_source: str
    learning_item_id: str
    retrieved_at_step_id: str | None = None
    applied_at_decision_id: str | None = None
    error_signature_before: str | None = None
    error_signature_after: str | None = None
    before_signature_available: bool = False
    after_signature_available: bool = False
    same_condition_repeat_count: int = 0
    effect_verdict: str = "inconclusive"
    effect_verdict_reason: str | None = None
    confidence_delta: float = 0.0
    evidence_bundle_refs: list[EvidenceBundleRef] = Field(default_factory=list)


class ProducerComplianceSummary(BaseModel):
    """Producer/runtime-path telemetry compliance summary for QA and governance."""

    producer_name: str
    contract_version: str = "learning_plane.v1"
    supports_evidence_bundle_ref: bool = False
    supports_decision_context_summary: bool = False
    supports_root_cause_features: bool = False
    supports_teacher_trigger_trace: bool = False
    supports_learning_effect_trace: bool = False
    compliance_score: float = Field(default=0.0, ge=0.0, le=1.0)
    notes: list[str] = Field(default_factory=list)


class ExecutionResult(BaseModel):
    """Execution result from Hand to Brain."""

    execution_id: str = Field(default_factory=lambda: f"exec_{uuid4().hex[:12]}")
    call_id: str
    success: bool
    status: str = "completed"
    result: dict[str, Any] | None = None
    error: ExecutionError | None = None
    observation: Observation | None = None
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    duration_ms: int | None = None
    learning_eligible: bool = True
    semantic_success: bool = True
    semantic_score: float = Field(default=1.0, ge=0.0, le=1.0)
    semantic_reason: str | None = None
    structured_outcome_summary: dict[str, Any] | None = None
    unified_failure_type: UnifiedFailureType = UnifiedFailureType.NONE
    structured_observation: RawObservation | None = None
    structure_representation: StructureRepresentation | None = None
    inferred_schema: SchemaModel | None = None
    drift_report: DriftReport | None = None
    pre_action_state: StateSnapshot | None = None
    post_action_state: StateSnapshot | None = None
    state_diff_report: StateDiffReport | None = None
    predicted_trajectory_scores: list[ActionSequenceScore] = Field(default_factory=list)
    world_model_delta_summary: WorldModelSummary | None = None
    adaptive_decision_summary: dict[str, Any] | None = None
    hierarchical_planning_summary: dict[str, Any] | None = None
    simulation_divergence_summary: dict[str, Any] | None = None
    multi_view_prediction_summary: dict[str, Any] | None = None
    cross_view_score_summary: dict[str, Any] | None = None
    planner_policy_learning_summary: dict[str, Any] | None = None
    skill_extraction_summary: dict[str, Any] | None = None
    skill_admission_summary: dict[str, Any] | None = None
    skill_retrieval_summary: dict[str, Any] | None = None
    skill_reuse_summary: dict[str, Any] | None = None
    skill_composition_summary: dict[str, Any] | None = None
    api_synthesis_summary: dict[str, Any] | None = None
    learning_signal_fusion_summary: dict[str, Any] | None = None
    learning_driven_planning_summary: dict[str, Any] | None = None
    policy_application_summary: dict[str, Any] | None = None
    skill_influence_summary: dict[str, Any] | None = None
    world_model_influence_summary: dict[str, Any] | None = None
    go_no_go_readiness_summary: dict[str, Any] | None = None
    state_sufficiency_summary: dict[str, Any] | None = None
    observation_fabric_summary: dict[str, Any] | None = None
    evidence_bundle_ref: EvidenceBundleRef | None = None
    decision_context_summary: DecisionContextSummary | None = None
    root_cause_features: RootCauseFeatures | None = None
    teacher_trigger_summary: TeacherTriggerSummary | None = None
    teacher_critique_consumption: TeacherCritiqueConsumptionRecord | None = None
    learning_effect_record: LearningEffectRecord | None = None
    producer_compliance_summary: ProducerComplianceSummary | None = None

    def mark_completed(self, *, success: bool) -> None:
        """Finalize timing and success status."""
        self.success = success
        if not success:
            # A failed or blocked action never represents semantic success.
            self.semantic_success = False
            self.semantic_score = 0.0
            self.semantic_reason = self.semantic_reason or "execution_failed"
            if self.status in {"blocked", "duplicate_prevented"}:
                self.learning_eligible = False
        self.completed_at = datetime.now(UTC)
        delta = self.completed_at - self.started_at
        self.duration_ms = int(delta.total_seconds() * 1000)
