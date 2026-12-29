from __future__ import annotations

import sqlite3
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
)
from aria.core.learning.shadow_admission_store import ShadowAdmissionState, ShadowAdmissionStore
from aria.core.learning.shadow_review_service import (
    ShadowCandidateFilter,
    ShadowReviewError,
    ShadowReviewService,
)
from scripts.demo.verify_shadow_memory_admission import verify_shadow_memory_admission


def _now() -> datetime:
    return datetime(2026, 6, 6, 0, 0, tzinfo=UTC)


def _record(name: str, *, domain: str = "generic") -> LearningRecord:
    return LearningRecord(
        source=LearningRecordSource(
            kind=LearningSourceKind.ACTION_OUTCOME,
            source_uri=f"synthetic://phase73.8/{name}",
            source_hash=f"sha256:source-{name}",
        ),
        scope=LearningRecordScope(
            task_id=f"task-{name}",
            run_id="run-1",
            step_id="step-1",
            domain=domain,
            capability="web.extract",
        ),
        signal=LearningSignal(
            polarity=LearningPolarity.POSITIVE,
            outcome=LearningOutcome.SUCCESS,
            semantic_success=True,
            observed_effect=True,
        ),
        evidence=LearningEvidenceRef(
            bundle_ids=[f"evb_{name}"],
            content_hashes=[f"sha256:evidence-{name}"],
            reference_uris=[f"synthetic/{name}/manifest.json"],
            verified=True,
            redaction_status=RedactionStatus.NOT_APPLIED,
            verifier_version="test",
        ),
        governance=LearningGovernance(
            pii_class=PiiClass.UNKNOWN,
            consent_basis=ConsentBasis.SYSTEM_AUDIT,
        ),
        timestamps=LearningTimestamps(
            observed_at=_now(),
            ingested_at=_now(),
            updated_at=_now(),
        ),
    )


def _decision(record: LearningRecord) -> LearningAdmissionDecision:
    return LearningAdmissionDecision(
        record_id=record.record_id,
        target=AdmissionTarget.QUARANTINE,
        reason_codes=["unknown_pii_with_unapplied_redaction", "privacy_or_provenance_quarantine"],
        human_review_required=True,
        expiry_recommendation=_now() + timedelta(days=30),
        evidence_requirements=[],
        allowed_use=AllowedUse.AUDIT_ONLY,
        admission_state=AdmissionState.QUARANTINED,
        retention_class=RetentionClass.QUARANTINE,
        score=0.42,
    )


def _service_with_candidate(tmp_path, name: str = "one") -> tuple[ShadowReviewService, str]:
    service = ShadowReviewService(store_dir=tmp_path)
    record = _record(name)
    with ShadowAdmissionStore(service.store_path) as store:
        imported = store.import_candidate(record, _decision(record), imported_at=_now())
    return service, imported.candidate_id


def test_service_list_filter_and_get(tmp_path) -> None:
    service, candidate_id = _service_with_candidate(tmp_path)

    rows = service.list_candidates(
        ShadowCandidateFilter(
            state=ShadowAdmissionState.SHADOW_QUARANTINED.value,
            admission_target=AdmissionTarget.QUARANTINE.value,
            pii_class=PiiClass.UNKNOWN.value,
            redaction_status=RedactionStatus.NOT_APPLIED.value,
            source_kind=LearningSourceKind.ACTION_OUTCOME.value,
            task_id="task-one",
            domain="generic",
            min_score=0.4,
            requires_human_review=True,
        ),
    )
    detail = service.get_candidate(candidate_id)

    assert [row["candidate_id"] for row in rows] == [candidate_id]
    assert detail["candidate_id"] == candidate_id
    assert detail["evidence_refs"] == ["synthetic/one/manifest.json"]
    assert detail["allowed_next_states"] == [ShadowAdmissionState.SHADOW_RETIRED.value]


def test_service_valid_transition_and_idempotency(tmp_path) -> None:
    service, candidate_id = _service_with_candidate(tmp_path)

    first = service.review_candidate(
        candidate_id,
        to_state=ShadowAdmissionState.SHADOW_RETIRED.value,
        reviewer="operator",
        reason="retire quarantined stale candidate",
        transition_id="tx-1",
    )
    second = service.review_candidate(
        candidate_id,
        to_state=ShadowAdmissionState.SHADOW_RETIRED.value,
        reviewer="operator",
        reason="retire quarantined stale candidate",
        transition_id="tx-1",
    )
    summary = service.export_review_summary()

    assert first["state"] == ShadowAdmissionState.SHADOW_RETIRED.value
    assert second["state"] == ShadowAdmissionState.SHADOW_RETIRED.value
    assert summary["transition_count"] == 1
    assert summary["contamination"]["active_candidates"] == 0


def test_service_invalid_transition_rejected(tmp_path) -> None:
    service, candidate_id = _service_with_candidate(tmp_path)

    with pytest.raises(ValueError, match="invalid transition"):
        service.review_candidate(
            candidate_id,
            to_state=ShadowAdmissionState.SHADOW_REVIEW_REQUIRED.value,
            reviewer="operator",
            reason="invalid backwards transition",
            transition_id="tx-invalid",
        )


def test_service_requires_review_metadata(tmp_path) -> None:
    service, candidate_id = _service_with_candidate(tmp_path)

    with pytest.raises(ValueError, match="reviewer is required"):
        service.review_candidate(
            candidate_id,
            to_state=ShadowAdmissionState.SHADOW_RETIRED.value,
            reviewer="",
            reason="missing reviewer",
            transition_id="tx-missing-reviewer",
        )


def test_service_rejects_active_planner_visible_and_qlora_targets(tmp_path) -> None:
    service, candidate_id = _service_with_candidate(tmp_path)

    for forbidden in ("active", "planner_visible", "qlora_dataset", "operational_memory"):
        with pytest.raises(ShadowReviewError, match="forbidden review target"):
            service.review_candidate(
                candidate_id,
                to_state=forbidden,
                reviewer="operator",
                reason="must fail closed",
                transition_id=f"tx-{forbidden}",
            )


def test_service_export_writes_review_summary_and_manifest(tmp_path) -> None:
    service, _candidate_id = _service_with_candidate(tmp_path)

    summary = service.write_review_artifacts()

    assert summary["candidate_count"] == 1
    assert (tmp_path / "review_summary.json").exists()
    assert (tmp_path / "manifest.json").exists()


def test_verifier_catches_invalid_audit_rows(tmp_path) -> None:
    service, candidate_id = _service_with_candidate(tmp_path)
    conn = sqlite3.connect(service.store_path)
    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute(
        """
        INSERT INTO transition_audit (
            transition_id, candidate_id, from_state, to_state, reviewer, reason, transitioned_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "bad-audit",
            candidate_id,
            ShadowAdmissionState.SHADOW_QUARANTINED.value,
            ShadowAdmissionState.SHADOW_REVIEW_REQUIRED.value,
            "operator",
            "invalid backwards transition",
            _now().isoformat(),
        ),
    )
    conn.commit()
    conn.close()
    service.write_review_artifacts()

    result = verify_shadow_memory_admission(tmp_path, repo_root=tmp_path)
    assert result["ok"] is False
    assert any(error.startswith("audit_invalid_transition:") for error in result["errors"])
