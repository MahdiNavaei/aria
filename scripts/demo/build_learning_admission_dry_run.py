"""Build hash-manifested canonical learning records and advisory decisions."""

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

from aria.core.artifacts.evidence_bundle import verify_evidence_bundle
from aria.core.learning.records import (
    LearningAdmissionDecision,
    LearningRecord,
    RedactionStatus,
    aggregate_learning_records,
    apply_retention_classification,
    classify_retention,
    decide_learning_admission,
    learning_record_from_action_outcome,
    learning_record_from_evidence_bundle_ref,
    score_learning_value,
)

DRY_RUN_SCHEMA_VERSION = "phase73.learning_admission_dry_run.v1"
DRY_RUN_MANIFEST_SCHEMA_VERSION = "phase73.learning_admission_dry_run.manifest.v1"


@dataclass(frozen=True)
class AdmissionDryRunResult:
    """Summary returned by the dry-run builder."""

    output_dir: str
    record_count: int
    decision_count: int
    target_distribution: dict[str, int]
    retention_distribution: dict[str, int]
    manifest_path: str


def build_learning_admission_dry_run(
    source_dir: str | Path,
    *,
    output_dir: str | Path,
    repo_root: str | Path,
) -> AdmissionDryRunResult:
    """Read Phase 73 ledgers and write canonical advisory artifacts only."""
    source = Path(source_dir).resolve()
    output = Path(output_dir).resolve()
    root = Path(repo_root).resolve()
    source_integrity = _verify_source_manifest(source)
    if not source_integrity["ok"]:
        msg = f"Source manifest verification failed: {source_integrity['errors']}"
        raise ValueError(msg)

    actions = _read_jsonl(source / "action_ledger.jsonl")
    outcomes = _read_jsonl(source / "outcome_ledger.jsonl")
    outcomes_by_action = {
        str(item.get("action_id") or ""): item
        for item in outcomes
        if str(item.get("action_id") or "")
    }
    default_domain = _infer_default_domain(actions)
    ingestion_time = datetime.now(UTC)
    records: list[LearningRecord] = []
    evidence_manifests: dict[str, dict[str, Any]] = {}

    for action in actions:
        outcome = outcomes_by_action.get(str(action.get("action_id") or ""))
        if outcome is None:
            continue
        evidence_state = _inspect_record_evidence(action, outcome, repo_root=root)
        records.append(
            learning_record_from_action_outcome(
                action,
                outcome,
                evidence_verified=bool(
                    source_integrity["ok"] and evidence_state["references_exist"],
                ),
                redaction_status=evidence_state["redaction_status"],
                verifier_version="phase73.5-dry-run",
                ingested_at=ingestion_time,
                default_domain=default_domain,
            ),
        )
        evidence_manifests.update(evidence_state["manifests"])

    for manifest_path, manifest_info in sorted(evidence_manifests.items()):
        manifest = manifest_info["payload"]
        ref = manifest.get("evidence_bundle_ref")
        if isinstance(ref, dict):
            records.append(
                learning_record_from_evidence_bundle_ref(
                    ref,
                    source_uri=Path(manifest_path).as_posix(),
                    verified=bool(manifest_info["verified"]),
                    verifier_version="phase73.5-dry-run",
                    ingested_at=ingestion_time,
                ),
            )

    normalized_records = aggregate_learning_records(records)
    classified_records: list[LearningRecord] = []
    decisions: list[LearningAdmissionDecision] = []
    for record in normalized_records:
        retention = classify_retention(record)
        classified = apply_retention_classification(record, retention)
        score = score_learning_value(classified)
        decision = decide_learning_admission(classified, score, retention)
        classified_records.append(classified)
        decisions.append(decision)

    output.mkdir(parents=True, exist_ok=True)
    records_path = output / "learning_records.jsonl"
    decisions_path = output / "admission_decisions.jsonl"
    summary_path = output / "summary.json"
    manifest_path = output / "manifest.json"
    _write_jsonl(records_path, [item.model_dump(mode="json") for item in classified_records])
    _write_jsonl(decisions_path, [item.model_dump(mode="json") for item in decisions])

    target_distribution = dict(sorted(Counter(item.target.value for item in decisions).items()))
    retention_distribution = dict(
        sorted(Counter(item.retention_class.value for item in decisions).items()),
    )
    evidence_verified_count = sum(
        1 for item in evidence_manifests.values() if bool(item.get("verified"))
    )
    summary = {
        "schema_version": DRY_RUN_SCHEMA_VERSION,
        "generated_at": ingestion_time.isoformat(),
        "source_dir": _relative_or_absolute(source, root),
        "output_dir": _relative_or_absolute(output, root),
        "source_manifest_verified": source_integrity["ok"],
        "record_count": len(classified_records),
        "decision_count": len(decisions),
        "evidence_manifest_count": len(evidence_manifests),
        "evidence_manifests_verified": evidence_verified_count,
        "evidence_manifests_failed": len(evidence_manifests) - evidence_verified_count,
        "target_distribution": target_distribution,
        "retention_class_distribution": retention_distribution,
        "quarantined_count": target_distribution.get("quarantine", 0),
        "rejected_count": target_distribution.get("reject", 0),
        "advisory_only": True,
        "memory_writes": 0,
        "qlora_dataset_writes": 0,
        "runtime_policy_mutations": 0,
        "planner_behavior_changes": 0,
        "replay_status": "scaffold_unverified",
    }
    _write_json(summary_path, summary)
    manifest = {
        "schema_version": DRY_RUN_MANIFEST_SCHEMA_VERSION,
        "files": {
            records_path.name: _sha256_file(records_path),
            decisions_path.name: _sha256_file(decisions_path),
            summary_path.name: _sha256_file(summary_path),
        },
    }
    _write_json(manifest_path, manifest)
    return AdmissionDryRunResult(
        output_dir=str(output),
        record_count=len(classified_records),
        decision_count=len(decisions),
        target_distribution=target_distribution,
        retention_distribution=retention_distribution,
        manifest_path=str(manifest_path),
    )


