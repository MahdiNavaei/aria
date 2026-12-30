"""Isolated shadow memory admission store for reviewed learning candidates.

The store persists advisory admission candidates for audit and human review only.
It deliberately has no operational memory, planner retrieval, policy mutation, or
QLoRA dataset integration paths.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, Self

from aria.core.learning.records import (
    AdmissionTarget,
    LearningAdmissionDecision,
    LearningRecord,
    canonical_hash,
)

SHADOW_ADMISSION_SCHEMA_VERSION = "phase73.shadow_memory_admission.v1"
SHADOW_ADMISSION_DB_NAME = "shadow_memory_admission.sqlite"
SHADOW_PENDING_TARGETS = {
    AdmissionTarget.MEMORY_CANDIDATE,
    AdmissionTarget.QUARANTINE,
    AdmissionTarget.REJECT,
}


class ShadowAdmissionState(StrEnum):
    """Phase 73.7 shadow admission states.

    No active/planner-visible/operational state is represented here.
    """

    SHADOW_PENDING = "shadow_pending"
    SHADOW_REVIEW_REQUIRED = "shadow_review_required"
    SHADOW_QUARANTINED = "shadow_quarantined"
    SHADOW_REJECTED = "shadow_rejected"
    SHADOW_RETIRED = "shadow_retired"


ALLOWED_SHADOW_TRANSITIONS: dict[ShadowAdmissionState, set[ShadowAdmissionState]] = {
    ShadowAdmissionState.SHADOW_PENDING: {
        ShadowAdmissionState.SHADOW_REVIEW_REQUIRED,
        ShadowAdmissionState.SHADOW_QUARANTINED,
        ShadowAdmissionState.SHADOW_REJECTED,
    },
    ShadowAdmissionState.SHADOW_REVIEW_REQUIRED: {
        ShadowAdmissionState.SHADOW_QUARANTINED,
        ShadowAdmissionState.SHADOW_REJECTED,
    },
    ShadowAdmissionState.SHADOW_QUARANTINED: {
        ShadowAdmissionState.SHADOW_RETIRED,
    },
    ShadowAdmissionState.SHADOW_REJECTED: {
        ShadowAdmissionState.SHADOW_RETIRED,
    },
    ShadowAdmissionState.SHADOW_RETIRED: set(),
}


@dataclass(frozen=True)
class ShadowImportResult:
    """Result of importing one canonical record into the shadow store."""

    candidate_id: str
    state: ShadowAdmissionState
    inserted: bool
    seen_count: int


class ShadowAdmissionStore:
    """SQLite-backed store for Phase 73.7 shadow memory admission candidates."""

    def __init__(self, db_path: str | Path) -> None:
        """Open or create the shadow admission SQLite database."""
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path)
        self._conn.row_factory = sqlite3.Row
        self._initialize()

    def close(self) -> None:
        """Close the SQLite connection."""
        self._conn.close()

    def __enter__(self) -> Self:
        """Return this store as a context manager."""
        return self

    def __exit__(self, *_exc: object) -> None:
        """Close the store when leaving a context manager."""
        self.close()

    def import_candidate(
        self,
        record: LearningRecord,
        decision: LearningAdmissionDecision,
        *,
        imported_at: datetime | None = None,
    ) -> ShadowImportResult:
        """Insert or idempotently update one shadow candidate."""
        if decision.target not in SHADOW_PENDING_TARGETS:
            msg = f"unsupported shadow admission target: {decision.target.value}"
            raise ValueError(msg)
        if decision.record_id != record.record_id:
            msg = "decision.record_id does not match record.record_id"
            raise ValueError(msg)

        now = _utc_iso(imported_at)
        candidate_id = candidate_id_for(record)
        incoming_state = shadow_state_for_decision(decision)
        payload = _candidate_payload(record, decision, candidate_id, incoming_state, now)
        existing = self.get_candidate(candidate_id)
        if existing is None:
            self._insert_candidate(payload)
            return ShadowImportResult(
                candidate_id=candidate_id,
                state=incoming_state,
                inserted=True,
                seen_count=1,
            )

        preserved_state = _merge_import_state(
            ShadowAdmissionState(str(existing["state"])),
            incoming_state,
        )
        updates = dict(payload)
        updates["state"] = preserved_state.value
        if preserved_state != incoming_state:
            # A later permissive recommendation must not silently overwrite
            # the more restrictive admission decision already in effect.
            for field in (
                "retention_class", "admission_target", "allowed_use",
                "human_review_required", "pii_class", "redaction_status",
                "score", "reason_codes_json", "evidence_requirements_json",
            ):
                updates[field] = existing[field]
        updates["created_at"] = str(existing["created_at"])
        updates["seen_count"] = int(existing["seen_count"]) + 1
        updates["last_seen_at"] = now
        updates["updated_at"] = now
        self._update_candidate(updates)
        return ShadowImportResult(
            candidate_id=candidate_id,
            state=preserved_state,
            inserted=False,
            seen_count=int(updates["seen_count"]),
        )

    def transition_candidate(  # noqa: PLR0913
        self,
        candidate_id: str,
        *,
        to_state: ShadowAdmissionState,
        transition_id: str,
        reviewer: str,
        reason: str,
        transitioned_at: datetime | None = None,
    ) -> None:
        """Apply one idempotent reviewed state transition and append audit."""
        if to_state not in set(ShadowAdmissionState):
            msg = f"invalid shadow state: {to_state}"
            raise ValueError(msg)
        if not transition_id.strip():
            msg = "transition_id is required"
            raise ValueError(msg)
        if not reviewer.strip():
            msg = "reviewer is required"
            raise ValueError(msg)
        if not reason.strip():
            msg = "reason is required"
            raise ValueError(msg)

        candidate = self.get_candidate(candidate_id)
        if candidate is None:
            raise KeyError(candidate_id)

        from_state = ShadowAdmissionState(str(candidate["state"]))
        existing = self._conn.execute(
            "SELECT * FROM transition_audit WHERE transition_id = ?",
            (transition_id,),
        ).fetchone()
        if existing is not None:
            if (
                str(existing["candidate_id"]) == candidate_id
                and str(existing["to_state"]) == to_state.value
                and str(existing["reviewer"]) == reviewer
                and str(existing["reason"]) == reason
            ):
                return
            msg = "transition_id already used for a different transition"
            raise ValueError(msg)

        allowed = ALLOWED_SHADOW_TRANSITIONS[from_state]
        if to_state not in allowed:
            msg = f"invalid transition: {from_state.value} -> {to_state.value}"
            raise ValueError(msg)

        at = _utc_iso(transitioned_at)
        with self._conn:
            self._conn.execute(
                """
                INSERT INTO transition_audit (
                    transition_id,
                    candidate_id,
                    from_state,
                    to_state,
                    reviewer,
                    reason,
                    transitioned_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    transition_id,
                    candidate_id,
                    from_state.value,
                    to_state.value,
                    reviewer,
                    reason,
                    at,
                ),
            )
            self._conn.execute(
                """
                UPDATE candidates
                SET state = ?,
                    reviewer = ?,
                    disposition = ?,
                    disposition_reason = ?,
                    disposed_at = ?,
                    updated_at = ?
                WHERE candidate_id = ?
                """,
                (
                    to_state.value,
                    reviewer,
                    to_state.value,
                    reason,
                    at,
                    at,
                    candidate_id,
                ),
            )

    def get_candidate(self, candidate_id: str) -> sqlite3.Row | None:
        """Return a candidate row by id."""
        return self._conn.execute(
            "SELECT * FROM candidates WHERE candidate_id = ?",
            (candidate_id,),
        ).fetchone()

    def list_candidates(self) -> list[sqlite3.Row]:
        """Return all candidate rows in deterministic order."""
        return list(
            self._conn.execute("SELECT * FROM candidates ORDER BY candidate_id").fetchall(),
        )

    def list_transitions(self) -> list[sqlite3.Row]:
        """Return all transition audit rows in deterministic order."""
        return list(
            self._conn.execute(
                "SELECT * FROM transition_audit ORDER BY transitioned_at, transition_id",
            ).fetchall(),
        )

    def summary(self) -> dict[str, Any]:
        """Return deterministic store counters."""
        state_counts = {
            str(row["state"]): int(row["count"])
            for row in self._conn.execute(
                "SELECT state, COUNT(*) AS count FROM candidates GROUP BY state ORDER BY state",
            )
        }
        target_counts = {
            str(row["admission_target"]): int(row["count"])
            for row in self._conn.execute(
                """
                SELECT admission_target, COUNT(*) AS count
                FROM candidates
                GROUP BY admission_target
                ORDER BY admission_target
                """,
            )
        }
        row = self._conn.execute(
            """
            SELECT
                COUNT(*) AS candidate_count,
                COALESCE(SUM(planner_visible), 0) AS planner_visible_count,
                COALESCE(SUM(operational_memory_written), 0) AS operational_memory_writes,
                COALESCE(SUM(qlora_dataset_written), 0) AS qlora_dataset_writes
            FROM candidates
            """,
        ).fetchone()
        return {
            "schema_version": SHADOW_ADMISSION_SCHEMA_VERSION,
            "candidate_count": int(row["candidate_count"]),
            "state_counts": state_counts,
            "target_counts": target_counts,
            "planner_visible_count": int(row["planner_visible_count"]),
            "operational_memory_writes": int(row["operational_memory_writes"]),
            "qlora_dataset_writes": int(row["qlora_dataset_writes"]),
            "transition_count": len(self.list_transitions()),
        }

    def _initialize(self) -> None:
        with self._conn:
            self._conn.execute("PRAGMA foreign_keys = ON")
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS candidates (
                    candidate_id TEXT PRIMARY KEY,
                    record_id TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    source_kind TEXT NOT NULL,
                    scope_json TEXT NOT NULL,
                    signal_summary_json TEXT NOT NULL,
                    evidence_refs_json TEXT NOT NULL,
                    evidence_bundle_ids_json TEXT NOT NULL,
                    evidence_hashes_json TEXT NOT NULL,
                    retention_class TEXT NOT NULL,
                    admission_target TEXT NOT NULL,
                    allowed_use TEXT NOT NULL,
                    human_review_required INTEGER NOT NULL,
                    pii_class TEXT NOT NULL,
                    redaction_status TEXT NOT NULL,
                    score REAL NOT NULL,
                    reason_codes_json TEXT NOT NULL,
                    evidence_requirements_json TEXT NOT NULL,
                    state TEXT NOT NULL,
                    planner_visible INTEGER NOT NULL DEFAULT 0,
                    operational_memory_written INTEGER NOT NULL DEFAULT 0,
                    qlora_dataset_written INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    last_seen_at TEXT NOT NULL,
                    seen_count INTEGER NOT NULL DEFAULT 1,
                    reviewer TEXT,
                    disposition TEXT,
                    disposition_reason TEXT,
                    disposed_at TEXT
                )
                """,
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS transition_audit (
                    transition_id TEXT PRIMARY KEY,
                    candidate_id TEXT NOT NULL,
                    from_state TEXT NOT NULL,
                    to_state TEXT NOT NULL,
                    reviewer TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    transitioned_at TEXT NOT NULL,
                    FOREIGN KEY(candidate_id) REFERENCES candidates(candidate_id)
                )
                """,
            )

    def _insert_candidate(self, payload: dict[str, Any]) -> None:
        with self._conn:
            self._conn.execute(
                """
                INSERT INTO candidates (
                    candidate_id, record_id, idempotency_key, source_kind, scope_json,
                    signal_summary_json, evidence_refs_json, evidence_bundle_ids_json,
                    evidence_hashes_json, retention_class, admission_target, allowed_use,
                    human_review_required, pii_class, redaction_status, score, reason_codes_json,
                    evidence_requirements_json, state, planner_visible, operational_memory_written,
                    qlora_dataset_written, created_at, updated_at, last_seen_at, seen_count, reviewer,
                    disposition, disposition_reason, disposed_at
                ) VALUES (
                    :candidate_id, :record_id, :idempotency_key, :source_kind, :scope_json,
                    :signal_summary_json, :evidence_refs_json, :evidence_bundle_ids_json,
                    :evidence_hashes_json, :retention_class, :admission_target, :allowed_use,
                    :human_review_required, :pii_class, :redaction_status, :score, :reason_codes_json,
                    :evidence_requirements_json, :state, :planner_visible, :operational_memory_written,
                    :qlora_dataset_written, :created_at, :updated_at, :last_seen_at, :seen_count,
                    :reviewer, :disposition, :disposition_reason, :disposed_at
                )
                """,
                payload,
            )

    def _update_candidate(self, payload: dict[str, Any]) -> None:
        # Re-imports refresh evidence and counts, never erase a human
        # review/disposition or write operational/planner-visible state.
        with self._conn:
            self._conn.execute(
                """
                UPDATE candidates SET
                    source_kind = :source_kind,
                    scope_json = :scope_json,
                    signal_summary_json = :signal_summary_json,
                    evidence_refs_json = :evidence_refs_json,
                    evidence_bundle_ids_json = :evidence_bundle_ids_json,
                    evidence_hashes_json = :evidence_hashes_json,
                    retention_class = :retention_class,
                    admission_target = :admission_target,
                    allowed_use = :allowed_use,
                    human_review_required = :human_review_required,
                    pii_class = :pii_class,
                    redaction_status = :redaction_status,
                    score = :score,
                    reason_codes_json = :reason_codes_json,
                    evidence_requirements_json = :evidence_requirements_json,
                    state = :state,
                    updated_at = :updated_at,
                    last_seen_at = :last_seen_at,
                    seen_count = :seen_count
                WHERE candidate_id = :candidate_id
                """,
                payload,
            )


