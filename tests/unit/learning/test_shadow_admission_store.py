from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from aria.core.learning.records import (
    AdmissionState,
    AdmissionTarget,
    AllowedUse,
    ConsentBasis,
    LearningAdmissionDecision,
    LearningEvidenceRef,
    LearningGovernance,
    LearningOutcome,
    LearningPolarity,
    LearningRecord,
    LearningRecordScope,
    LearningRecordSource,
    LearningSignal,
    LearningSourceKind,
    LearningTimestamps,
    PiiClass,
    RedactionStatus,
    RetentionClass,
    classify_retention,
    decide_learning_admission,
    score_learning_value,
)
from aria.core.learning.shadow_admission_store import (
    ShadowAdmissionState,
    ShadowAdmissionStore,
)


def _now() -> datetime:
    return datetime(2026, 6, 6, 0, 0, tzinfo=UTC)


def _record(
    *,
    pii_class: PiiClass = PiiClass.NONE,
    redaction: RedactionStatus = RedactionStatus.APPLIED,
    evidence_hash: str = "sha256:evidence",
) -> LearningRecord:
    return LearningRecord(
        source=LearningRecordSource(
            kind=LearningSourceKind.ACTION_OUTCOME,
            source_uri="synthetic://phase73.7/source",
            source_hash="sha256:source",
        ),
        scope=LearningRecordScope(
            task_id="synthetic-task",
            run_id="synthetic-run",
            step_id="synthetic-step",
            domain="generic",
            capability="web.extract",
            execution_context={"synthetic": True},
        ),
        signal=LearningSignal(
            polarity=LearningPolarity.POSITIVE,
            outcome=LearningOutcome.SUCCESS,
            repeat_count=1,
            semantic_success=True,
            observed_effect=True,
        ),
        evidence=LearningEvidenceRef(
            bundle_ids=["evb_synthetic"],
            content_hashes=[evidence_hash],
            reference_uris=["synthetic/evidence/manifest.json"],
            verified=True,
            redaction_status=redaction,
            verifier_version="synthetic-test",
        ),
        governance=LearningGovernance(
            pii_class=pii_class,
            consent_basis=ConsentBasis.SYSTEM_AUDIT,
        ),
        timestamps=LearningTimestamps(
            observed_at=_now(),
            ingested_at=_now(),
            updated_at=_now(),
        ),
    )


def _decision(
    record: LearningRecord,
    *,
    target: AdmissionTarget = AdmissionTarget.MEMORY_CANDIDATE,
    state: AdmissionState = AdmissionState.ADMITTED_SHADOW,
    reason_codes: list[str] | None = None,
    retention_class: RetentionClass = RetentionClass.RAW_30D,
) -> LearningAdmissionDecision:
    return LearningAdmissionDecision(
        record_id=record.record_id,
        target=target,
        reason_codes=reason_codes or ["synthetic_safe_memory_candidate"],
        human_review_required=True,
        expiry_recommendation=_now() + timedelta(days=30),
        evidence_requirements=[],
        allowed_use=AllowedUse.RETRIEVE_ONLY
        if target == AdmissionTarget.MEMORY_CANDIDATE
        else AllowedUse.AUDIT_ONLY,
        admission_state=state,
        retention_class=retention_class,
        score=0.75,
    )


def test_store_insert_upsert_is_idempotent(tmp_path) -> None:
    record = _record()
    decision = _decision(record)
    with ShadowAdmissionStore(tmp_path / "shadow.sqlite") as store:
        first = store.import_candidate(record, decision, imported_at=_now())
        second = store.import_candidate(record, decision, imported_at=_now() + timedelta(minutes=1))
        rows = store.list_candidates()

    assert first.inserted is True
    assert second.inserted is False
    assert second.seen_count == 2
    assert len(rows) == 1
    assert rows[0]["created_at"] == _now().isoformat()
    assert rows[0]["state"] == ShadowAdmissionState.SHADOW_REVIEW_REQUIRED.value


def test_quarantine_state_is_not_downgraded_by_reimport(tmp_path) -> None:
    record = _record(evidence_hash="sha256:quarantine")
    quarantine = _decision(
        record,
        target=AdmissionTarget.QUARANTINE,
        state=AdmissionState.QUARANTINED,
        reason_codes=["unknown_pii_with_unapplied_redaction", "privacy_or_provenance_quarantine"],
        retention_class=RetentionClass.QUARANTINE,
    )
    memory = _decision(record)
    with ShadowAdmissionStore(tmp_path / "shadow.sqlite") as store:
        store.import_candidate(record, quarantine, imported_at=_now())
        second = store.import_candidate(record, memory, imported_at=_now() + timedelta(minutes=1))
        row = store.get_candidate(second.candidate_id)

    assert second.state == ShadowAdmissionState.SHADOW_QUARANTINED
    assert row is not None
    assert row["state"] == ShadowAdmissionState.SHADOW_QUARANTINED.value
    assert row["admission_target"] == AdmissionTarget.QUARANTINE.value
    assert row["allowed_use"] == AllowedUse.AUDIT_ONLY.value
    assert row["retention_class"] == RetentionClass.QUARANTINE.value


