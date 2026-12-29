"""Import advisory learning-admission decisions into an isolated shadow store."""

# ruff: noqa: T201

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aria.core.learning.records import (
    AdmissionTarget,
    LearningAdmissionDecision,
    LearningRecord,
)
from aria.core.learning.shadow_admission_store import (
    SHADOW_ADMISSION_DB_NAME,
    SHADOW_ADMISSION_SCHEMA_VERSION,
    SHADOW_PENDING_TARGETS,
    ShadowAdmissionStore,
)

IMPORT_SUMMARY_SCHEMA_VERSION = "phase73.shadow_memory_admission.import_summary.v1"
IMPORT_MANIFEST_SCHEMA_VERSION = "phase73.shadow_memory_admission.manifest.v1"


@dataclass(frozen=True)
class ShadowAdmissionImportSummary:
    """Summary returned by the shadow admission importer."""

    output_dir: str
    store_path: str
    manifest_path: str
    imported_count: int
    memory_candidates_imported: int
    quarantined_imported: int
    rejected_imported: int
    metric_only_skipped: int


def import_shadow_memory_admissions(
    dry_run_dir: str | Path,
    *,
    output_dir: str | Path,
    repo_root: str | Path,
) -> ShadowAdmissionImportSummary:
    """Import memory/quarantine/reject decisions into a review-only shadow store."""
    source = Path(dry_run_dir).resolve()
    output = Path(output_dir).resolve()
    root = Path(repo_root).resolve()
    verification = verify_dry_run_manifest(source)
    if not verification["ok"]:
        msg = f"dry-run manifest verification failed: {verification['errors']}"
        raise ValueError(msg)

    records = {
        record.record_id: record
        for record in (
            LearningRecord.model_validate(row)
            for row in _read_jsonl(source / "learning_records.jsonl")
        )
    }
    decisions = [
        LearningAdmissionDecision.model_validate(row)
        for row in _read_jsonl(source / "admission_decisions.jsonl")
    ]
    output.mkdir(parents=True, exist_ok=True)
    imported_at = datetime.now(UTC)
    store_path = output / SHADOW_ADMISSION_DB_NAME
    imported_results = []
    skipped = Counter()
    target_counts = Counter()
    state_counts = Counter()
    with ShadowAdmissionStore(store_path) as store:
        for decision in decisions:
            if decision.target not in SHADOW_PENDING_TARGETS:
                skipped[decision.target.value] += 1
                continue
            record = records.get(decision.record_id)
            if record is None:
                msg = f"decision references missing record: {decision.record_id}"
                raise ValueError(msg)
            result = store.import_candidate(record, decision, imported_at=imported_at)
            imported_results.append(result)
            target_counts[decision.target.value] += 1
            state_counts[result.state.value] += 1
        store_summary = store.summary()

    summary_path = output / "import_summary.json"
    summary_payload = {
        "schema_version": IMPORT_SUMMARY_SCHEMA_VERSION,
        "generated_at": imported_at.isoformat(),
        "source_dry_run_dir": _relative_or_absolute(source, root),
        "output_dir": _relative_or_absolute(output, root),
        "store_path": _relative_or_absolute(store_path, root),
        "dry_run_manifest_verified": verification["ok"],
        "dry_run_files_verified": verification["files_checked"],
        "record_count": len(records),
        "decision_count": len(decisions),
        "imported_count": len(imported_results),
        "memory_candidates_imported": target_counts[AdmissionTarget.MEMORY_CANDIDATE.value],
        "quarantined_imported": target_counts[AdmissionTarget.QUARANTINE.value],
        "rejected_imported": target_counts[AdmissionTarget.REJECT.value],
        "metric_only_skipped": skipped[AdmissionTarget.METRIC_ONLY.value],
        "qlora_candidates_skipped": skipped[AdmissionTarget.QLORA_CANDIDATE.value],
        "state_counts": dict(sorted(state_counts.items())),
        "store_summary": store_summary,
        "advisory_only": True,
        "memory_writes": 0,
        "qlora_dataset_writes": 0,
        "runtime_policy_mutations": 0,
        "planner_behavior_changes": 0,
    }
    _write_json(summary_path, summary_payload)
    manifest_path = output / "manifest.json"
    manifest = {
        "schema_version": IMPORT_MANIFEST_SCHEMA_VERSION,
        "store_schema_version": SHADOW_ADMISSION_SCHEMA_VERSION,
        "files": {
            store_path.name: _sha256_file(store_path),
            summary_path.name: _sha256_file(summary_path),
        },
    }
    _write_json(manifest_path, manifest)
    return ShadowAdmissionImportSummary(
        output_dir=str(output),
        store_path=str(store_path),
        manifest_path=str(manifest_path),
        imported_count=len(imported_results),
        memory_candidates_imported=target_counts[AdmissionTarget.MEMORY_CANDIDATE.value],
        quarantined_imported=target_counts[AdmissionTarget.QUARANTINE.value],
        rejected_imported=target_counts[AdmissionTarget.REJECT.value],
        metric_only_skipped=skipped[AdmissionTarget.METRIC_ONLY.value],
    )


def verify_dry_run_manifest(dry_run_dir: Path) -> dict[str, Any]:
    """Verify the upstream admission dry-run manifest hashes."""
    manifest_path = dry_run_dir / "manifest.json"
    if not manifest_path.exists():
        return {"ok": False, "errors": ["missing_manifest"], "files_checked": 0}
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"ok": False, "errors": ["malformed_manifest"], "files_checked": 0}
    files = manifest.get("files")
    if not isinstance(files, dict):
        return {"ok": False, "errors": ["manifest_files_missing"], "files_checked": 0}
    errors = []
    for name, expected in files.items():
        path = dry_run_dir / str(name)
        if not path.exists():
            errors.append(f"missing:{name}")
        elif _sha256_file(path) != str(expected):
            errors.append(f"hash_mismatch:{name}")
    return {"ok": not errors, "errors": errors, "files_checked": len(files)}


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        payload = json.loads(line)
        if not isinstance(payload, dict):
            msg = f"JSONL row is not an object: {path}"
            raise TypeError(msg)
        rows.append(payload)
    return rows


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _relative_or_absolute(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def main() -> int:
    """Run the Phase 73.7 shadow admission importer."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dry_run_dir", type=Path)
    parser.add_argument("--repo-root", type=Path, default=Path())
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    result = import_shadow_memory_admissions(
        args.dry_run_dir,
        output_dir=args.output_dir,
        repo_root=args.repo_root,
    )
    print(
        json.dumps(
            {
                "ok": True,
                "output_dir": result.output_dir,
                "store_path": result.store_path,
                "manifest_path": result.manifest_path,
                "imported_count": result.imported_count,
                "memory_candidates_imported": result.memory_candidates_imported,
                "quarantined_imported": result.quarantined_imported,
                "rejected_imported": result.rejected_imported,
                "metric_only_skipped": result.metric_only_skipped,
            },
            indent=2,
            sort_keys=True,
        ),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
