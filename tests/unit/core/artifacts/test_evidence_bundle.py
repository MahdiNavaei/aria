from __future__ import annotations

import json

from aria.core.artifacts.evidence_bundle import (
    load_evidence_bundle_ref,
    verify_evidence_bundle,
    write_evidence_bundle,
)


def test_write_and_verify_evidence_bundle(tmp_path) -> None:  # noqa: ANN001
    ref = write_evidence_bundle(
        base_dir=tmp_path,
        execution_id="exec1",
        step_id="step1",
        trace_id="trace1",
        run_id="run1",
        domain="web",
        capability="web.extract",
        capture_stage="after_extract",
        producer="qa_bridge",
        redaction_status="redacted",
        evidence_quality_score=0.75,
        summary={"rows_found": 0},
        redaction_report={"pii_removed": True},
        artifacts={
            "snapshot.json": {"links_count": 12, "candidate_count": 3},
            "note.txt": "candidate selection before scoring",
        },
        evidence_bundle_id="evb_test",
    )
    manifest = tmp_path / "evb_test" / "manifest.json"
    assert manifest.exists()
    loaded = load_evidence_bundle_ref(manifest)
    assert loaded.evidence_bundle_id == ref.evidence_bundle_id
    result = verify_evidence_bundle(manifest)
    assert result["ok"] is True
    assert result["checked_count"] == 2


def test_evidence_bundle_manifest_core_files_present(tmp_path) -> None:  # noqa: ANN001
    write_evidence_bundle(
        base_dir=tmp_path,
        artifacts={"a.json": {"x": 1}},
        evidence_bundle_id="evb_core",
    )
    root = tmp_path / "evb_core"
    for name in ("manifest.json", "summary.json", "hashes.json", "redaction_report.json"):
        assert (root / name).exists()
    payload = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    assert payload["manifest_schema_version"] == "learning_plane.evidence_bundle.manifest.v1"

