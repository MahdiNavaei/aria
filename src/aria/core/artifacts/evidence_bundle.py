"""Evidence bundle manifest helpers (additive, artifact-store first)."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from aria.core.schemas.execution import EvidenceBundleRef


def _canonical_json_bytes(payload: Any) -> bytes:  # noqa: ANN401
    return json.dumps(
        payload,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        default=str,
    ).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    """Return deterministic SHA256 digest for bytes."""
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    """Return SHA256 digest of a file."""
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_payload_file(path: Path, payload: Any) -> str:  # noqa: ANN401
    if isinstance(payload, bytes):
        path.write_bytes(payload)
        return "bin"
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
        return "txt"
    path.write_bytes(_canonical_json_bytes(payload))
    return "json"


def write_evidence_bundle(
    *,
    base_dir: str | Path,
    execution_id: str | None = None,
    step_id: str | None = None,
    trace_id: str | None = None,
    run_id: str | None = None,
    domain: str = "unknown",
    capability: str = "unknown",
    capture_stage: str = "unknown",
    producer: str = "unknown",
    redaction_status: str = "unknown",
    evidence_quality_score: float = 0.0,
    summary: dict[str, Any] | None = None,
    redaction_report: dict[str, Any] | None = None,
    artifacts: dict[str, Any] | None = None,  # noqa: ANN401
    evidence_bundle_id: str | None = None,
) -> EvidenceBundleRef:
    """Persist a structured evidence bundle and return a reference object.

    The bundle writes `manifest.json`, `summary.json`, `hashes.json`, `redaction_report.json`
    and any supplied artifact payloads. Artifact payloads are addressed by relative file names.
    """

    bundle_id = evidence_bundle_id or f"evb_{uuid4().hex[:16]}"
    root = Path(base_dir) / bundle_id
    root.mkdir(parents=True, exist_ok=True)

    artifact_paths: list[str] = []
    artifact_hashes: dict[str, str] = {}
    artifact_types: dict[str, str] = {}

    for name, payload in sorted((artifacts or {}).items(), key=lambda kv: kv[0]):
        safe_name = Path(str(name)).name
        target = root / safe_name
        kind = _write_payload_file(target, payload)
        artifact_paths.append(safe_name)
        artifact_hashes[safe_name] = sha256_file(target)
        artifact_types[safe_name] = kind

    summary_payload = dict(summary or {})
    redaction_payload = dict(redaction_report or {})
    hashes_payload = {
        "bundle_id": bundle_id,
        "artifact_hashes": artifact_hashes,
        "artifact_types": artifact_types,
    }

    (root / "summary.json").write_bytes(_canonical_json_bytes(summary_payload))
    (root / "redaction_report.json").write_bytes(_canonical_json_bytes(redaction_payload))
    (root / "hashes.json").write_bytes(_canonical_json_bytes(hashes_payload))

    ref = EvidenceBundleRef(
        evidence_bundle_id=bundle_id,
        execution_id=execution_id,
        step_id=step_id,
        trace_id=trace_id,
        run_id=run_id,
        domain=domain,
        capability=capability,
        capture_stage=capture_stage,
        producer=producer,
        artifact_paths=artifact_paths,
        artifact_hashes=artifact_hashes,
        artifact_types=artifact_types,
        created_at=datetime.now(UTC),
        redaction_status=redaction_status,
        evidence_quality_score=float(max(0.0, min(1.0, evidence_quality_score))),
    )

    manifest_payload = {
        "manifest_schema_version": "learning_plane.evidence_bundle.manifest.v1",
        "evidence_bundle_ref": ref.model_dump(mode="json"),
        "summary_file": "summary.json",
        "hashes_file": "hashes.json",
        "redaction_report_file": "redaction_report.json",
        "bundle_created_at": datetime.now(UTC).isoformat(),
    }
    (root / "manifest.json").write_bytes(_canonical_json_bytes(manifest_payload))
    return ref


def load_evidence_bundle_ref(manifest_path: str | Path) -> EvidenceBundleRef:
    """Load `EvidenceBundleRef` from an evidence bundle manifest."""
    payload = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    ref_payload = payload.get("evidence_bundle_ref") or {}
    if not isinstance(ref_payload, dict):
        raise ValueError("Invalid evidence bundle manifest: missing `evidence_bundle_ref` object")
    return EvidenceBundleRef.model_validate(ref_payload)


def verify_evidence_bundle(manifest_path: str | Path) -> dict[str, Any]:
    """Verify hashes for files listed in an evidence bundle manifest."""
    manifest_file = Path(manifest_path)
    bundle_dir = manifest_file.parent
    payload = json.loads(manifest_file.read_text(encoding="utf-8"))
    ref = load_evidence_bundle_ref(manifest_file)

    missing: list[str] = []
    hash_mismatches: list[str] = []
    checked: list[str] = []

    # Verify core files if declared in manifest.
    for core_name in (
        str(payload.get("summary_file") or "summary.json"),
        str(payload.get("hashes_file") or "hashes.json"),
        str(payload.get("redaction_report_file") or "redaction_report.json"),
    ):
        if not (bundle_dir / core_name).exists():
            missing.append(core_name)

    for rel in ref.artifact_paths:
        checked.append(rel)
        fpath = bundle_dir / rel
        if not fpath.exists():
            missing.append(rel)
            continue
        expected = str(ref.artifact_hashes.get(rel) or "")
        actual = sha256_file(fpath)
        if expected and actual != expected:
            hash_mismatches.append(rel)

    return {
        "ok": not missing and not hash_mismatches,
        "bundle_id": ref.evidence_bundle_id,
        "checked_count": len(checked),
        "missing": missing,
        "hash_mismatches": hash_mismatches,
    }