def candidate_id_for(record: LearningRecord) -> str:
    """Return a deterministic shadow candidate id without timestamps."""
    digest = canonical_hash(
        {
            "schema_version": SHADOW_ADMISSION_SCHEMA_VERSION,
            "record_id": record.record_id,
            "idempotency_key": record.idempotency_key,
        },
    )
    return f"smc_{digest.removeprefix('sha256:')[:24]}"


def shadow_state_for_decision(decision: LearningAdmissionDecision) -> ShadowAdmissionState:
    """Map an advisory admission target to the Phase 73.7 shadow state machine."""
    if decision.target == AdmissionTarget.MEMORY_CANDIDATE:
        return (
            ShadowAdmissionState.SHADOW_REVIEW_REQUIRED
            if decision.human_review_required
            else ShadowAdmissionState.SHADOW_PENDING
        )
    if decision.target == AdmissionTarget.QUARANTINE:
        return ShadowAdmissionState.SHADOW_QUARANTINED
    if decision.target == AdmissionTarget.REJECT:
        return ShadowAdmissionState.SHADOW_REJECTED
    msg = f"target cannot enter shadow admission store: {decision.target.value}"
    raise ValueError(msg)


def _candidate_payload(
    record: LearningRecord,
    decision: LearningAdmissionDecision,
    candidate_id: str,
    state: ShadowAdmissionState,
    now: str,
) -> dict[str, Any]:
    signal_summary = {
        "polarity": record.signal.polarity.value,
        "outcome": record.signal.outcome.value,
        "error_signature": record.signal.error_signature,
        "repeat_count": record.signal.repeat_count,
        "semantic_success": record.signal.semantic_success,
        "observed_effect": record.signal.observed_effect,
    }
    return {
        "candidate_id": candidate_id,
        "record_id": record.record_id,
        "idempotency_key": record.idempotency_key,
        "source_kind": record.source.kind.value,
        "scope_json": _json(record.scope.model_dump(mode="json")),
        "signal_summary_json": _json(signal_summary),
        "evidence_refs_json": _json(record.evidence.reference_uris),
        "evidence_bundle_ids_json": _json(record.evidence.bundle_ids),
        "evidence_hashes_json": _json(record.evidence.content_hashes),
        "retention_class": decision.retention_class.value,
        "admission_target": decision.target.value,
        "allowed_use": decision.allowed_use.value,
        "human_review_required": int(decision.human_review_required),
        "pii_class": record.governance.pii_class.value,
        "redaction_status": record.evidence.redaction_status.value,
        "score": float(decision.score),
        "reason_codes_json": _json(decision.reason_codes),
        "evidence_requirements_json": _json(decision.evidence_requirements),
        "state": state.value,
        "planner_visible": 0,
        "operational_memory_written": 0,
        "qlora_dataset_written": 0,
        "created_at": now,
        "updated_at": now,
        "last_seen_at": now,
        "seen_count": 1,
        "reviewer": None,
        "disposition": None,
        "disposition_reason": None,
        "disposed_at": None,
    }


