"""SQLite metadata index for learning/evidence records (refs only)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


def _json_dumps(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)


class LearningMetadataIndex:
    """Metadata-only index for discoverability, lineage and effect tracking."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS learning_records (
                    record_id TEXT PRIMARY KEY,
                    kind TEXT NOT NULL,
                    source_store TEXT NOT NULL,
                    source_ref TEXT NOT NULL,
                    trace_id TEXT,
                    run_id TEXT,
                    step_id TEXT,
                    decision_id TEXT,
                    domain TEXT,
                    capability TEXT,
                    polarity TEXT,
                    root_cause_type TEXT,
                    teacher_feedback_id TEXT,
                    judge_verdict_id TEXT,
                    evidence_bundle_id TEXT,
                    quality_score REAL,
                    payload_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_learning_records_lookup
                    ON learning_records(kind, domain, capability, root_cause_type);

                CREATE TABLE IF NOT EXISTS evidence_bundles (
                    evidence_bundle_id TEXT PRIMARY KEY,
                    trace_id TEXT,
                    run_id TEXT,
                    step_id TEXT,
                    domain TEXT,
                    capability TEXT,
                    capture_stage TEXT,
                    producer TEXT,
                    redaction_status TEXT,
                    quality_score REAL,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS decision_contexts (
                    decision_id TEXT PRIMARY KEY,
                    decision_type TEXT NOT NULL,
                    step_id TEXT,
                    trace_id TEXT,
                    run_id TEXT,
                    selection_confidence REAL,
                    selected_option TEXT,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS teacher_critique_consumption (
                    teacher_critique_id TEXT PRIMARY KEY,
                    teacher_request_id TEXT NOT NULL,
                    judge_verdict_id TEXT,
                    trigger_reason TEXT NOT NULL,
                    consumed_by_brain INTEGER NOT NULL,
                    consumed_by_executor_policy INTEGER NOT NULL,
                    outcome_after_apply TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS learning_effect_records (
                    learning_item_id TEXT NOT NULL,
                    applied_at_decision_id TEXT,
                    retrieved_at_step_id TEXT,
                    effect_verdict TEXT NOT NULL,
                    error_signature_before TEXT,
                    error_signature_after TEXT,
                    same_condition_repeat_count INTEGER NOT NULL,
                    confidence_delta REAL NOT NULL,
                    payload_json TEXT NOT NULL,
                    PRIMARY KEY (learning_item_id, applied_at_decision_id)
                );
                """
            )

    def upsert_learning_record(self, payload: dict[str, Any]) -> None:
        row = dict(payload)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO learning_records(
                    record_id, kind, source_store, source_ref, trace_id, run_id, step_id, decision_id,
                    domain, capability, polarity, root_cause_type, teacher_feedback_id, judge_verdict_id,
                    evidence_bundle_id, quality_score, payload_json
                ) VALUES(
                    :record_id, :kind, :source_store, :source_ref, :trace_id, :run_id, :step_id, :decision_id,
                    :domain, :capability, :polarity, :root_cause_type, :teacher_feedback_id, :judge_verdict_id,
                    :evidence_bundle_id, :quality_score, :payload_json
                )
                ON CONFLICT(record_id) DO UPDATE SET
                    payload_json=excluded.payload_json,
                    root_cause_type=excluded.root_cause_type,
                    quality_score=excluded.quality_score,
                    evidence_bundle_id=excluded.evidence_bundle_id,
                    judge_verdict_id=excluded.judge_verdict_id,
                    teacher_feedback_id=excluded.teacher_feedback_id
                """,
                {
                    "record_id": str(row.get("record_id") or ""),
                    "kind": str(row.get("kind") or "unknown"),
                    "source_store": str(row.get("source_store") or "unknown"),
                    "source_ref": str(row.get("source_ref") or ""),
                    "trace_id": row.get("trace_id"),
                    "run_id": row.get("run_id"),
                    "step_id": row.get("step_id"),
                    "decision_id": row.get("decision_id"),
                    "domain": row.get("domain"),
                    "capability": row.get("capability"),
                    "polarity": row.get("polarity"),
                    "root_cause_type": row.get("root_cause_type"),
                    "teacher_feedback_id": row.get("teacher_feedback_id"),
                    "judge_verdict_id": row.get("judge_verdict_id"),
                    "evidence_bundle_id": row.get("evidence_bundle_id"),
                    "quality_score": row.get("quality_score"),
                    "payload_json": _json_dumps(row),
                },
            )

    def upsert_evidence_bundle(self, payload: dict[str, Any]) -> None:
        row = dict(payload)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO evidence_bundles(
                    evidence_bundle_id, trace_id, run_id, step_id, domain, capability, capture_stage,
                    producer, redaction_status, quality_score, payload_json
                ) VALUES(
                    :evidence_bundle_id, :trace_id, :run_id, :step_id, :domain, :capability, :capture_stage,
                    :producer, :redaction_status, :quality_score, :payload_json
                )
                ON CONFLICT(evidence_bundle_id) DO UPDATE SET payload_json=excluded.payload_json
                """,
                {
                    "evidence_bundle_id": str(row.get("evidence_bundle_id") or ""),
                    "trace_id": row.get("trace_id"),
                    "run_id": row.get("run_id"),
                    "step_id": row.get("step_id"),
                    "domain": row.get("domain"),
                    "capability": row.get("capability"),
                    "capture_stage": row.get("capture_stage"),
                    "producer": row.get("producer"),
                    "redaction_status": row.get("redaction_status"),
                    "quality_score": row.get("evidence_quality_score") or row.get("quality_score"),
                    "payload_json": _json_dumps(row),
                },
            )

    def upsert_decision_context(self, payload: dict[str, Any]) -> None:
        row = dict(payload)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO decision_contexts(
                    decision_id, decision_type, step_id, trace_id, run_id, selection_confidence, selected_option, payload_json
                ) VALUES(
                    :decision_id, :decision_type, :step_id, :trace_id, :run_id, :selection_confidence, :selected_option, :payload_json
                )
                ON CONFLICT(decision_id) DO UPDATE SET payload_json=excluded.payload_json
                """,
                {
                    "decision_id": str(row.get("decision_id") or ""),
                    "decision_type": str(row.get("decision_type") or "unknown"),
                    "step_id": row.get("step_id"),
                    "trace_id": row.get("trace_id"),
                    "run_id": row.get("run_id"),
                    "selection_confidence": row.get("selection_confidence"),
                    "selected_option": row.get("selected_option"),
                    "payload_json": _json_dumps(row),
                },
            )

    def upsert_teacher_critique_consumption(self, payload: dict[str, Any]) -> None:
        row = dict(payload)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO teacher_critique_consumption(
                    teacher_critique_id, teacher_request_id, judge_verdict_id, trigger_reason,
                    consumed_by_brain, consumed_by_executor_policy, outcome_after_apply, payload_json
                ) VALUES(
                    :teacher_critique_id, :teacher_request_id, :judge_verdict_id, :trigger_reason,
                    :consumed_by_brain, :consumed_by_executor_policy, :outcome_after_apply, :payload_json
                )
                ON CONFLICT(teacher_critique_id) DO UPDATE SET payload_json=excluded.payload_json
                """,
                {
                    "teacher_critique_id": str(row.get("teacher_critique_id") or ""),
                    "teacher_request_id": str(row.get("teacher_request_id") or ""),
                    "judge_verdict_id": row.get("judge_verdict_id"),
                    "trigger_reason": str(row.get("trigger_reason") or "unknown"),
                    "consumed_by_brain": 1 if bool(row.get("consumed_by_brain")) else 0,
                    "consumed_by_executor_policy": 1 if bool(row.get("consumed_by_executor_policy")) else 0,
                    "outcome_after_apply": str(row.get("outcome_after_apply") or "inconclusive"),
                    "payload_json": _json_dumps(row),
                },
            )

    def upsert_learning_effect_record(self, payload: dict[str, Any]) -> None:
        row = dict(payload)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO learning_effect_records(
                    learning_item_id, applied_at_decision_id, retrieved_at_step_id, effect_verdict,
                    error_signature_before, error_signature_after, same_condition_repeat_count,
                    confidence_delta, payload_json
                ) VALUES(
                    :learning_item_id, :applied_at_decision_id, :retrieved_at_step_id, :effect_verdict,
                    :error_signature_before, :error_signature_after, :same_condition_repeat_count,
                    :confidence_delta, :payload_json
                )
                ON CONFLICT(learning_item_id, applied_at_decision_id) DO UPDATE SET payload_json=excluded.payload_json
                """,
                {
                    "learning_item_id": str(row.get("learning_item_id") or ""),
                    "applied_at_decision_id": row.get("applied_at_decision_id"),
                    "retrieved_at_step_id": row.get("retrieved_at_step_id"),
                    "effect_verdict": str(row.get("effect_verdict") or "inconclusive"),
                    "error_signature_before": row.get("error_signature_before"),
                    "error_signature_after": row.get("error_signature_after"),
                    "same_condition_repeat_count": int(row.get("same_condition_repeat_count") or 0),
                    "confidence_delta": float(row.get("confidence_delta") or 0.0),
                    "payload_json": _json_dumps(row),
                },
            )

    def query_learning_records(
        self,
        *,
        kind: str | None = None,
        domain: str | None = None,
        capability: str | None = None,
        root_cause_type: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        where: list[str] = []
        params: dict[str, Any] = {"limit": max(1, int(limit))}
        if kind:
            where.append("kind = :kind")
            params["kind"] = kind
        if domain:
            where.append("domain = :domain")
            params["domain"] = domain
        if capability:
            where.append("capability = :capability")
            params["capability"] = capability
        if root_cause_type:
            where.append("root_cause_type = :root_cause_type")
            params["root_cause_type"] = root_cause_type
        sql = "SELECT payload_json FROM learning_records"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY rowid DESC LIMIT :limit"
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [json.loads(str(r["payload_json"])) for r in rows]

