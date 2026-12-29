from __future__ import annotations

from datetime import UTC, datetime, timedelta

from aria.core.learning.records import (
    AdmissionState,
    AdmissionTarget,
    ConsentBasis,
    LearningEvidenceRef,
    LearningGovernance,
    LearningOutcome,
    LearningPolarity,
    LearningRecommendation,
    LearningRecord,
    LearningRecordScope,
    LearningRecordSource,
    LearningSignal,
    LearningSourceKind,
    LearningTimestamps,
    LearningValueInputs,
    PiiClass,
    RedactionStatus,
    RetentionClass,
    aggregate_learning_records,
    apply_retention_classification,
    classify_retention,
    decide_learning_admission,
    learning_record_from_action_outcome,
    learning_record_from_evidence_bundle_ref,
    learning_record_from_hitl_response,
    learning_record_from_qlora_source,
    learning_record_from_runtime_lesson,
    score_learning_value,
)


def _now() -> datetime:
    return datetime(2026, 6, 6, 0, 0, tzinfo=UTC)


def _record(  # noqa: PLR0913
    *,
    source_kind: LearningSourceKind = LearningSourceKind.ACTION_OUTCOME,
    outcome: LearningOutcome = LearningOutcome.SUCCESS,
    polarity: LearningPolarity = LearningPolarity.POSITIVE,
    repeat_count: int = 1,
    verified: bool = True,
    redaction: RedactionStatus = RedactionStatus.APPLIED,
    pii_class: PiiClass = PiiClass.NONE,
    consent: ConsentBasis = ConsentBasis.SYSTEM_AUDIT,
    capability: str = "web.extract",
    semantic_success: bool | None = True,
    observed_effect: bool | None = True,
    source_hash: str | None = "sha256:source",
    evidence_hash: str = "sha256:evidence",
) -> LearningRecord:
    return LearningRecord(
        source=LearningRecordSource(
            kind=source_kind,
            source_uri="test://source",
            source_hash=source_hash,
        ),
        scope=LearningRecordScope(
            task_id="task-1",
            run_id="run-1",
            step_id="step-1",
            domain="generic",
            capability=capability,
            execution_context={"replay_status": "scaffold_unverified"},
        ),
        signal=LearningSignal(
            polarity=polarity,
            outcome=outcome,
            error_signature="timeout" if outcome == LearningOutcome.FAILURE else None,
            repeat_count=repeat_count,
            semantic_success=semantic_success,
            observed_effect=observed_effect,
        ),
        evidence=LearningEvidenceRef(
            bundle_ids=["evb_test"],
            content_hashes=[evidence_hash],
            reference_uris=["evidence/test"],
            verified=verified,
            redaction_status=redaction,
            verifier_version="test",
        ),
        governance=LearningGovernance(
            pii_class=pii_class,
            consent_basis=consent,
        ),
        timestamps=LearningTimestamps(
            observed_at=_now(),
            ingested_at=_now(),
            updated_at=_now(),
        ),
    )


def _high_value_inputs() -> LearningValueInputs:
    return LearningValueInputs(
        severity=0.9,
        novelty=0.9,
        recurrence=0.9,
        uncertainty=0.5,
        human_feedback=0.5,
        business_impact=0.9,
        safety_relevance=0.8,
        replayability=1.0,
        redundancy=0.0,
        staleness=0.0,
        context_specificity_risk=0.0,
    )


def test_runtime_lesson_identity_ignores_timestamps() -> None:
    first = learning_record_from_runtime_lesson(
        {
            "goal": "Extract page title",
            "success": False,
            "error_signature": "timeout",
            "capability": "web.extract",
            "ts": 1,
        },
        ingested_at=_now(),
    )
    second = learning_record_from_runtime_lesson(
        {
            "goal": "Extract page title",
            "success": False,
            "error_signature": "timeout",
            "capability": "web.extract",
            "ts": 999,
        },
        ingested_at=_now() + timedelta(days=1),
    )

    assert first.record_id == second.record_id
    assert first.idempotency_key == second.idempotency_key


def test_changed_evidence_hash_changes_identity() -> None:
    first = _record(evidence_hash="sha256:first")
    second = _record(evidence_hash="sha256:second")

    assert first.record_id != second.record_id
    assert first.idempotency_key != second.idempotency_key


def test_retention_classifies_hitl_boundary_as_audit_365d() -> None:
    record = _record(source_kind=LearningSourceKind.HITL, capability="hitl.approve")

    retention = classify_retention(record)

    assert retention.retention_class == RetentionClass.AUDIT_365D
    assert retention.ttl_days == 365


