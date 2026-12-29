from __future__ import annotations

import hashlib
import json
import sqlite3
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
from scripts.demo.import_shadow_memory_admissions import import_shadow_memory_admissions
from scripts.demo.verify_shadow_memory_admission import verify_shadow_memory_admission

if TYPE_CHECKING:
    from pathlib import Path


def _now() -> datetime:
    return datetime(2026, 6, 6, 0, 0, tzinfo=UTC)


def _record() -> LearningRecord:
    return LearningRecord(
        source=LearningRecordSource(
            kind=LearningSourceKind.ACTION_OUTCOME,
            source_uri="synthetic://phase73.7/quarantine",
            source_hash="sha256:source",
        ),
        scope=LearningRecordScope(
            task_id="task-1",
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
            bundle_ids=["evb_quarantine"],
            content_hashes=["sha256:evidence"],
            reference_uris=["synthetic/evidence/manifest.json"],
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
        expiry_recommendation=None,
        evidence_requirements=[],
        allowed_use=AllowedUse.AUDIT_ONLY,
        admission_state=AdmissionState.QUARANTINED,
        retention_class=RetentionClass.QUARANTINE,
        score=0.4,
    )


def _write_dry_run(path: Path, record: LearningRecord, decision: LearningAdmissionDecision) -> None:
    path.mkdir(parents=True)
    records_path = path / "learning_records.jsonl"
    decisions_path = path / "admission_decisions.jsonl"
    summary_path = path / "summary.json"
    records_path.write_text(
        json.dumps(record.model_dump(mode="json"), sort_keys=True) + "\n",
        encoding="utf-8",
    )
    decisions_path.write_text(
        json.dumps(decision.model_dump(mode="json"), sort_keys=True) + "\n",
        encoding="utf-8",
    )
    summary_path.write_text(json.dumps({"advisory_only": True}), encoding="utf-8")
    _write_manifest(path)


def _write_manifest(path: Path) -> None:
    files = {
        "shadow_memory_admission.sqlite": path / "shadow_memory_admission.sqlite",
        "import_summary.json": path / "import_summary.json",
    }
    if all(file_path.exists() for file_path in files.values()):
        (path / "manifest.json").write_text(
            json.dumps(
                {
                    "schema_version": "phase73.shadow_memory_admission.manifest.v1",
                    "files": {
                        name: hashlib.sha256(file_path.read_bytes()).hexdigest()
                        for name, file_path in files.items()
                    },
                },
                indent=2,
                sort_keys=True,
            ),
            encoding="utf-8",
        )
        return

    dry_files = {
        "learning_records.jsonl": path / "learning_records.jsonl",
        "admission_decisions.jsonl": path / "admission_decisions.jsonl",
        "summary.json": path / "summary.json",
    }
    (path / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "phase73.learning_admission_dry_run.manifest.v1",
                "files": {
                    name: hashlib.sha256(file_path.read_bytes()).hexdigest()
                    for name, file_path in dry_files.items()
                },
            },
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )


def _verified_output(tmp_path: Path) -> Path:
    dry_run = tmp_path / "dry_run"
    output = tmp_path / "shadow"
    record = _record()
    _write_dry_run(dry_run, record, _decision(record))
    import_shadow_memory_admissions(dry_run, output_dir=output, repo_root=tmp_path)
    return output


def test_verifier_accepts_valid_shadow_store(tmp_path) -> None:
    output = _verified_output(tmp_path)

    result = verify_shadow_memory_admission(output, repo_root=tmp_path)

    assert result["ok"] is True
    assert result["candidate_count"] == 1
    assert result["manifest_verified"] is True


def test_verifier_catches_active_candidate_contamination(tmp_path) -> None:
    output = _verified_output(tmp_path)
    conn = sqlite3.connect(output / "shadow_memory_admission.sqlite")
    conn.execute("UPDATE candidates SET state = 'active'")
    conn.commit()
    conn.close()
    _write_manifest(output)

    result = verify_shadow_memory_admission(output, repo_root=tmp_path)

    assert result["ok"] is False
    assert any(error.startswith("invalid_state:") for error in result["errors"])
    assert any(error.startswith("active_candidate_contamination:") for error in result["errors"])


def test_verifier_catches_manifest_hash_mismatch(tmp_path) -> None:
    output = _verified_output(tmp_path)
    with (output / "import_summary.json").open("a", encoding="utf-8") as handle:
        handle.write("\n")

    result = verify_shadow_memory_admission(output, repo_root=tmp_path)

    assert result["ok"] is False
    assert "hash_mismatch:import_summary.json" in result["errors"]
