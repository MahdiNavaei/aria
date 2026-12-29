from __future__ import annotations

import json
from datetime import UTC, datetime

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
from aria.core.learning.shadow_review_service import ShadowReviewService
from scripts.demo.review_shadow_memory_admissions import run_review_cli


def _now() -> datetime:
    return datetime(2026, 6, 6, 0, 0, tzinfo=UTC)


def _create_store(tmp_path) -> str:
    service = ShadowReviewService(store_dir=tmp_path)
    record = LearningRecord(
        source=LearningRecordSource(
            kind=LearningSourceKind.ACTION_OUTCOME,
            source_uri="synthetic://phase73.8/cli",
            source_hash="sha256:source-cli",
        ),
        scope=LearningRecordScope(
            task_id="task-cli",
            run_id="run-cli",
            step_id="step-cli",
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
            bundle_ids=["evb_cli"],
            content_hashes=["sha256:evidence-cli"],
            reference_uris=["synthetic/cli/manifest.json"],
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
    return imported.candidate_id


def _payload(capsys) -> dict[str, object]:
    return json.loads(capsys.readouterr().out)


def test_cli_list_show_summary_and_export(tmp_path, capsys) -> None:
    candidate_id = _create_store(tmp_path)
    base = ["--store-dir", str(tmp_path)]

    assert run_review_cli([*base, "list", "--state", "shadow_quarantined"]) == 0
    assert _payload(capsys)["candidates"][0]["candidate_id"] == candidate_id

    assert run_review_cli([*base, "show", candidate_id]) == 0
    assert _payload(capsys)["candidate"]["candidate_id"] == candidate_id

    assert run_review_cli([*base, "summary"]) == 0
    assert _payload(capsys)["summary"]["candidate_count"] == 1

    assert run_review_cli([*base, "export"]) == 0
    export_payload = _payload(capsys)
    assert export_payload["ok"] is True
    assert (tmp_path / "review_summary.json").exists()
    assert (tmp_path / "manifest.json").exists()


def test_cli_transition_valid_and_invalid(tmp_path, capsys) -> None:
    candidate_id = _create_store(tmp_path)
    base = ["--store-dir", str(tmp_path)]

    assert (
        run_review_cli(
            [
                *base,
                "transition",
                candidate_id,
                "--to",
                "shadow_retired",
                "--reviewer",
                "operator",
                "--reason",
                "retire quarantined stale candidate",
                "--transition-id",
                "cli-tx-1",
            ],
        )
        == 0
    )
    assert _payload(capsys)["candidate"]["state"] == ShadowAdmissionState.SHADOW_RETIRED.value

    assert (
        run_review_cli(
            [
                *base,
                "transition",
                candidate_id,
                "--to",
                "active",
                "--reviewer",
                "operator",
                "--reason",
                "must fail closed",
                "--transition-id",
                "cli-tx-invalid",
            ],
        )
        == 2
    )
    assert "forbidden review target" in _payload(capsys)["error"]