def _inspect_record_evidence(
    action: dict[str, Any],
    outcome: dict[str, Any],
    *,
    repo_root: Path,
) -> dict[str, Any]:
    refs: list[str] = []
    for payload in (
        action.get("evidence_refs"),
        outcome.get("evidence_refs"),
        outcome.get("verifier_refs"),
    ):
        refs.extend(
            str(item["path"])
            for item in (payload if isinstance(payload, list) else [])
            if isinstance(item, dict) and item.get("path")
        )
    references_exist = bool(refs)
    manifests: dict[str, dict[str, Any]] = {}
    statuses: list[RedactionStatus] = []
    for ref in refs:
        path = Path(ref)
        resolved = path if path.is_absolute() else repo_root / path
        if not resolved.exists():
            references_exist = False
            continue
        if resolved.name != "manifest.json":
            continue
        try:
            payload = json.loads(resolved.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            references_exist = False
            continue
        evidence_ref = payload.get("evidence_bundle_ref")
        if not isinstance(evidence_ref, dict):
            continue
        verification = verify_evidence_bundle(resolved)
        verified = bool(verification.get("ok"))
        if not verified:
            references_exist = False
        manifests[str(resolved)] = {
            "payload": payload,
            "verified": verified,
            "verification": verification,
        }
        statuses.append(_normalize_redaction(evidence_ref.get("redaction_status")))
    return {
        "references_exist": references_exist,
        "redaction_status": _strictest_redaction(statuses),
        "manifests": manifests,
    }


def _infer_default_domain(actions: list[dict[str, Any]]) -> str | None:
    for action in actions:
        parameters = action.get("normalized_parameters")
        if not isinstance(parameters, dict):
            continue
        domain = str(parameters.get("domain") or "").strip()
        if domain:
            return domain
    return None


def _verify_source_manifest(source_dir: Path) -> dict[str, Any]:
    manifest_path = source_dir / "manifest.json"
    if not manifest_path.exists():
        return {"ok": False, "errors": ["missing_manifest"]}
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"ok": False, "errors": ["malformed_manifest"]}
    files = manifest.get("files")
    if not isinstance(files, dict):
        return {"ok": False, "errors": ["manifest_files_missing"]}
    errors: list[str] = []
    for name, expected in files.items():
        path = source_dir / str(name)
        if not path.exists():
            errors.append(f"missing:{name}")
        elif _sha256_file(path) != str(expected):
            errors.append(f"hash_mismatch:{name}")
    return {"ok": not errors, "errors": errors}


def _normalize_redaction(value: Any) -> RedactionStatus:  # noqa: ANN401
    normalized = str(value or "").strip().lower()
    if normalized in {"redacted", "applied"}:
        return RedactionStatus.APPLIED
    if normalized == "not_required":
        return RedactionStatus.NOT_REQUIRED
    if normalized == "failed":
        return RedactionStatus.FAILED
    if normalized == "not_applied":
        return RedactionStatus.NOT_APPLIED
    return RedactionStatus.UNKNOWN


def _strictest_redaction(statuses: list[RedactionStatus]) -> RedactionStatus:
    if not statuses:
        return RedactionStatus.UNKNOWN
    precedence = [
        RedactionStatus.FAILED,
        RedactionStatus.NOT_APPLIED,
        RedactionStatus.UNKNOWN,
        RedactionStatus.APPLIED,
        RedactionStatus.NOT_REQUIRED,
    ]
    return next(item for item in precedence if item in statuses)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        payload = json.loads(line)
        if isinstance(payload, dict):
            rows.append(payload)
    return rows


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(
                json.dumps(row, ensure_ascii=True, sort_keys=True, separators=(",", ":")),
            )
            handle.write("\n")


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
    """Run the learning-admission dry-run builder."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("--repo-root", type=Path, default=Path())
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    result = build_learning_admission_dry_run(
        args.source_dir,
        output_dir=args.output_dir,
        repo_root=args.repo_root,
    )
    print(
        json.dumps(
            {
                "ok": True,
                "output_dir": result.output_dir,
                "record_count": result.record_count,
                "decision_count": result.decision_count,
                "target_distribution": result.target_distribution,
                "retention_distribution": result.retention_distribution,
                "manifest_path": result.manifest_path,
            },
            indent=2,
            sort_keys=True,
        ),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