def test_retention_classifies_routine_success_as_raw_30d() -> None:
    record = _record(
        verified=False,
        semantic_success=False,
        observed_effect=False,
        capability="task.create",
    )

    retention = classify_retention(record)

    assert retention.retention_class == RetentionClass.RAW_30D
    assert retention.ttl_days == 30


def test_retention_classifies_verified_repeated_failure_as_lesson_90d() -> None:
    record = _record(
        outcome=LearningOutcome.FAILURE,
        polarity=LearningPolarity.NEGATIVE,
        repeat_count=3,
        semantic_success=False,
        observed_effect=False,
    )

    retention = classify_retention(record)

    assert retention.retention_class == RetentionClass.LESSON_90D
    assert "verified_repeated_failure" in retention.reason_codes


def test_retention_quarantines_sensitive_unredacted_record() -> None:
    record = _record(
        pii_class=PiiClass.SENSITIVE,
        redaction=RedactionStatus.NOT_APPLIED,
    )

    retention = classify_retention(record)

    assert retention.retention_class == RetentionClass.QUARANTINE


def test_retention_quarantines_unknown_pii_when_redaction_was_not_applied() -> None:
    record = _record(
        pii_class=PiiClass.UNKNOWN,
        redaction=RedactionStatus.NOT_APPLIED,
    )

    assert classify_retention(record).retention_class == RetentionClass.QUARANTINE


def test_retention_quarantines_failed_redaction_and_sensitive_pii() -> None:
    failed_redaction = _record(
        pii_class=PiiClass.NONE,
        redaction=RedactionStatus.FAILED,
    )
    sensitive = _record(
        pii_class=PiiClass.SENSITIVE,
        redaction=RedactionStatus.APPLIED,
    )

    assert classify_retention(failed_redaction).retention_class == RetentionClass.QUARANTINE
    assert classify_retention(sensitive).retention_class == RetentionClass.QUARANTINE


def test_high_signal_failure_outscores_routine_success() -> None:
    failure = _record(
        outcome=LearningOutcome.FAILURE,
        polarity=LearningPolarity.NEGATIVE,
        repeat_count=3,
        semantic_success=False,
        observed_effect=False,
    )
    routine = _record(
        verified=False,
        semantic_success=False,
        observed_effect=False,
        capability="task.create",
    )

    assert score_learning_value(failure).score > score_learning_value(routine).score


def test_transient_one_off_failure_remains_metric_only() -> None:
    record = _record(
        outcome=LearningOutcome.FAILURE,
        polarity=LearningPolarity.NEGATIVE,
        repeat_count=1,
        verified=False,
        semantic_success=False,
        observed_effect=False,
    )
    score = score_learning_value(record)

    assert score.recommendation == LearningRecommendation.METRIC_ONLY
    assert decide_learning_admission(record, score).target == AdmissionTarget.METRIC_ONLY


def test_gold_success_with_evidence_can_be_shadow_memory_candidate() -> None:
    record = _record()
    score = score_learning_value(record, _high_value_inputs())

    decision = decide_learning_admission(record, score)

    assert score.recommendation == LearningRecommendation.ADMIT_SHADOW
    assert decision.target == AdmissionTarget.MEMORY_CANDIDATE
    assert decision.admission_state == AdmissionState.ADMITTED_SHADOW
    assert decision.allowed_use.value == "retrieve_only"


def test_memory_candidate_quarantined_when_pii_is_unknown_even_if_redacted() -> None:
    record = _record(
        pii_class=PiiClass.UNKNOWN,
        redaction=RedactionStatus.APPLIED,
    )
    score = score_learning_value(record, _high_value_inputs())

    decision = decide_learning_admission(record, score)

    assert decision.target == AdmissionTarget.QUARANTINE
    assert "memory_requires_none_or_low_pii" in decision.reason_codes


def test_memory_candidate_allows_safe_pii_and_safe_redaction() -> None:
    for pii_class in (PiiClass.NONE, PiiClass.LOW):
        for redaction in (RedactionStatus.APPLIED, RedactionStatus.NOT_REQUIRED):
            record = _record(pii_class=pii_class, redaction=redaction)
            score = score_learning_value(record, _high_value_inputs())

            decision = decide_learning_admission(record, score)

            assert decision.target == AdmissionTarget.MEMORY_CANDIDATE
            assert decision.admission_state == AdmissionState.ADMITTED_SHADOW


