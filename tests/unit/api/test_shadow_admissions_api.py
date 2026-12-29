from __future__ import annotations

from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.testclient import TestClient

from aria.api.routes.shadow_admissions import router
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
from aria.core.learning.shadow_admission_store import ShadowAdmissionStore
from aria.core.learning.shadow_review_service import ShadowReviewService


def _now() -> datetime:
    return datetime(2026, 6, 6, 0, 0, tzinfo=UTC)


def _client_with_store(monkeypatch, tmp_path) -> tuple[TestClient, str]:
    monkeypatch.setenv("ARIA_SHADOW_ADMISSION_STORE_DIR", str(tmp_path))
    service = ShadowReviewService(store_dir=tmp_path)
    record = LearningRecord(
        source=LearningRecordSource(
            kind=LearningSourceKind.ACTION_OUTCOME,
            source_uri="synthetic://phase73.8/api",
            source_hash="sha256:source-api",
        ),
        scope=LearningRecordScope(
            task_id="task-api",
            run_id="run-api",
            step_id="step-api",
            domain="generic",
            capability="web.extract",
        ),
        signal=LearningSignal(
            polarity=LearningPolarity.POSITIVE,
            outcome=LearningOutcome.SUCCESS,
            semantic_success=True,
            observed_effect=True,
        ),
        evidence=LearningEvidenceRef(
            bundle_ids=["evb_api"],
            content_hashes=["sha256:evidence-api"],
            reference_uris=["synthetic/api/manifest.json"],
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
    decision = LearningAdmissionDecision(
        record_id=record.record_id,
        target=AdmissionTarget.QUARANTINE,
        reason_codes=["unknown_pii_with_unapplied_redaction", "privacy_or_provenance_quarantine"],
        human_review_required=True,
        expiry_recommendation=None,
        evidence_requirements=[],
        allowed_use=AllowedUse.AUDIT_ONLY,
        admission_state=AdmissionState.QUARANTINED,
        retention_class=RetentionClass.QUARANTINE,
        score=0.5,
    )
    with ShadowAdmissionStore(service.store_path) as store:
        imported = store.import_candidate(record, decision, imported_at=_now())
    app = FastAPI()
    app.include_router(router, prefix="/api")
    return TestClient(app), imported.candidate_id


def test_api_list_detail_and_summary(monkeypatch, tmp_path) -> None:
    client, candidate_id = _client_with_store(monkeypatch, tmp_path)

    list_response = client.get("/api/learning/shadow-admissions?state=shadow_quarantined")
    detail_response = client.get(f"/api/learning/shadow-admissions/{candidate_id}")
    summary_response = client.get("/api/learning/shadow-admissions/summary")

    assert list_response.status_code == 200
    assert list_response.json()["candidates"][0]["candidate_id"] == candidate_id
    assert detail_response.status_code == 200
    assert detail_response.json()["candidate"]["candidate_id"] == candidate_id
    assert summary_response.status_code == 200
    assert summary_response.json()["summary"]["candidate_count"] == 1


def test_api_review_valid_transition_and_rejects_active(monkeypatch, tmp_path) -> None:
    client, candidate_id = _client_with_store(monkeypatch, tmp_path)

    valid = client.post(
        f"/api/learning/shadow-admissions/{candidate_id}/review",
        json={
            "to_state": "shadow_retired",
            "reviewer": "operator",
            "reason": "retire quarantined stale candidate",
            "transition_id": "api-tx-1",
        },
    )
    invalid = client.post(
        f"/api/learning/shadow-admissions/{candidate_id}/review",
        json={
            "to_state": "active",
            "reviewer": "operator",
            "reason": "must fail closed",
            "transition_id": "api-tx-invalid",
        },
    )

    assert valid.status_code == 200
    assert valid.json()["candidate"]["state"] == "shadow_retired"
    assert invalid.status_code == 400
    assert "forbidden review target" in invalid.json()["detail"]
