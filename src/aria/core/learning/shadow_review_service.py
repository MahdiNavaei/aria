"""Review-only service for Phase 73 shadow memory admission candidates.

This service wraps the isolated shadow admission store. It supports inspection,
filtering, review-state transitions, and audit summary export only. It has no
path to operational memory, planner retrieval, QLoRA datasets, or policy writes.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from aria.core.learning.shadow_admission_store import (
    ALLOWED_SHADOW_TRANSITIONS,
    SHADOW_ADMISSION_DB_NAME,
    ShadowAdmissionState,
    ShadowAdmissionStore,
)

DEFAULT_SHADOW_ADMISSION_STORE_DIR = Path("output/phase73/shadow_memory_admission_73_7")
REVIEW_SUMMARY_SCHEMA_VERSION = "phase73.shadow_memory_admission.review_summary.v1"
REVIEW_MANIFEST_SCHEMA_VERSION = "phase73.shadow_memory_admission.manifest.v1"
FORBIDDEN_REVIEW_TARGETS = {
    "active",
    "operational_memory",
    "planner_visible",
    "qlora_dataset",
    "policy_patch",
}


class ShadowReviewError(ValueError):
    """Base exception for invalid shadow review operations."""


class ShadowCandidateNotFoundError(KeyError):
    """Raised when a requested shadow candidate is missing."""


class ShadowCandidateFilter(BaseModel):
    """Allowed filters for listing shadow admission candidates."""

    model_config = ConfigDict(extra="forbid")

    state: str | None = None
    admission_target: str | None = None
    pii_class: str | None = None
    redaction_status: str | None = None
    source_kind: str | None = None
    task_id: str | None = None
    domain: str | None = None
    min_score: float | None = Field(default=None, ge=0.0, le=1.0)
    requires_human_review: bool | None = None


@dataclass(frozen=True)
class ShadowReviewService:
    """Review-only facade over the Phase 73 shadow admission store."""

    store_dir: Path

    @classmethod
    def from_default(cls) -> ShadowReviewService:
        """Create a service from the default or environment-provided store path."""
        raw = os.getenv("ARIA_SHADOW_ADMISSION_STORE_DIR")
        store_dir = Path(raw) if raw else DEFAULT_SHADOW_ADMISSION_STORE_DIR
        return cls(store_dir=store_dir)

    @property
    def store_path(self) -> Path:
        """Return the SQLite store path."""
        return self.store_dir / SHADOW_ADMISSION_DB_NAME

    def list_candidates(self, filters: ShadowCandidateFilter | None = None) -> list[dict[str, Any]]:
        """List candidates after applying safe in-memory filters."""
        active_filters = filters or ShadowCandidateFilter()
        with ShadowAdmissionStore(self.store_path) as store:
            rows = [_candidate_row_to_dict(row) for row in store.list_candidates()]
        return [row for row in rows if _matches_filters(row, active_filters)]

    def get_candidate(self, candidate_id: str) -> dict[str, Any]:
        """Return a candidate detail payload."""
        with ShadowAdmissionStore(self.store_path) as store:
            row = store.get_candidate(candidate_id)
            if row is None:
                raise ShadowCandidateNotFoundError(candidate_id)
            transitions = [
                _transition_row_to_dict(item)
                for item in store.list_transitions()
                if str(item["candidate_id"]) == candidate_id
            ]
        payload = _candidate_row_to_dict(row)
        payload["transitions"] = transitions
        state = ShadowAdmissionState(payload["state"])
        payload["allowed_next_states"] = sorted(
            item.value for item in ALLOWED_SHADOW_TRANSITIONS[state]
        )
        return payload

    def review_candidate(
        self,
        candidate_id: str,
        *,
        to_state: str,
        reviewer: str,
        reason: str,
        transition_id: str,
    ) -> dict[str, Any]:
        """Apply one allowed review transition and refresh audit artifacts."""
        target = _parse_review_state(to_state)
        with ShadowAdmissionStore(self.store_path) as store:
            if store.get_candidate(candidate_id) is None:
                raise ShadowCandidateNotFoundError(candidate_id)
            store.transition_candidate(
                candidate_id,
                to_state=target,
                transition_id=transition_id,
                reviewer=reviewer,
                reason=reason,
                transitioned_at=datetime.now(UTC),
            )
        self.write_review_artifacts()
        return self.get_candidate(candidate_id)

    def export_review_summary(self) -> dict[str, Any]:
        """Return an audit summary without changing review state."""
        with ShadowAdmissionStore(self.store_path) as store:
            candidates = [_candidate_row_to_dict(row) for row in store.list_candidates()]
            transitions = [_transition_row_to_dict(row) for row in store.list_transitions()]
            store_summary = store.summary()
        return _build_review_summary(
            store_dir=self.store_dir,
            candidates=candidates,
            transitions=transitions,
            store_summary=store_summary,
        )

    def write_review_artifacts(self) -> dict[str, Any]:
        """Write review summary and refresh the local hash manifest."""
        self.store_dir.mkdir(parents=True, exist_ok=True)
        summary = self.export_review_summary()
        summary_path = self.store_dir / "review_summary.json"
        _write_json(summary_path, summary)
        _write_manifest(self.store_dir)
        return summary


def _parse_review_state(value: str) -> ShadowAdmissionState:
    normalized = str(value or "").strip().lower()
    if normalized in FORBIDDEN_REVIEW_TARGETS:
        msg = f"forbidden review target: {normalized}"
        raise ShadowReviewError(msg)
    try:
        return ShadowAdmissionState(normalized)
    except ValueError as exc:
        msg = f"unsupported shadow review state: {normalized}"
        raise ShadowReviewError(msg) from exc


def _candidate_row_to_dict(row: Any) -> dict[str, Any]:  # noqa: ANN401
    scope = _json_payload(row["scope_json"], fallback={})
    signal_summary = _json_payload(row["signal_summary_json"], fallback={})
    return {
        "candidate_id": str(row["candidate_id"]),
        "record_id": str(row["record_id"]),
        "idempotency_key": str(row["idempotency_key"]),
        "source_kind": str(row["source_kind"]),
        "scope": scope,
        "task_id": _optional_scope_text(scope, "task_id"),
        "domain": _optional_scope_text(scope, "domain"),
        "signal_summary": signal_summary,
        "evidence_refs": _json_payload(row["evidence_refs_json"], fallback=[]),
        "evidence_bundle_ids": _json_payload(row["evidence_bundle_ids_json"], fallback=[]),
        "evidence_hashes": _json_payload(row["evidence_hashes_json"], fallback=[]),
        "retention_class": str(row["retention_class"]),
        "admission_target": str(row["admission_target"]),
        "allowed_use": str(row["allowed_use"]),
        "human_review_required": bool(int(row["human_review_required"])),
        "pii_class": str(row["pii_class"]),
        "redaction_status": str(row["redaction_status"]),
        "score": float(row["score"]),
        "reason_codes": _json_payload(row["reason_codes_json"], fallback=[]),
        "evidence_requirements": _json_payload(row["evidence_requirements_json"], fallback=[]),
        "state": str(row["state"]),
        "planner_visible": bool(int(row["planner_visible"])),
        "operational_memory_written": bool(int(row["operational_memory_written"])),
        "qlora_dataset_written": bool(int(row["qlora_dataset_written"])),
        "created_at": str(row["created_at"]),
        "updated_at": str(row["updated_at"]),
        "last_seen_at": str(row["last_seen_at"]),
        "seen_count": int(row["seen_count"]),
        "reviewer": row["reviewer"],
        "disposition": row["disposition"],
        "disposition_reason": row["disposition_reason"],
        "disposed_at": row["disposed_at"],
    }


def _transition_row_to_dict(row: Any) -> dict[str, Any]:  # noqa: ANN401
    return {
        "transition_id": str(row["transition_id"]),
        "candidate_id": str(row["candidate_id"]),
        "from_state": str(row["from_state"]),
        "to_state": str(row["to_state"]),
        "reviewer": str(row["reviewer"]),
        "reason": str(row["reason"]),
        "transitioned_at": str(row["transitioned_at"]),
    }


def _matches_filters(row: dict[str, Any], filters: ShadowCandidateFilter) -> bool:
    exact_fields = (
        "state",
        "admission_target",
        "pii_class",
        "redaction_status",
        "source_kind",
        "task_id",
        "domain",
    )
    for field_name in exact_fields:
        expected = getattr(filters, field_name)
        if expected is not None and str(row.get(field_name) or "") != str(expected):
            return False
    if filters.min_score is not None and float(row["score"]) < filters.min_score:
        return False
    return not (
        filters.requires_human_review is not None
        and bool(row["human_review_required"]) is not filters.requires_human_review
    )


def _build_review_summary(
    *,
    store_dir: Path,
    candidates: list[dict[str, Any]],
    transitions: list[dict[str, Any]],
    store_summary: dict[str, Any],
) -> dict[str, Any]:
    contamination = {
        "active_candidates": sum(1 for row in candidates if row["state"] == "active"),
        "planner_visible": sum(1 for row in candidates if row["planner_visible"]),
        "operational_memory_written": sum(
            1 for row in candidates if row["operational_memory_written"]
        ),
        "qlora_dataset_written": sum(1 for row in candidates if row["qlora_dataset_written"]),
    }
    return {
        "schema_version": REVIEW_SUMMARY_SCHEMA_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "store_dir": store_dir.as_posix(),
        "candidate_count": len(candidates),
        "transition_count": len(transitions),
        "state_counts": _counts(candidates, "state"),
        "target_counts": _counts(candidates, "admission_target"),
        "pii_class_counts": _counts(candidates, "pii_class"),
        "redaction_status_counts": _counts(candidates, "redaction_status"),
        "human_review_required_count": sum(1 for row in candidates if row["human_review_required"]),
        "contamination": contamination,
        "store_summary": store_summary,
        "transitions": transitions,
        "advisory_only": True,
        "memory_writes": 0,
        "qlora_dataset_writes": 0,
        "planner_behavior_changes": 0,
        "runtime_policy_mutations": 0,
    }


def _counts(rows: list[dict[str, Any]], key: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        value = str(row.get(key) or "")
        counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))


def _json_payload(raw: Any, *, fallback: Any) -> Any:  # noqa: ANN401
    try:
        return json.loads(str(raw or ""))
    except json.JSONDecodeError:
        return fallback


def _optional_scope_text(scope: Any, key: str) -> str | None:  # noqa: ANN401
    if not isinstance(scope, dict):
        return None
    value = scope.get(key)
    text = str(value or "").strip()
    return text or None


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def _write_manifest(store_dir: Path) -> None:
    files: dict[str, str] = {}
    for name in (
        SHADOW_ADMISSION_DB_NAME,
        "import_summary.json",
        "review_summary.json",
    ):
        path = store_dir / name
        if path.exists():
            files[name] = _sha256_file(path)
    _write_json(
        store_dir / "manifest.json",
        {
            "schema_version": REVIEW_MANIFEST_SCHEMA_VERSION,
            "files": files,
        },
    )


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


__all__ = [
    "DEFAULT_SHADOW_ADMISSION_STORE_DIR",
    "FORBIDDEN_REVIEW_TARGETS",
    "REVIEW_MANIFEST_SCHEMA_VERSION",
    "REVIEW_SUMMARY_SCHEMA_VERSION",
    "ShadowCandidateFilter",
    "ShadowCandidateNotFoundError",
    "ShadowReviewError",
    "ShadowReviewService",
]
