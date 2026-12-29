"""Append-only action/outcome ledgers for Phase 73 shadow learning traces.

This module records what runtime paths already did. It does not mutate policy,
enable QLoRA, invoke LLMs, or change task execution decisions.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aria.core.schemas.execution import CapabilityCall, EvidenceBundleRef, ExecutionResult
from aria.utils.logging import get_logger

logger = get_logger(__name__)

ACTION_SCHEMA_VERSION = "phase73.action_ledger.v1"
OUTCOME_SCHEMA_VERSION = "phase73.outcome_ledger.v1"
LIVE_TRACE_SCHEMA_VERSION = "phase73.live_shadow_ledger.v1"
LIVE_TRACE_MANIFEST_SCHEMA_VERSION = "phase73.live_shadow_ledger.manifest.v1"
LIVE_TRACE_VERDICT = "PHASE73_LIVE_SHADOW_LEDGER_READY"
DEFAULT_LEDGER_ROOT = Path("output") / "tasks"
_MAX_TEXT_LENGTH = 500
_SAFE_TASK_ID_RE = re.compile(r"[^A-Za-z0-9_.=-]+")

ACTION_STATUSES = {"planned", "blocked", "approved", "executed", "failed", "skipped"}
OUTCOME_SIGNALS = {"positive", "negative", "neutral", "unknown"}
HITL_ACTION_TYPES = {
    "manual_hitl_approval",
    "manual_hitl_response",
    "pre_restart_hitl_request",
    "post_resume_hitl_request",
    "hitl_request",
}


@dataclass(frozen=True)
class ShadowLedgerWriteResult:
    """Result for one best-effort shadow ledger write."""

    ok: bool
    trace_dir: str
    action_id: str | None = None
    outcome_id: str | None = None
    warnings: tuple[str, ...] = ()
    error: str | None = None


def shadow_ledger_enabled() -> bool:
    """Return True unless explicitly disabled for local audit output."""
    return str(os.getenv("ARIA_PHASE73_SHADOW_LEDGER_DISABLED") or "").strip().lower() not in {
        "1",
        "true",
        "yes",
    }


def default_live_shadow_trace_dir(task_id: str, *, root: str | Path | None = None) -> Path:
    """Return the default task-scoped live shadow trace directory."""
    safe_task_id = _safe_path_segment(task_id or "unknown")
    base = Path(root) if root is not None else DEFAULT_LEDGER_ROOT
    return base / safe_task_id / "learning_trace"


def _safe_path_segment(value: str) -> str:
    text = _SAFE_TASK_ID_RE.sub("_", str(value or "").strip())[:120].strip("._-")
    return text or "unknown"


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _canonical_json(value: Any) -> str:  # noqa: ANN401
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), default=str)


def _stable_id(prefix: str, payload: dict[str, Any]) -> str:
    digest = hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()[:16]
    return f"{prefix}_{digest}"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _json_safe(value: Any) -> Any:  # noqa: ANN401, PLR0911
    if isinstance(value, dict):
        return {
            str(k): _json_safe(v) for k, v in sorted(value.items(), key=lambda item: str(item[0]))
        }
    if isinstance(value, (list, tuple, set)):
        return [_json_safe(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        if isinstance(value, str) and len(value) > _MAX_TEXT_LENGTH:
            return value[:_MAX_TEXT_LENGTH] + "...[truncated]"
        return value
    if hasattr(value, "model_dump"):
        try:
            return _json_safe(value.model_dump(mode="json"))
        except Exception:  # noqa: BLE001
            return str(value)
    return str(value)


def _as_dict(value: Any) -> dict[str, Any]:  # noqa: ANN401
    return dict(value) if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:  # noqa: ANN401
    return list(value) if isinstance(value, list) else []


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        value = json.loads(line)
        if isinstance(value, dict):
            rows.append(value)
    return rows


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str), encoding="utf-8")


def artifact_ref(path: str | Path, *, ref_type: str = "artifact") -> dict[str, str]:
    """Build a normalized artifact reference."""
    return {"path": Path(path).as_posix(), "ref_type": ref_type}


def evidence_manifest_ref_from_bundle(
    evidence_ref: EvidenceBundleRef | dict[str, Any] | None,
    *,
    base_dir: str | Path = Path("data") / "artifacts" / "evidence",
) -> dict[str, str] | None:
    """Return the manifest path for an evidence bundle ref when enough metadata exists."""
    if evidence_ref is None:
        return None
    payload = (
        evidence_ref.model_dump(mode="json")
        if isinstance(evidence_ref, EvidenceBundleRef)
        else dict(evidence_ref)
    )
    bundle_id = str(payload.get("evidence_bundle_id") or "").strip()
    run_id = str(payload.get("run_id") or "").strip()
    step_id = str(payload.get("step_id") or "").strip()
    created_at = str(payload.get("created_at") or "").strip()
    if not (bundle_id and run_id and step_id and created_at):
        return None
    try:
        evidence_date = datetime.fromisoformat(created_at).date().isoformat()
    except ValueError:
        return None
    manifest = Path(base_dir) / evidence_date / run_id / step_id / bundle_id / "manifest.json"
    return artifact_ref(manifest)


class ActionOutcomeLedgerWriter:
    """Append-only JSONL writer for one task-scoped shadow ledger."""

    def __init__(
        self,
        *,
        task_id: str,
        trace_dir: str | Path | None = None,
        run_id: str | None = None,
        execution_id: str | None = None,
        trace_id: str | None = None,
    ) -> None:
        """Create a writer for one task-scoped ledger directory."""
        self.task_id = str(task_id or "").strip()
        if not self.task_id:
            msg = "task_id is required for shadow ledger writes"
            raise ValueError(msg)
        self.trace_dir = (
            Path(trace_dir)
            if trace_dir is not None
            else default_live_shadow_trace_dir(self.task_id)
        )
        self.run_id = str(run_id or self.task_id)
        self.execution_id = execution_id
        self.trace_id = trace_id
        self.trace_dir.mkdir(parents=True, exist_ok=True)
        self._ensure_files()
        self.refresh_summary_manifest()

    @property
    def action_path(self) -> Path:
        """Return action ledger path."""
        return self.trace_dir / "action_ledger.jsonl"

    @property
    def outcome_path(self) -> Path:
        """Return outcome ledger path."""
        return self.trace_dir / "outcome_ledger.jsonl"

    @property
    def summary_path(self) -> Path:
        """Return summary path."""
        return self.trace_dir / "summary.json"

    @property
    def manifest_path(self) -> Path:
        """Return manifest path."""
        return self.trace_dir / "manifest.json"

    def append_action(  # noqa: PLR0913
        self,
        *,
        step_id: str,
        actor_component: str,
        capability: str,
        action_type: str,
        input_summary: str,
        normalized_parameters: dict[str, Any] | None = None,
        safety_policy_decision: dict[str, Any] | None = None,
        hitl_required: bool = False,
        hitl_request_id: str | None = None,
        evidence_refs: list[dict[str, str]] | None = None,
        status: str = "executed",
        error_summary: str | None = None,
        timestamp: str | None = None,
        correlation_seed: str | None = None,
        run_id: str | None = None,
        execution_id: str | None = None,
    ) -> dict[str, Any]:
        """Append one action record and return it."""
        normalized_status = str(status or "").strip().lower()
        if normalized_status not in ACTION_STATUSES:
            msg = f"invalid action status: {status}"
            raise ValueError(msg)
        ts = timestamp or _now_iso()
        seed = {
            "task_id": self.task_id,
            "step_id": str(step_id or ""),
            "capability": str(capability or ""),
            "action_type": str(action_type or ""),
            "timestamp": ts,
            "correlation_seed": correlation_seed or "",
        }
        action_id = _stable_id("act", seed)
        sequence = len(_load_jsonl(self.action_path)) + 1
        record = {
            "schema_version": ACTION_SCHEMA_VERSION,
            "task_id": self.task_id,
            "run_id": str(run_id or self.run_id),
            "execution_id": execution_id if execution_id is not None else self.execution_id,
            "step_id": str(step_id or "unknown"),
            "action_id": action_id,
            "timestamp": ts,
            "actor_component": str(actor_component or "unknown"),
            "capability": str(capability or "unknown"),
            "action_type": str(action_type or "unknown"),
            "input_summary": str(input_summary or ""),
            "normalized_parameters": _json_safe(normalized_parameters or {}),
            "safety_policy_decision": _json_safe(safety_policy_decision or {}),
            "hitl_required": bool(hitl_required),
            "hitl_request_id": str(hitl_request_id or "").strip() or None,
            "evidence_refs": _json_safe(evidence_refs or []),
            "status": normalized_status,
            "error_summary": str(error_summary or "").strip() or None,
            "correlation_id": _stable_id(
                "corr",
                {
                    "task_id": self.task_id,
                    "step_id": str(step_id or ""),
                    "seed": correlation_seed or action_id,
                },
            ),
            "ledger_sequence": sequence,
            "shadow_mode": "audit_only",
        }
        self._append_jsonl(self.action_path, record)
        self.refresh_summary_manifest()
        return record

    def append_outcome(  # noqa: PLR0913
        self,
        *,
        action: dict[str, Any],
        success: bool,
        status: str,
        result_summary: str,
        measurable_metrics: dict[str, Any] | None = None,
        error_type: str | None = None,
        retry_count: int = 0,
        evidence_refs: list[dict[str, str]] | None = None,
        verifier_refs: list[dict[str, str]] | None = None,
        human_feedback: dict[str, Any] | None = None,
        learning_signal: str = "unknown",
        timestamp: str | None = None,
    ) -> dict[str, Any]:
        """Append one outcome record and return it."""
        signal = str(learning_signal or "unknown").strip().lower()
        if signal not in OUTCOME_SIGNALS:
            signal = "unknown"
        ts = timestamp or _now_iso()
        sequence = len(_load_jsonl(self.outcome_path)) + 1
        outcome_id = _stable_id(
            "out",
            {
                "task_id": self.task_id,
                "action_id": str(action.get("action_id") or ""),
                "status": status,
                "result_summary": result_summary,
                "timestamp": ts,
            },
        )
        record = {
            "schema_version": OUTCOME_SCHEMA_VERSION,
            "task_id": self.task_id,
            "action_id": str(action.get("action_id") or ""),
            "step_id": str(action.get("step_id") or "unknown"),
            "outcome_id": outcome_id,
            "timestamp": ts,
            "success": bool(success),
            "status": str(status or "unknown"),
            "result_summary": str(result_summary or ""),
            "measurable_metrics": _json_safe(measurable_metrics or {}),
            "error_type": str(error_type or "").strip() or None,
            "retry_count": int(retry_count or 0),
            "evidence_refs": _json_safe(
                evidence_refs if evidence_refs is not None else action.get("evidence_refs") or []
            ),
            "verifier_refs": _json_safe(verifier_refs or []),
            "human_feedback": _json_safe(human_feedback) if human_feedback is not None else None,
            "learning_signal": signal,
            "ledger_sequence": sequence,
            "shadow_mode": "audit_only",
        }
        self._append_jsonl(self.outcome_path, record)
        self.refresh_summary_manifest()
        return record

    def append_action_outcome(  # noqa: PLR0913
        self,
        *,
        success: bool,
        outcome_status: str,
        result_summary: str,
        learning_signal: str,
        action_kwargs: dict[str, Any],
        measurable_metrics: dict[str, Any] | None = None,
        error_type: str | None = None,
        retry_count: int = 0,
        verifier_refs: list[dict[str, str]] | None = None,
        human_feedback: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        """Append an action and matching outcome in one call."""
        action = self.append_action(**action_kwargs)
        outcome = self.append_outcome(
            action=action,
            success=success,
            status=outcome_status,
            result_summary=result_summary,
            measurable_metrics=measurable_metrics,
            error_type=error_type,
            retry_count=retry_count,
            verifier_refs=verifier_refs,
            human_feedback=human_feedback,
            learning_signal=learning_signal,
        )
        return action, outcome

    def refresh_summary_manifest(self) -> None:
        """Refresh non-append metadata files for the current ledger contents."""
        actions = _load_jsonl(self.action_path)
        outcomes = _load_jsonl(self.outcome_path)
        summary = {
            "schema_version": LIVE_TRACE_SCHEMA_VERSION,
            "verdict": LIVE_TRACE_VERDICT,
            "task_id": self.task_id,
            "run_id": self.run_id,
            "trace_id": self.trace_id,
            "generated_at": _now_iso(),
            "action_count": len(actions),
            "outcome_count": len(outcomes),
            "advisory_only": True,
            "shadow_mode": "audit_only",
            "claims_runtime_policy_mutation": False,
            "qlora_enabled": False,
            "self_improvement_enabled": False,
            "runtime_behavior_changed": False,
            "files": {
                "action_ledger": "action_ledger.jsonl",
                "outcome_ledger": "outcome_ledger.jsonl",
            },
        }
        _write_json(self.summary_path, summary)
        files = {
            "action_ledger.jsonl": _sha256_file(self.action_path),
            "outcome_ledger.jsonl": _sha256_file(self.outcome_path),
            "summary.json": _sha256_file(self.summary_path),
        }
        _write_json(
            self.manifest_path,
            {
                "schema_version": LIVE_TRACE_MANIFEST_SCHEMA_VERSION,
                "task_id": self.task_id,
                "files": files,
            },
        )

    def _ensure_files(self) -> None:
        self.action_path.touch(exist_ok=True)
        self.outcome_path.touch(exist_ok=True)

    @staticmethod
    def _append_jsonl(path: Path, record: dict[str, Any]) -> None:
        with path.open("a", encoding="utf-8") as fh:
            fh.write(_canonical_json(record))
            fh.write("\n")


def emit_task_submission_shadow(
    *,
    task_id: str,
    goal: str,
    domain: str,
    status: str,
    trace_dir: str | Path | None = None,
) -> ShadowLedgerWriteResult:
    """Record task creation as an audit-only shadow action/outcome."""
    return _emit_best_effort(
        task_id=task_id,
        trace_dir=trace_dir,
        action_kwargs={
            "step_id": "task_create",
            "actor_component": "api.tasks",
            "capability": "task.create",
            "action_type": "task_submission",
            "input_summary": "Task submission accepted by API.",
            "normalized_parameters": {"domain": domain, "goal": goal, "status": status},
            "safety_policy_decision": {"decision": "allow", "shadow_only": True},
            "status": "executed",
            "correlation_seed": "task_submission",
        },
        success=status not in {"quarantined", "failed"},
        outcome_status=status or "created",
        result_summary=f"Task API returned status={status}.",
        learning_signal="neutral",
    )


def emit_resume_api_call_shadow(
    *,
    task_id: str,
    response_status: str,
    previous_status: str | None,
    trace_dir: str | Path | None = None,
) -> ShadowLedgerWriteResult:
    """Record a resume endpoint call in shadow mode."""
    success = response_status == "resume_started"
    return _emit_best_effort(
        task_id=task_id,
        trace_dir=trace_dir,
        action_kwargs={
            "step_id": "resume",
            "actor_component": "api.tasks",
            "capability": "task.resume",
            "action_type": "resume_api_call",
            "input_summary": "Resume endpoint evaluated existing task state.",
            "normalized_parameters": {
                "task_id": task_id,
                "endpoint": f"/api/tasks/{task_id}/resume",
                "previous_status": previous_status,
                "response_status": response_status,
            },
            "safety_policy_decision": {"decision": "allow", "shadow_only": True},
            "status": "executed" if success else "skipped",
            "correlation_seed": f"resume:{response_status}",
        },
        success=success,
        outcome_status=response_status,
        result_summary=f"Resume endpoint returned {response_status}.",
        learning_signal="positive" if success else "neutral",
    )


def emit_hitl_response_shadow(  # noqa: PLR0913
    *,
    task_id: str,
    action: str,
    request_id: str | None,
    applied: bool,
    expected_request_id: str | None = None,
    ignored_reason: str | None = None,
    trace_dir: str | Path | None = None,
) -> ShadowLedgerWriteResult:
    """Record a human HITL response result in shadow mode."""
    normalized_action = str(action or "").strip().lower()
    action_type = (
        "manual_hitl_approval"
        if applied and normalized_action in {"approve", "correct", "completed", "retry"}
        else "manual_hitl_response"
    )
    return _emit_best_effort(
        task_id=task_id,
        trace_dir=trace_dir,
        action_kwargs={
            "step_id": "hitl",
            "actor_component": "human_operator",
            "capability": "hitl.respond",
            "action_type": action_type,
            "input_summary": "Human operator submitted a HITL response.",
            "normalized_parameters": {
                "action": normalized_action,
                "request_id": request_id,
                "expected_request_id": expected_request_id,
                "applied": applied,
                "ignored_reason": ignored_reason,
            },
            "safety_policy_decision": {
                "decision": "approved_by_human" if applied else "not_applied",
                "auto_approve": False,
                "automation_mode": False,
                "hidden_approval": False,
            },
            "hitl_required": True,
            "hitl_request_id": request_id,
            "status": "approved" if applied else "skipped",
            "correlation_seed": f"hitl:{request_id}:{normalized_action}:{applied}",
        },
        success=applied,
        outcome_status="accepted" if applied else "ignored",
        result_summary="HITL response accepted." if applied else "HITL response ignored.",
        human_feedback={"action": normalized_action, "request_id": request_id},
        learning_signal="positive" if applied else "neutral",
    )


def emit_task_terminal_verification_shadow(
    *,
    task_id: str,
    state: dict[str, Any],
    trace_dir: str | Path | None = None,
) -> tuple[ShadowLedgerWriteResult, ...]:
    """Record terminal structured-result and evidence checks from persisted task state."""
    if str(state.get("status") or "").strip().lower() not in {"completed", "failed"}:
        return ()
    result = _as_dict(state.get("result"))
    evidence = state.get("evidence_bundle_ref")
    evidence_ref = evidence_manifest_ref_from_bundle(
        evidence if isinstance(evidence, dict) else None
    )
    evidence_refs = [evidence_ref] if evidence_ref is not None else []
    emitted: list[ShadowLedgerWriteResult] = []
    if result:
        if "page_title" in result or "release_or_version_text" in result:
            required = (
                "page_title",
                "url",
                "release_or_version_text",
                "primary_download_text",
            )
        else:
            required = ("title", "url")
        missing = [field for field in required if not str(result.get(field) or "").strip()]
        emitted.append(
            _emit_best_effort(
                task_id=task_id,
                trace_dir=trace_dir,
                action_kwargs={
                    "step_id": "verification",
                    "actor_component": "api.tasks",
                    "capability": "verifier.structured_result",
                    "action_type": "structured_result_verification",
                    "input_summary": (
                        "Task finalization checked persisted structured result "
                        "fields."
                    ),
                    "normalized_parameters": {
                        "required_fields": list(required),
                        "missing_fields": missing,
                    },
                    "safety_policy_decision": {"decision": "allow", "shadow_only": True},
                    "evidence_refs": evidence_refs,
                    "status": "executed" if not missing else "failed",
                    "error_summary": ",".join(missing) if missing else None,
                    "correlation_seed": "structured_result_verification",
                },
                success=not missing,
                outcome_status="verified" if not missing else "failed",
                result_summary="Structured result fields verified."
                if not missing
                else "Structured result fields missing.",
                evidence_refs=evidence_refs,
                learning_signal="positive" if not missing else "negative",
            )
        )
    if evidence_refs:
        emitted.append(
            _emit_best_effort(
                task_id=task_id,
                trace_dir=trace_dir,
                action_kwargs={
                    "step_id": "verification",
                    "actor_component": "api.tasks",
                    "capability": "verifier.evidence_hash",
                    "action_type": "evidence_hash_verification",
                    "input_summary": (
                        "Task finalization linked evidence manifest for offline "
                        "hash verification."
                    ),
                    "normalized_parameters": {"manifest": evidence_refs[0]["path"]},
                    "safety_policy_decision": {"decision": "allow", "shadow_only": True},
                    "evidence_refs": evidence_refs,
                    "status": "executed",
                    "correlation_seed": "evidence_hash_verification",
                },
                success=True,
                outcome_status="linked",
                result_summary="Evidence manifest reference linked in live shadow ledger.",
                evidence_refs=evidence_refs,
                learning_signal="positive",
            )
        )
    return tuple(emitted)


def emit_hand_execution_shadow(
    *,
    call: CapabilityCall,
    result: ExecutionResult,
    trace_dir: str | Path | None = None,
) -> ShadowLedgerWriteResult:
    """Record one Hand execution result without changing Hand behavior."""
    task_id = str(call.context.session_id or "").strip()
    if not task_id:
        return ShadowLedgerWriteResult(ok=False, trace_dir="", error="missing_task_id")
    payload = _as_dict(result.result)
    error_details = _as_dict(result.error.details if result.error is not None else None)
    hitl_request = _extract_hitl_request(payload, error_details)
    safety_decision = _extract_safety_decision(payload, error_details)
    hitl_required = bool(hitl_request) or safety_decision == "require_human"
    evidence_ref = evidence_manifest_ref_from_bundle(getattr(result, "evidence_bundle_ref", None))
    evidence_refs = [evidence_ref] if evidence_ref is not None else []
    action_type = _action_type_for_capability(call.capability, hitl_required=hitl_required)
    status = "executed" if result.success else ("blocked" if hitl_required else "failed")
    outcome_status = (
        "completed" if result.success else ("blocked_waiting_human" if hitl_required else "failed")
    )
    return _emit_best_effort(
        task_id=task_id,
        trace_dir=trace_dir,
        run_id=task_id,
        execution_id=result.execution_id,
        trace_id=call.context.trace_id,
        action_kwargs={
            "step_id": str(call.context.step_id or "unknown"),
            "actor_component": "hand.executor",
            "capability": str(call.capability or "unknown"),
            "action_type": action_type,
            "input_summary": f"Hand executed capability {call.capability}.",
            "normalized_parameters": call.parameters,
            "safety_policy_decision": _safety_decision_payload(
                payload,
                error_details,
                safety_decision=safety_decision,
            ),
            "hitl_required": hitl_required,
            "hitl_request_id": str(hitl_request.get("request_id") or "").strip() or None,
            "evidence_refs": evidence_refs,
            "status": status,
            "error_summary": result.error.message if result.error is not None else None,
            "timestamp": result.started_at.isoformat() if result.started_at else None,
            "correlation_seed": f"{call.call_id}:{result.execution_id}:{status}",
        },
        success=bool(result.success),
        outcome_status=outcome_status,
        result_summary=_hand_result_summary(call.capability, result, hitl_required=hitl_required),
        measurable_metrics={
            "duration_ms": result.duration_ms,
            "semantic_success": result.semantic_success,
            "semantic_score": result.semantic_score,
        },
        error_type=result.error.code if result.error is not None else None,
        retry_count=int(call.context.retry_count or 0),
        evidence_refs=evidence_refs,
        learning_signal="positive"
        if result.success
        else ("neutral" if hitl_required else "negative"),
    )


def _emit_best_effort(  # noqa: PLR0913
    *,
    task_id: str,
    action_kwargs: dict[str, Any],
    success: bool,
    outcome_status: str,
    result_summary: str,
    learning_signal: str,
    trace_dir: str | Path | None = None,
    run_id: str | None = None,
    execution_id: str | None = None,
    trace_id: str | None = None,
    measurable_metrics: dict[str, Any] | None = None,
    error_type: str | None = None,
    retry_count: int = 0,
    evidence_refs: list[dict[str, str]] | None = None,
    verifier_refs: list[dict[str, str]] | None = None,
    human_feedback: dict[str, Any] | None = None,
) -> ShadowLedgerWriteResult:
    if not shadow_ledger_enabled():
        return ShadowLedgerWriteResult(ok=False, trace_dir="", warnings=("shadow_ledger_disabled",))
    try:
        writer = ActionOutcomeLedgerWriter(
            task_id=task_id,
            trace_dir=trace_dir,
            run_id=run_id,
            execution_id=execution_id,
            trace_id=trace_id,
        )
        action, outcome = writer.append_action_outcome(
            success=success,
            outcome_status=outcome_status,
            result_summary=result_summary,
            learning_signal=learning_signal,
            action_kwargs=action_kwargs,
            measurable_metrics=measurable_metrics,
            error_type=error_type,
            retry_count=retry_count,
            verifier_refs=verifier_refs,
            human_feedback=human_feedback,
        )
        if evidence_refs is not None and not action.get("evidence_refs"):
            # Keep writer behavior deterministic when caller supplied explicit refs
            # only for the outcome.
            pass
        return ShadowLedgerWriteResult(
            ok=True,
            trace_dir=str(writer.trace_dir),
            action_id=str(action.get("action_id") or ""),
            outcome_id=str(outcome.get("outcome_id") or ""),
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "Live shadow ledger emission failed",
            task_id=task_id,
            error=str(exc),
        )
        return ShadowLedgerWriteResult(ok=False, trace_dir=str(trace_dir or ""), error=str(exc))


def _extract_hitl_request(
    payload: dict[str, Any],
    error_details: dict[str, Any],
) -> dict[str, Any]:
    for candidate in (
        error_details.get("hitl_request"),
        _as_dict(error_details.get("capability_result")).get("hitl_request"),
        payload.get("hitl_request"),
    ):
        if isinstance(candidate, dict):
            return candidate
    return {}


def _extract_safety_decision(payload: dict[str, Any], error_details: dict[str, Any]) -> str:
    candidates = (
        payload.get("safety_decision"),
        error_details.get("safety_decision"),
        _as_dict(error_details.get("capability_result")).get("safety_decision"),
        _as_dict(payload.get("policy_evaluation")).get("decision"),
    )
    for item in candidates:
        text = str(item or "").strip().lower()
        if text:
            return text
    return "allow"


def _safety_decision_payload(
    payload: dict[str, Any],
    error_details: dict[str, Any],
    *,
    safety_decision: str,
) -> dict[str, Any]:
    out = {"decision": safety_decision or "allow", "shadow_only": True}
    policy = _as_dict(payload.get("policy_evaluation") or error_details.get("policy_evaluation"))
    if policy:
        out["policy_evaluation"] = policy
    if "automation_mode" in payload:
        out["automation_mode"] = bool(payload.get("automation_mode"))
    return out


def _action_type_for_capability(capability: str, *, hitl_required: bool) -> str:
    normalized = str(capability or "").strip().lower()
    if hitl_required:
        return "hitl_request"
    if normalized == "web.navigate":
        return "browser_navigate"
    if normalized == "web.extract":
        return "browser_extract"
    if normalized.startswith("web."):
        return normalized.replace(".", "_")
    return "hand_execution"


def _hand_result_summary(capability: str, result: ExecutionResult, *, hitl_required: bool) -> str:
    if hitl_required:
        return f"Capability {capability} requested human approval."
    if result.success:
        return f"Capability {capability} completed."
    if result.error is not None:
        return f"Capability {capability} failed: {result.error.code}."
    return f"Capability {capability} failed."


__all__ = [
    "ACTION_SCHEMA_VERSION",
    "LIVE_TRACE_MANIFEST_SCHEMA_VERSION",
    "LIVE_TRACE_SCHEMA_VERSION",
    "LIVE_TRACE_VERDICT",
    "OUTCOME_SCHEMA_VERSION",
    "ActionOutcomeLedgerWriter",
    "ShadowLedgerWriteResult",
    "artifact_ref",
    "default_live_shadow_trace_dir",
    "emit_hand_execution_shadow",
    "emit_hitl_response_shadow",
    "emit_resume_api_call_shadow",
    "emit_task_submission_shadow",
    "emit_task_terminal_verification_shadow",
    "evidence_manifest_ref_from_bundle",
    "shadow_ledger_enabled",
]