def test_explicit_non_sensitive_manual_feedback_can_skip_evidence() -> None:
    record = _record(
        source_kind=LearningSourceKind.MANUAL_FEEDBACK,
        verified=False,
        pii_class=PiiClass.NONE,
        redaction=RedactionStatus.NOT_REQUIRED,
        consent=ConsentBasis.USER_FEEDBACK,
    )
    score = score_learning_value(record, _high_value_inputs())

    decision = decide_learning_admission(record, score)

    assert decision.target == AdmissionTarget.MEMORY_CANDIDATE


def test_missing_evidence_cannot_become_memory_candidate() -> None:
    record = _record(verified=False)
    score = score_learning_value(record, _high_value_inputs())

    decision = decide_learning_admission(record, score)

    assert decision.target == AdmissionTarget.METRIC_ONLY
    assert "verified_evidence_required_for_memory_or_training" in decision.reason_codes


def test_qlora_candidate_requires_verified_safe_evidence_and_provenance() -> None:
    eligible = _record(
        source_kind=LearningSourceKind.QLORA_SOURCE,
        consent=ConsentBasis.USER_FEEDBACK,
    )
    retention = classify_retention(eligible)
    classified = apply_retention_classification(eligible, retention)
    score = score_learning_value(classified, _high_value_inputs())

    accepted = decide_learning_admission(classified, score, retention)
    unsafe = _record(
        source_kind=LearningSourceKind.QLORA_SOURCE,
        consent=ConsentBasis.USER_FEEDBACK,
        redaction=RedactionStatus.NOT_APPLIED,
    )
    unsafe_retention = classify_retention(unsafe)
    unsafe_score = score_learning_value(unsafe, _high_value_inputs())
    rejected = decide_learning_admission(unsafe, unsafe_score, unsafe_retention)

    assert accepted.target == AdmissionTarget.QLORA_CANDIDATE
    assert accepted.allowed_use.value == "qlora_candidate"
    assert rejected.target == AdmissionTarget.QUARANTINE


def test_qlora_candidate_blocked_without_consent_provenance_or_safe_redaction() -> None:
    cases = [
        _record(
            source_kind=LearningSourceKind.QLORA_SOURCE,
            consent=ConsentBasis.UNKNOWN,
        ),
        _record(
            source_kind=LearningSourceKind.QLORA_SOURCE,
            consent=ConsentBasis.USER_FEEDBACK,
            source_hash=None,
        ),
        _record(
            source_kind=LearningSourceKind.QLORA_SOURCE,
            consent=ConsentBasis.USER_FEEDBACK,
            redaction=RedactionStatus.UNKNOWN,
        ),
        _record(
            source_kind=LearningSourceKind.QLORA_SOURCE,
            consent=ConsentBasis.USER_FEEDBACK,
            pii_class=PiiClass.UNKNOWN,
        ),
    ]

    for record in cases:
        retention = classify_retention(record)
        classified = apply_retention_classification(record, retention)
        decision = decide_learning_admission(
            classified,
            score_learning_value(classified, _high_value_inputs()),
            retention,
        )
        assert decision.target == AdmissionTarget.QUARANTINE


def test_qlora_candidate_without_evidence_is_not_admitted() -> None:
    record = _record(
        source_kind=LearningSourceKind.QLORA_SOURCE,
        consent=ConsentBasis.USER_FEEDBACK,
        verified=False,
    )
    retention = classify_retention(record)
    classified = apply_retention_classification(record, retention)

    decision = decide_learning_admission(
        classified,
        score_learning_value(classified, _high_value_inputs()),
        retention,
    )

    assert decision.target == AdmissionTarget.METRIC_ONLY
    assert decision.allowed_use.value == "audit_only"


def test_hitl_approval_alone_does_not_promote_memory_or_policy() -> None:
    record = learning_record_from_hitl_response(
        {
            "request_id": "risk-1",
            "status": "accepted",
            "action": "approve",
            "task_id": "task-1",
            "capability": "web.navigate",
            "timestamp": _now().isoformat(),
            "evidence_refs": [{"path": "approval.json"}],
            "redaction_status": "applied",
        },
        evidence_verified=True,
    )
    score = score_learning_value(record, _high_value_inputs())

    decision = decide_learning_admission(record, score)

    assert decision.target == AdmissionTarget.METRIC_ONLY
    assert "hitl_approval_is_execution_authorization_only" in decision.reason_codes