def _merge_import_state(
    existing: ShadowAdmissionState,
    incoming: ShadowAdmissionState,
) -> ShadowAdmissionState:
    if existing in {
        ShadowAdmissionState.SHADOW_QUARANTINED,
        ShadowAdmissionState.SHADOW_REJECTED,
        ShadowAdmissionState.SHADOW_RETIRED,
    }:
        return existing
    if incoming == ShadowAdmissionState.SHADOW_REJECTED:
        return incoming
    if incoming == ShadowAdmissionState.SHADOW_QUARANTINED:
        return incoming
    if existing == ShadowAdmissionState.SHADOW_REVIEW_REQUIRED:
        return existing
    return incoming


def _json(payload: Any) -> str:  # noqa: ANN401
    return json.dumps(payload, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def _utc_iso(value: datetime | None) -> str:
    current = value or datetime.now(UTC)
    if current.tzinfo is None:
        current = current.replace(tzinfo=UTC)
    return current.astimezone(UTC).isoformat()


__all__ = [
    "ALLOWED_SHADOW_TRANSITIONS",
    "SHADOW_ADMISSION_DB_NAME",
    "SHADOW_ADMISSION_SCHEMA_VERSION",
    "SHADOW_PENDING_TARGETS",
    "ShadowAdmissionState",
    "ShadowAdmissionStore",
    "ShadowImportResult",
    "candidate_id_for",
    "shadow_state_for_decision",
]
