"""Verify Phase 73.7 shadow memory admission artifacts."""

# ruff: noqa: T201

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any

from aria.core.learning.shadow_admission_store import (
    ALLOWED_SHADOW_TRANSITIONS,
    SHADOW_ADMISSION_DB_NAME,
    ShadowAdmissionState,
)

VERIFICATION_SCHEMA_VERSION = "phase73.shadow_memory_admission.verification.v1"
_PRIVACY_REASON_MARKERS = ("pii", "privacy", "redaction", "provenance")


def verify_shadow_memory_admission(  # noqa: C901, PLR0912, PLR0915
    store_dir: str | Path,
    *,
    repo_root: str | Path,
) -> dict[str, Any]:
    """Verify a shadow memory admission output directory."""
    root = Path(repo_root).resolve()
    output = Path(store_dir).resolve()
    errors: list[str] = []
    warnings: list[str] = []
    manifest_result = _verify_manifest(output)
    errors.extend(manifest_result["errors"])

    store_path = output / SHADOW_ADMISSION_DB_NAME
    summary_path = output / "import_summary.json"
    review_summary_path = output / "review_summary.json"
    if not store_path.exists():
        errors.append("missing_store")
    if not summary_path.exists():
        errors.append("missing_import_summary")

    summary: dict[str, Any] = {}
    if summary_path.exists():
        try:
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            errors.append("malformed_import_summary")

    review_summary: dict[str, Any] = {}
    if review_summary_path.exists():
        try:
            review_summary = json.loads(review_summary_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            errors.append("malformed_review_summary")

    candidates: list[sqlite3.Row] = []
    transitions: list[sqlite3.Row] = []
    if store_path.exists():
        try:
            conn = sqlite3.connect(store_path)
            conn.row_factory = sqlite3.Row
            candidates = list(conn.execute("SELECT * FROM candidates ORDER BY candidate_id"))
            transitions = list(
                conn.execute("SELECT * FROM transition_audit ORDER BY transition_id"),
            )
            conn.close()
        except sqlite3.Error as exc:
            errors.append(f"sqlite_error:{exc}")

    valid_states = {state.value for state in ShadowAdmissionState}
    idempotency_keys = set()
    candidate_ids = set()
    for row in candidates:
        candidate_id = str(row["candidate_id"])
        state = str(row["state"])
        candidate_ids.add(candidate_id)
        key = str(row["idempotency_key"])
        if key in idempotency_keys:
            errors.append(f"duplicate_idempotency_key:{key}")
        idempotency_keys.add(key)
        if state not in valid_states:
            errors.append(f"invalid_state:{candidate_id}:{state}")
        if state == "active":
            errors.append(f"active_candidate_contamination:{candidate_id}")
        if int(row["planner_visible"]):
            errors.append(f"planner_visible_candidate:{candidate_id}")
        if int(row["operational_memory_written"]):
            errors.append(f"operational_memory_write:{candidate_id}")
        if int(row["qlora_dataset_written"]):
            errors.append(f"qlora_dataset_write:{candidate_id}")
        if str(row["admission_target"]) == "quarantine":
            reasons = _json_list(row["reason_codes_json"])
            if not any(marker in " ".join(reasons).lower() for marker in _PRIVACY_REASON_MARKERS):
                errors.append(f"quarantine_missing_privacy_reason:{candidate_id}")
        refs = _json_list(row["evidence_refs_json"])
        hashes = _json_list(row["evidence_hashes_json"])
        bundles = _json_list(row["evidence_bundle_ids_json"])
        if not refs and not hashes and not bundles:
            errors.append(f"missing_evidence_refs:{candidate_id}")

    for row in transitions:
        candidate_id = str(row["candidate_id"])
        from_state = str(row["from_state"])
        to_state = str(row["to_state"])
        if candidate_id not in candidate_ids:
            errors.append(f"audit_references_missing_candidate:{candidate_id}")
            continue
        if from_state not in valid_states or to_state not in valid_states:
            errors.append(f"audit_invalid_state:{candidate_id}:{from_state}->{to_state}")
            continue
        if ShadowAdmissionState(to_state) not in ALLOWED_SHADOW_TRANSITIONS[
            ShadowAdmissionState(from_state)
        ]:
            errors.append(f"audit_invalid_transition:{candidate_id}:{from_state}->{to_state}")
        if not str(row["reviewer"]).strip() or not str(row["reason"]).strip():
            errors.append(f"audit_missing_reviewer_or_reason:{candidate_id}")

    if summary:
        forbidden_summary_keys = (
            "memory_writes",
            "qlora_dataset_writes",
            "planner_behavior_changes",
        )
        errors.extend(
            f"summary_forbidden_nonzero:{key}"
            for key in forbidden_summary_keys
            if int(summary.get(key) or 0) != 0
        )
        store_summary = summary.get("store_summary")
        if isinstance(store_summary, dict):
            forbidden_store_keys = (
                "planner_visible_count",
                "operational_memory_writes",
                "qlora_dataset_writes",
            )
            errors.extend(
                f"store_summary_forbidden_nonzero:{key}"
                for key in forbidden_store_keys
                if int(store_summary.get(key) or 0) != 0
            )
        else:
            warnings.append("missing_store_summary")

    if review_summary:
        actual_state_counts = _row_counts(candidates, "state")
        actual_target_counts = _row_counts(candidates, "admission_target")
        if _optional_int(review_summary.get("candidate_count"), default=-1) != len(candidates):
            errors.append("review_summary_candidate_count_mismatch")
        if _optional_int(review_summary.get("transition_count"), default=-1) != len(transitions):
            errors.append("review_summary_transition_count_mismatch")
        if review_summary.get("state_counts") != actual_state_counts:
            errors.append("review_summary_state_counts_mismatch")
        if review_summary.get("target_counts") != actual_target_counts:
            errors.append("review_summary_target_counts_mismatch")
        contamination = review_summary.get("contamination")
        if isinstance(contamination, dict):
            contamination_keys = (
                "active_candidates",
                "planner_visible",
                "operational_memory_written",
                "qlora_dataset_written",
            )
            errors.extend(
                f"review_summary_contamination:{key}"
                for key in contamination_keys
                if _optional_int(contamination.get(key), default=0) != 0
            )
        else:
            errors.append("review_summary_missing_contamination")

    return {
        "schema_version": VERIFICATION_SCHEMA_VERSION,
        "ok": not errors,
        "store_dir": _relative_or_absolute(output, root),
        "manifest_verified": manifest_result["ok"],
        "manifest_files_checked": manifest_result["files_checked"],
        "candidate_count": len(candidates),
        "transition_count": len(transitions),
        "errors": errors,
        "warnings": warnings,
    }


def _verify_manifest(output: Path) -> dict[str, Any]:
    manifest_path = output / "manifest.json"
    if not manifest_path.exists():
        return {"ok": False, "errors": ["missing_manifest"], "files_checked": 0}
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"ok": False, "errors": ["malformed_manifest"], "files_checked": 0}
    files = manifest.get("files")
    if not isinstance(files, dict):
        return {"ok": False, "errors": ["manifest_files_missing"], "files_checked": 0}
    errors: list[str] = []
    for name, expected in files.items():
        path = output / str(name)
        if not path.exists():
            errors.append(f"missing:{name}")
        elif _sha256_file(path) != str(expected):
            errors.append(f"hash_mismatch:{name}")
    return {"ok": not errors, "errors": errors, "files_checked": len(files)}


def _json_list(value: Any) -> list[str]:  # noqa: ANN401
    try:
        payload = json.loads(str(value or "[]"))
    except json.JSONDecodeError:
        return []
    if not isinstance(payload, list):
        return []
    return [str(item) for item in payload if item is not None]


def _row_counts(rows: list[sqlite3.Row], key: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        value = str(row[key])
        counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))


def _optional_int(value: Any, *, default: int) -> int:  # noqa: ANN401
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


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
    """Run the Phase 73.7 shadow admission verifier."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("store_dir", type=Path)
    parser.add_argument("--repo-root", type=Path, default=Path())
    args = parser.parse_args()
    result = verify_shadow_memory_admission(args.store_dir, repo_root=args.repo_root)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
