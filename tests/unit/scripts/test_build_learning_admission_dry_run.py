from __future__ import annotations

import hashlib
import json
from typing import TYPE_CHECKING

import pytest

from aria.core.artifacts.evidence_bundle import write_evidence_bundle
from scripts.demo.build_learning_admission_dry_run import build_learning_admission_dry_run

if TYPE_CHECKING:
    from pathlib import Path


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    path.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )


def _source_trace(repo_root: Path) -> Path:
    source = repo_root / "output" / "phase73" / "trace"
    source.mkdir(parents=True)
    evidence_base = repo_root / "data" / "artifacts" / "evidence" / "2026-06-06"
    ref = write_evidence_bundle(
        base_dir=evidence_base,
        execution_id="exec-1",
        step_id="step-1",
        run_id="run-1",
        domain="generic",
        capability="web.extract",
        redaction_status="redacted",
        evidence_quality_score=1.0,
        artifacts={"result.json": {"page_title": "Python"}},
        evidence_bundle_id="evb_test",
    )
    evidence_manifest = evidence_base / "evb_test" / "manifest.json"
    verification = source / "verification.json"
    _write_json(verification, {"ok": True})
    action = {
        "schema_version": "phase73.action_ledger.v1",
        "action_id": "act-1",
        "action_type": "browser_extract",
        "actor_component": "hand.browser_adapter",
        "capability": "web.extract",
        "task_id": "task-1",
        "run_id": "run-1",
        "execution_id": "exec-1",
        "step_id": "step-1",
        "timestamp": "2026-06-06T00:00:00+00:00",
        "normalized_parameters": {"domain": "generic", "read_only": True},
        "safety_policy_decision": {"decision": "allow"},
        "evidence_refs": [
            {
                "path": evidence_manifest.relative_to(repo_root).as_posix(),
                "ref_type": "artifact",
            },
        ],
        "status": "executed",
    }
    outcome = {
        "schema_version": "phase73.outcome_ledger.v1",
        "action_id": "act-1",
        "success": True,
        "status": "completed",
        "learning_signal": "positive",
        "retry_count": 0,
        "evidence_refs": action["evidence_refs"],
        "verifier_refs": [
            {
                "path": verification.relative_to(repo_root).as_posix(),
                "ref_type": "artifact",
            },
        ],
    }
    action_path = source / "action_ledger.jsonl"
    outcome_path = source / "outcome_ledger.jsonl"
    summary_path = source / "summary.json"
    _write_jsonl(action_path, [action])
    _write_jsonl(outcome_path, [outcome])
    _write_json(summary_path, {"advisory_only": True, "evidence_ref": ref.model_dump(mode="json")})
    _write_json(
        source / "manifest.json",
        {
            "schema_version": "phase73.learning_trace.manifest.v1",
            "files": {
                action_path.name: _sha256(action_path),
                outcome_path.name: _sha256(outcome_path),
                summary_path.name: _sha256(summary_path),
            },
        },
    )
    return source


def test_dry_run_writes_hash_manifest_without_memory_or_qlora_mutation(tmp_path) -> None:
    repo_root = tmp_path / "repo"
    source = _source_trace(repo_root)
    output = repo_root / "output" / "phase73" / "admission"
    memory_path = repo_root / "data" / "memory"
    qlora_path = repo_root / "data" / "qlora"

    result = build_learning_admission_dry_run(
        source,
        output_dir=output,
        repo_root=repo_root,
    )

    assert result.record_count == 2
    assert result.decision_count == 2
    assert (output / "learning_records.jsonl").exists()
    assert (output / "admission_decisions.jsonl").exists()
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    for name, expected in manifest["files"].items():
        assert _sha256(output / name) == expected
    summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
    decisions = [
        json.loads(line)
        for line in (output / "admission_decisions.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert summary["advisory_only"] is True
    assert summary["memory_writes"] == 0
    assert summary["qlora_dataset_writes"] == 0
    assert summary["evidence_manifest_count"] == 1
    assert summary["evidence_manifests_verified"] == 1
    assert summary["evidence_manifests_failed"] == 0
    assert all(item["advisory_only"] is True for item in decisions)
    assert all(item["admission_state"] != "active" for item in decisions)
    assert not memory_path.exists()
    assert not qlora_path.exists()


def test_dry_run_rejects_tampered_source_manifest(tmp_path) -> None:
    repo_root = tmp_path / "repo"
    source = _source_trace(repo_root)
    with (source / "action_ledger.jsonl").open("a", encoding="utf-8") as handle:
        handle.write("{}\n")

    with pytest.raises(ValueError, match="Source manifest verification failed"):
        build_learning_admission_dry_run(
            source,
            output_dir=repo_root / "output" / "phase73" / "admission",
            repo_root=repo_root,
        )