def test_synthetic_safe_record_becomes_shadow_review_required(tmp_path) -> None:
    record = _record()
    decision = decide_learning_admission(
        record,
        score_learning_value(record),
        classify_retention(record),
    )
    with ShadowAdmissionStore(tmp_path / "shadow.sqlite") as store:
        result = store.import_candidate(record, decision, imported_at=_now())

    assert decision.target == AdmissionTarget.MEMORY_CANDIDATE
    assert result.state == ShadowAdmissionState.SHADOW_REVIEW_REQUIRED


def test_unknown_pii_unapplied_redaction_enters_shadow_quarantine(tmp_path) -> None:
    record = _record(
        pii_class=PiiClass.UNKNOWN,
        redaction=RedactionStatus.NOT_APPLIED,
        evidence_hash="sha256:unsafe",
    )
    retention = classify_retention(record)
    decision = decide_learning_admission(record, score_learning_value(record), retention)
    with ShadowAdmissionStore(tmp_path / "shadow.sqlite") as store:
        result = store.import_candidate(record, decision, imported_at=_now())

    assert decision.target == AdmissionTarget.QUARANTINE
    assert result.state == ShadowAdmissionState.SHADOW_QUARANTINED


def test_prohibited_pii_enters_shadow_rejected(tmp_path) -> None:
    record = _record(pii_class=PiiClass.PROHIBITED, evidence_hash="sha256:reject")
    retention = classify_retention(record)
    decision = decide_learning_admission(record, score_learning_value(record), retention)
    with ShadowAdmissionStore(tmp_path / "shadow.sqlite") as store:
        result = store.import_candidate(record, decision, imported_at=_now())

    assert decision.target == AdmissionTarget.REJECT
    assert result.state == ShadowAdmissionState.SHADOW_REJECTED


def test_metric_only_cannot_be_imported_as_candidate(tmp_path) -> None:
    record = _record()
    decision = _decision(
        record,
        target=AdmissionTarget.METRIC_ONLY,
        state=AdmissionState.SCORED,
        reason_codes=["metric_only_no_memory_admission"],
    )
    with (
        ShadowAdmissionStore(tmp_path / "shadow.sqlite") as store,
        pytest.raises(ValueError, match="unsupported shadow admission target"),
    ):
        store.import_candidate(record, decision, imported_at=_now())


def test_review_transitions_append_audit_records(tmp_path) -> None:
    record = _record()
    decision = _decision(record)
    with ShadowAdmissionStore(tmp_path / "shadow.sqlite") as store:
        imported = store.import_candidate(record, decision, imported_at=_now())
        store.transition_candidate(
            imported.candidate_id,
            to_state=ShadowAdmissionState.SHADOW_QUARANTINED,
            transition_id="transition-1",
            reviewer="phase73-test",
            reason="manual review requires redaction confirmation",
            transitioned_at=_now() + timedelta(minutes=1),
        )
        store.transition_candidate(
            imported.candidate_id,
            to_state=ShadowAdmissionState.SHADOW_QUARANTINED,
            transition_id="transition-1",
            reviewer="phase73-test",
            reason="manual review requires redaction confirmation",
            transitioned_at=_now() + timedelta(minutes=2),
        )
        row = store.get_candidate(imported.candidate_id)
        transitions = store.list_transitions()

    assert row is not None
    assert row["state"] == ShadowAdmissionState.SHADOW_QUARANTINED.value
    assert len(transitions) == 1
    assert transitions[0]["from_state"] == ShadowAdmissionState.SHADOW_REVIEW_REQUIRED.value


def test_invalid_transitions_fail_and_no_active_state_is_modelled(tmp_path) -> None:
    record = _record()
    decision = _decision(record)
    with ShadowAdmissionStore(tmp_path / "shadow.sqlite") as store:
        imported = store.import_candidate(record, decision, imported_at=_now())
        with pytest.raises(ValueError, match="invalid transition"):
            store.transition_candidate(
                imported.candidate_id,
                to_state=ShadowAdmissionState.SHADOW_RETIRED,
                transition_id="transition-invalid",
                reviewer="phase73-test",
                reason="cannot retire pending review directly",
                transitioned_at=_now() + timedelta(minutes=1),
            )

    with pytest.raises(ValueError, match="active"):
        ShadowAdmissionState("active")

def test_reimport_preserves_explicit_human_disposition(tmp_path) -> None:
    record = _record()
    decision = _decision(record)
    with ShadowAdmissionStore(tmp_path / "shadow.sqlite") as store:
        first = store.import_candidate(record, decision, imported_at=_now())
        store.transition_candidate(
            first.candidate_id,
            to_state=ShadowAdmissionState.SHADOW_REJECTED,
            transition_id="review-1",
            reviewer="synthetic-reviewer",
            reason="reviewed and rejected",
            transitioned_at=_now() + timedelta(minutes=1),
        )
        store.import_candidate(record, decision, imported_at=_now() + timedelta(minutes=2))
        row = store.get_candidate(first.candidate_id)
        assert row is not None
        assert row["state"] == ShadowAdmissionState.SHADOW_REJECTED.value
        assert row["reviewer"] == "synthetic-reviewer"
        assert row["disposition"] == ShadowAdmissionState.SHADOW_REJECTED.value
        assert row["disposition_reason"] == "reviewed and rejected"
        assert row["disposed_at"] == (_now() + timedelta(minutes=1)).isoformat()
        assert row["seen_count"] == 2
        assert len(store.list_transitions()) == 1
