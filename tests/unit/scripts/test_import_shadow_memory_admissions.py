from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import TYPE_CHECKING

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
from scripts.demo.import_shadow_memory_admissions import import_shadow_memory_admissions

if TYPE_CHECKING:
    from pathlib import Path


def _now() -> datetime:
    return datetime(2026, 6, 6, 0, 0, tzinfo=UTC)


def _record(name: str, *, pii_class: PiiClass = PiiClass.NONE) -> LearningRecord:
    return LearningRecord(
        source=LearningRecordSource(
            kind=LearningSourceKind.ACTION_OUTCOME,
            source_uri=f"synthetic://phase73.7/{name}",
            source_hash=f"sha256:source-{name}",
        ),
        scope=LearningRecordScope(
            task_id=f"task-{name}",
            run_id="run-1",
            step_id="step-1",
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
            bundle_ids=[f"evb_{name}"],
            content_hashes=[f"sha256:evidence-{name}"],
            reference_uris=[f"synthetic/{name}/manifest.json"],
            verified=True,
            redaction_status=RedactionStatus.APPLIED
            if pii_class != PiiClass.UNKNOWN
            else RedactionStatus.NOT_APPLIED,
            verifier_version="test",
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
    target: AdmissionTarget,
    *,
    reasons: list[str],
) -> LearningAdmissionDecision:
    state = {
        AdmissionTarget.MEMORY_CANDIDATE: AdmissionState.ADMITTED_SHADOW,
        AdmissionTarget.QUARANTINE: AdmissionState.QUARANTINED,
        AdmissionTarget.REJECT: AdmissionState.REJECTED,
        AdmissionTarget.METRIC_ONLY: AdmissionState.SCORED,
    }[target]
    retention = RetentionClass.RAW_30D
    if target in {AdmissionTarget.QUARANTINE, AdmissionTarget.REJECT}:
        retention = RetentionClass.QUARANTINE
    return LearningAdmissionDecision(
        record_id=record.record_id,
        target=target,
        reason_codes=reasons,
        human_review_required=True,
        expiry_recommendation=None,
        evidence_requirements=[],
        allowed_use=AllowedUse.RETRIEVE_ONLY
        if target == AdmissionTarget.MEMORY_CANDIDATE
        else AllowedUse.AUDIT_ONLY,
        admission_state=state,
        retention_class=retention,
        score=0.7,
    )


def _write_dry_run(
    path: Path,
    records: list[LearningRecord],
    decisions: list[LearningAdmissionDecision],
) -> None:
    path.mkdir(parents=True)
    records_path = path / "learning_records.jsonl"
    decisions_path = path / "admission_decisions.jsonl"
    summary_path = path / "summary.json"
    records_path.write_text(
        "".join(json.dumps(row.model_dump(mode="json"), sort_keys=True) + "\n" for row in records),
        encoding="utf-8",
    )
    decisions_path.write_text(
        "".join(
            json.dumps(row.model_dump(mode="json"), sort_keys=True) + "\n"
            for row in decisions
        ),
        encoding="utf-8",
    )
    summary_path.write_text(json.dumps({"advisory_only": True}), encoding="utf-8")
    (path / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "phase73.learning_admission_dry_run.manifest.v1",
                "files": {
                    "learning_records.jsonl": _sha256(records_path),
                    "admission_decisions.jsonl": _sha256(decisions_path),
                    "summary.json": _sha256(summary_path),
                },
            },
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_import_skips_metric_only_and_persists_shadow_candidates(tmp_path) -> None:
    dry_run = tmp_path / "dry_run"
    output = tmp_path / "shadow"
    safe = _record("safe")
    quarantine = _record("quarantine", pii_class=PiiClass.UNKNOWN)
    rejected = _record("reject", pii_class=PiiClass.PROHIBITED)
    metric = _record("metric")
    _write_dry_run(
        dry_run,
        [safe, quarantine, rejected, metric],
        [
            _decision(safe, AdmissionTarget.MEMORY_CANDIDATE, reasons=["synthetic_safe"]),
            _decision(
                quarantine,
                AdmissionTarget.QUARANTINE,
                reasons=[
                    "unknown_pii_with_unapplied_redaction",
                    "privacy_or_provenance_quarantine",
                ],
            ),
            _decision(rejected, AdmissionTarget.REJECT, reasons=["prohibited_pii_rejected"]),
            _decision(
                metric,
                AdmissionTarget.METRIC_ONLY,
                reasons=["metric_only_no_memory_admission"],
            ),
        ],
    )

    result = import_shadow_memory_admissions(dry_run, output_dir=output, repo_root=tmp_path)

    assert result.memory_candidates_imported == 1
    assert result.quarantined_imported == 1
    assert result.rejected_imported == 1
    assert result.metric_only_skipped == 1
    assert (output / "manifest.json").exists()
    with ShadowAdmissionStore(output / "shadow_memory_admission.sqlite") as store:
        rows = store.list_candidates()
        summary = store.summary()
    assert len(rows) == 3
    assert summary["planner_visible_count"] == 0
    assert summary["operational_memory_writes"] == 0
    assert summary["qlora_dataset_writes"] == 0


def test_duplicate_import_increments_seen_count_without_duplicate_rows(tmp_path) -> None:
    dry_run = tmp_path / "dry_run"
    output = tmp_path / "shadow"
    quarantine = _record("quarantine", pii_class=PiiClass.UNKNOWN)
    _write_dry_run(
        dry_run,
        [quarantine],
        [
            _decision(
                quarantine,
                AdmissionTarget.QUARANTINE,
                reasons=[
                    "unknown_pii_with_unapplied_redaction",
                    "privacy_or_provenance_quarantine",
                ],
            ),
        ],
    )

    import_shadow_memory_admissions(dry_run, output_dir=output, repo_root=tmp_path)
    import_shadow_memory_admissions(dry_run, output_dir=output, repo_root=tmp_path)

    with ShadowAdmissionStore(output / "shadow_memory_admission.sqlite") as store:
        rows = store.list_candidates()
    assert len(rows) == 1
    assert rows[0]["seen_count"] == 2