def test_policy_change_requires_review_and_real_replay() -> None:
    record = _record(
        source_kind=LearningSourceKind.TEACHER_JUDGE,
        capability="policy.patch",
    )
    score = score_learning_value(record, _high_value_inputs())

    decision = decide_learning_admission(record, score)

    assert decision.target == AdmissionTarget.MEMORY_CANDIDATE
    assert decision.admission_state == AdmissionState.REVIEW_REQUIRED
    assert decision.replay_status == "scaffold_unverified"
    assert "deterministic_replay" in decision.evidence_requirements
    assert decision.allowed_use.value == "audit_only"


def test_evidence_and_verifier_records_remain_metric_only() -> None:
    evidence = _record(source_kind=LearningSourceKind.EVIDENCE)
    verifier = _record(capability="verifier.evidence_hash")

    evidence_decision = decide_learning_admission(
        evidence,
        score_learning_value(evidence, _high_value_inputs()),
    )
    verifier_decision = decide_learning_admission(
        verifier,
        score_learning_value(verifier, _high_value_inputs()),
    )

    assert evidence_decision.target == AdmissionTarget.METRIC_ONLY
    assert verifier_decision.target == AdmissionTarget.METRIC_ONLY
    assert "evidence_and_verifier_records_are_not_memory" in evidence_decision.reason_codes


def test_phase73_action_outcome_importer_creates_canonical_record() -> None:
    action = {
        "action_id": "act-1",
        "action_type": "browser_extract",
        "actor_component": "hand.browser_adapter",
        "capability": "web.extract",
        "task_id": "task-1",
        "run_id": "run-1",
        "execution_id": "exec-1",
        "step_id": "step-1",
        "timestamp": _now().isoformat(),
        "normalized_parameters": {"domain": "generic", "read_only": True},
        "safety_policy_decision": {"decision": "allow"},
        "evidence_refs": [{"path": "evidence/evb_test/manifest.json"}],
        "status": "executed",
    }
    outcome = {
        "action_id": "act-1",
        "success": True,
        "status": "completed",
        "learning_signal": "positive",
        "retry_count": 0,
        "evidence_refs": [{"path": "evidence/evb_test/manifest.json"}],
        "verifier_refs": [{"path": "verification.json"}],
    }

    record = learning_record_from_action_outcome(
        action,
        outcome,
        evidence_verified=True,
        redaction_status=RedactionStatus.APPLIED,
        default_domain="generic",
    )

    assert record.source.kind == LearningSourceKind.ACTION_OUTCOME
    assert record.scope.capability == "web.extract"
    assert record.scope.domain == "generic"
    assert record.signal.outcome == LearningOutcome.SUCCESS
    assert record.evidence.bundle_ids == ["evb_test"]
    assert record.record_id.startswith("lr_")


def test_duplicate_runtime_lessons_aggregate_by_stable_idempotency_key() -> None:
    first = learning_record_from_runtime_lesson(
        {
            "goal": "Extract title",
            "success": False,
            "error_signature": "timeout",
            "capability": "web.extract",
            "ts": 10,
        },
    )
    second = learning_record_from_runtime_lesson(
        {
            "goal": "Extract title",
            "success": False,
            "error_signature": "timeout",
            "capability": "web.extract",
            "ts": 20,
        },
    )

    aggregated = aggregate_learning_records([first, second])

    assert len(aggregated) == 1
    assert aggregated[0].signal.repeat_count == 2
    assert aggregated[0].record_id == first.record_id


def test_evidence_and_qlora_importers_preserve_governance_boundaries() -> None:
    evidence = learning_record_from_evidence_bundle_ref(
        {
            "evidence_bundle_id": "evb_test",
            "run_id": "run-1",
            "step_id": "step-1",
            "capability": "web.extract",
            "redaction_status": "redacted",
            "artifact_hashes": {"result.json": "abc"},
            "created_at": _now().isoformat(),
        },
        source_uri="evidence/evb_test/manifest.json",
        verified=True,
    )
    qlora = learning_record_from_qlora_source(
        {
            "prompt": "Observed state",
            "completion": "Safe response",
            "source": "manual",
            "metadata": {
                "source_hash": "sha256:source",
                "evidence_verified": True,
                "evidence_refs": [{"path": "evidence/evb_test/manifest.json"}],
                "redaction_status": "applied",
                "pii_class": "none",
                "consent_basis": "user_feedback",
                "polarity": "success",
                "semantic_success": True,
                "observed_effect": True,
            },
        },
    )

    assert evidence.source.kind == LearningSourceKind.EVIDENCE
    assert evidence.evidence.verified is True
    assert qlora.source.kind == LearningSourceKind.QLORA_SOURCE
    assert qlora.governance.retention_class == RetentionClass.TRAINING_CANDIDATE_30D
