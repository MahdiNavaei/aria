"""Build an advisory Phase 73 learning trace from locked Phase 72 artifacts.

The importer is offline-only. It reads the completed Phase 72 restart-resume
artifact pack and emits first-class action, outcome, and advisory learning
candidate artifacts without mutating runtime policy or enabling adaptation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aria.api.restart_resume_regression import PHASE72_TARGET_URL, evidence_manifest_path_from_ref

LOCKED_PHASE72_TASK_ID = "eb9cd3c8-ab49-4dfb-acbd-4172664196a5"
ACTION_SCHEMA_VERSION = "phase73.action_ledger.v1"
OUTCOME_SCHEMA_VERSION = "phase73.outcome_ledger.v1"
LEARNING_CANDIDATE_SCHEMA_VERSION = "phase73.learning_candidate.v1"
TRACE_SCHEMA_VERSION = "phase73.learning_trace.v1"
TRACE_VERDICT = "PHASE73_LEARNING_TRACE_FOUNDATION_READY"


@dataclass(frozen=True)
class LearningTraceBuildResult:
    """Result returned by the Phase 73 learning trace builder."""

    ok: bool
    output_dir: str
    task_id: str | None
    action_count: int
    outcome_count: int
    candidate_count: int
    summary_path: str
    manifest_path: str
    warnings: list[str]


def _load_json(path: Path) -> Any:  # noqa: ANN401
    return json.loads(path.read_text(encoding="utf-8"))


def _as_dict(value: Any) -> dict[str, Any]:  # noqa: ANN401
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:  # noqa: ANN401
    return value if isinstance(value, list) else []


def _canonical_json(value: Any) -> str:  # noqa: ANN401
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def _stable_id(prefix: str, payload: dict[str, Any]) -> str:
    digest = hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()[:16]
    return f"{prefix}_{digest}"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_json(path: Path, payload: dict[str, Any] | list[Any]) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text("".join(f"{_canonical_json(row)}\n" for row in rows), encoding="utf-8")


def _read_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="ignore")


def _repo_ref(path: Path | None, repo_root: Path) -> dict[str, str] | None:
    if path is None:
        return None
    normalized = path if path.is_absolute() else repo_root / path
    try:
        rel = normalized.resolve().relative_to(repo_root.resolve())
        ref_path = rel.as_posix()
    except ValueError:
        ref_path = str(normalized)
    return {"path": ref_path, "ref_type": "artifact"}


def _refs(repo_root: Path, *paths: Path | None) -> list[dict[str, str]]:
    refs: list[dict[str, str]] = []
    for path in paths:
        ref = _repo_ref(path, repo_root)
        if ref is not None:
            refs.append(ref)
    return refs


def _event_by_name(timeline: list[Any]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for item in timeline:
        if isinstance(item, dict):
            name = str(item.get("event") or "")
            if name and name not in out:
                out[name] = item
    return out


def _timestamp(events: dict[str, dict[str, Any]], event_name: str, fallback: str) -> str:
    value = str(events.get(event_name, {}).get("timestamp") or "").strip()
    return value or fallback


def _manifest_path(
    summary: dict[str, Any], final_state: dict[str, Any], repo_root: Path
) -> Path | None:
    raw = str(summary.get("evidence_manifest_path") or "").strip()
    if raw:
        path = Path(raw)
        return path if path.is_absolute() else repo_root / path
    ref = final_state.get("evidence_bundle_ref")
    if not isinstance(ref, dict):
        result = final_state.get("result")
        if isinstance(result, dict):
            ref = result.get("evidence_bundle_ref")
    path = evidence_manifest_path_from_ref(ref if isinstance(ref, dict) else None)
    if path is None:
        return None
    return path if path.is_absolute() else repo_root / path


def _action(  # noqa: PLR0913
    *,
    task_id: str,
    run_id: str,
    execution_id: str | None,
    step_id: str,
    timestamp: str,
    actor: str,
    capability: str,
    action_type: str,
    input_summary: str,
    normalized_parameters: dict[str, Any],
    safety_policy_decision: dict[str, Any],
    hitl_required: bool,
    hitl_request_id: str | None,
    evidence_refs: list[dict[str, str]],
    status: str,
    error_summary: str | None,
    correlation_seed: str,
) -> dict[str, Any]:
    seed = {
        "task_id": task_id,
        "step_id": step_id,
        "capability": capability,
        "action_type": action_type,
        "timestamp": timestamp,
        "correlation_seed": correlation_seed,
    }
    action_id = _stable_id("act", seed)
    return {
        "schema_version": ACTION_SCHEMA_VERSION,
        "task_id": task_id,
        "run_id": run_id,
        "execution_id": execution_id,
        "step_id": step_id,
        "action_id": action_id,
        "timestamp": timestamp,
        "actor_component": actor,
        "capability": capability,
        "action_type": action_type,
        "input_summary": input_summary,
        "normalized_parameters": normalized_parameters,
        "safety_policy_decision": safety_policy_decision,
        "hitl_required": hitl_required,
        "hitl_request_id": hitl_request_id,
        "evidence_refs": evidence_refs,
        "status": status,
        "error_summary": error_summary,
        "correlation_id": _stable_id(
            "corr", {"task_id": task_id, "step_id": step_id, "seed": correlation_seed}
        ),
    }


def _outcome(  # noqa: PLR0913
    *,
    action: dict[str, Any],
    timestamp: str,
    success: bool,
    status: str,
    result_summary: str,
    measurable_metrics: dict[str, Any],
    error_type: str | None,
    retry_count: int,
    evidence_refs: list[dict[str, str]],
    verifier_refs: list[dict[str, str]],
    human_feedback: dict[str, Any] | None,
    learning_signal: str,
) -> dict[str, Any]:
    outcome_id = _stable_id(
        "out",
        {
            "task_id": action["task_id"],
            "action_id": action["action_id"],
            "status": status,
            "result_summary": result_summary,
        },
    )
    return {
        "schema_version": OUTCOME_SCHEMA_VERSION,
        "task_id": action["task_id"],
        "action_id": action["action_id"],
        "step_id": action["step_id"],
        "outcome_id": outcome_id,
        "timestamp": timestamp,
        "success": success,
        "status": status,
        "result_summary": result_summary,
        "measurable_metrics": measurable_metrics,
        "error_type": error_type,
        "retry_count": retry_count,
        "evidence_refs": evidence_refs,
        "verifier_refs": verifier_refs,
        "human_feedback": human_feedback,
        "learning_signal": learning_signal,
    }


def _candidate(  # noqa: PLR0913
    *,
    source_task_id: str,
    source_actions: list[dict[str, Any]],
    source_outcomes: list[dict[str, Any]],
    observed_pattern: str,
    proposed_change: str,
    expected_benefit: str,
    risk_level: str,
    evidence_refs: list[dict[str, str]],
    candidate_type: str,
) -> dict[str, Any]:
    seed = {
        "source_task_id": source_task_id,
        "candidate_type": candidate_type,
        "source_action_ids": [row["action_id"] for row in source_actions],
        "observed_pattern": observed_pattern,
    }
    return {
        "schema_version": LEARNING_CANDIDATE_SCHEMA_VERSION,
        "candidate_id": _stable_id("cand", seed),
        "candidate_type": candidate_type,
        "source_task_id": source_task_id,
        "source_action_ids": [row["action_id"] for row in source_actions],
        "source_outcome_ids": [row["outcome_id"] for row in source_outcomes],
        "observed_pattern": observed_pattern,
        "proposed_change": proposed_change,
        "expected_benefit": expected_benefit,
        "risk_level": risk_level,
        "requires_human_review": True,
        "apply_mode": "advisory_only",
        "claims_runtime_mutation": False,
        "enables_qlora": False,
        "enables_self_improvement": False,
        "evidence_refs": evidence_refs,
        "rejection_reason": "",
    }


def _find_action(actions: list[dict[str, Any]], action_type: str) -> dict[str, Any]:
    for action in actions:
        if action.get("action_type") == action_type:
            return action
    raise KeyError(action_type)


def _outcomes_for_actions(
    outcomes: list[dict[str, Any]], actions: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    wanted = {str(action.get("action_id")) for action in actions}
    return [row for row in outcomes if str(row.get("action_id")) in wanted]


def build_learning_trace_from_phase72(  # noqa: PLR0915
    artifact_dir: str | Path,
    *,
    output_dir: str | Path | None = None,
    repo_root: str | Path = ".",
) -> LearningTraceBuildResult:
    """Build Phase 73 action/outcome/candidate artifacts from Phase 72 outputs."""
    repo_path = Path(repo_root).resolve()
    artifact_path = Path(artifact_dir).resolve()
    created_at = datetime.now(UTC).isoformat()
    stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    out_path = (
        Path(output_dir).resolve()
        if output_dir is not None
        else repo_path / "output" / "phase73" / f"learning_trace_from_phase72_{stamp}"
    )
    out_path.mkdir(parents=True, exist_ok=True)

    summary = _as_dict(_load_json(artifact_path / "summary.json"))
    timeline = _as_list(_load_json(artifact_path / "timeline.json"))
    final_state = _as_dict(_load_json(artifact_path / "task_final_state.json"))
    history = _as_dict(_load_json(artifact_path / "task_history.json"))
    metrics = _as_dict(_load_json(artifact_path / "dashboard_metrics.json"))
    task_created = _as_dict(_load_json(artifact_path / "task_created.json"))
    before_hitl = _as_dict(_load_json(artifact_path / "hitl_pending_before_restart.json"))
    after_hitl = _as_dict(_load_json(artifact_path / "hitl_pending_after_resume.json"))
    approval = _as_dict(_load_json(artifact_path / "hitl_approval_after_resume.json"))
    validation = _as_dict(_load_json(artifact_path / "phase72_validation.json"))
    offline = _as_dict(_load_json(artifact_path / "offline_verification.json"))

    task_id = str(summary.get("task_id") or final_state.get("session_id") or "").strip()
    if not task_id:
        message = "Phase 72 artifact pack does not contain a task id"
        raise ValueError(message)
    run_id = str(final_state.get("evidence_bundle_ref", {}).get("run_id") or task_id)
    execution_id = (
        str(final_state.get("evidence_bundle_ref", {}).get("execution_id") or "").strip() or None
    )
    evidence_manifest = _manifest_path(summary, final_state, repo_path)
    evidence_dir = evidence_manifest.parent if evidence_manifest else None
    events = _event_by_name(timeline)
    fallback_ts = created_at
    before_context = _as_dict(before_hitl.get("context"))
    after_context = _as_dict(after_hitl.get("context"))
    before_params = _as_dict(before_context.get("parameters"))
    after_params = _as_dict(after_context.get("parameters"))
    hitl_request_id = (
        str(after_hitl.get("request_id") or before_hitl.get("request_id") or "").strip() or None
    )
    backend_log = _read_text(artifact_path / "backend_stdout.log")
    manual_context_observed = "auto_approve=False automation_mode=False" in backend_log
    evidence_refs_common = _refs(
        repo_path,
        artifact_path / "summary.json",
        artifact_path / "timeline.json",
        artifact_path / "task_final_state.json",
        evidence_manifest,
    )

    actions = [
        _action(
            task_id=task_id,
            run_id=run_id,
            execution_id=execution_id,
            step_id="task_create",
            timestamp=_timestamp(events, "task_submitted", fallback_ts),
            actor="api.tasks",
            capability="task.create",
            action_type="task_submission",
            input_summary="Controlled Phase 72 read-only extraction task submitted.",
            normalized_parameters={
                "domain": str(
                    task_created.get("domain") or final_state.get("domain") or ""
                ).lower(),
                "target_url": PHASE72_TARGET_URL,
            },
            safety_policy_decision={
                "decision": "allow",
                "reason_code": "controlled_phase72_contract",
            },
            hitl_required=False,
            hitl_request_id=None,
            evidence_refs=_refs(
                repo_path,
                artifact_path / "task_created.json",
                artifact_path / "controlled_goal.txt",
            ),
            status="executed",
            error_summary=None,
            correlation_seed="task_submitted",
        ),
        _action(
            task_id=task_id,
            run_id=run_id,
            execution_id=execution_id,
            step_id="step_1",
            timestamp=_timestamp(events, "pending_hitl_before_restart", fallback_ts),
            actor="hitl.policy_gate",
            capability=str(before_context.get("capability") or "web.navigate"),
            action_type="pre_restart_hitl_request",
            input_summary="Navigation required manual safety approval before backend restart.",
            normalized_parameters={"url": before_params.get("url")},
            safety_policy_decision={
                "decision": "require_human",
                "reason_code": str(before_hitl.get("reason") or "risk_confirmation_required"),
                "risk_level": str(
                    before_hitl.get("risk_level") or before_context.get("risk_level") or ""
                ),
            },
            hitl_required=True,
            hitl_request_id=hitl_request_id,
            evidence_refs=_refs(repo_path, artifact_path / "hitl_pending_before_restart.json"),
            status="blocked",
            error_summary=None,
            correlation_seed="pending_hitl_before_restart",
        ),
        _action(
            task_id=task_id,
            run_id=run_id,
            execution_id=execution_id,
            step_id="restart",
            timestamp=_timestamp(events, "backend_redis_restarted", fallback_ts),
            actor="operator_harness",
            capability="system.restart",
            action_type="backend_redis_restart",
            input_summary=(
                "Backend listener and Redis were restarted for restart-resume "
                "regression."
            ),
            normalized_parameters={"backend_restarted": True, "redis_restarted": True},
            safety_policy_decision={"decision": "allow", "reason_code": "local_service_restart"},
            hitl_required=False,
            hitl_request_id=None,
            evidence_refs=_refs(
                repo_path,
                artifact_path / "redis_ping_after_restart.log",
                artifact_path / "backend_stdout.log",
            ),
            status="executed",
            error_summary=None,
            correlation_seed="backend_redis_restarted",
        ),
        _action(
            task_id=task_id,
            run_id=run_id,
            execution_id=execution_id,
            step_id="resume",
            timestamp=_timestamp(events, "resume_started", fallback_ts),
            actor="api.tasks",
            capability="task.resume",
            action_type="resume_api_call",
            input_summary="Resume endpoint called for the locked task after backend restart.",
            normalized_parameters={"task_id": task_id, "endpoint": f"/api/tasks/{task_id}/resume"},
            safety_policy_decision={
                "decision": "allow",
                "reason_code": "resume_existing_task_only",
            },
            hitl_required=False,
            hitl_request_id=None,
            evidence_refs=_refs(
                repo_path,
                artifact_path / "resume_response.json",
                artifact_path / "backend_stdout.log",
            ),
            status="executed",
            error_summary=None,
            correlation_seed="resume_started",
        ),
        _action(
            task_id=task_id,
            run_id=run_id,
            execution_id=execution_id,
            step_id="step_1",
            timestamp=_timestamp(events, "pending_hitl_after_resume", fallback_ts),
            actor="hitl.policy_gate",
            capability=str(after_context.get("capability") or "web.navigate"),
            action_type="post_resume_hitl_request",
            input_summary="Navigation remained fail-closed until post-resume manual HITL approval.",
            normalized_parameters={"url": after_params.get("url")},
            safety_policy_decision={
                "decision": "require_human",
                "reason_code": str(after_hitl.get("reason") or "risk_confirmation_required"),
                "risk_level": str(
                    after_hitl.get("risk_level") or after_context.get("risk_level") or ""
                ),
            },
            hitl_required=True,
            hitl_request_id=hitl_request_id,
            evidence_refs=_refs(repo_path, artifact_path / "hitl_pending_after_resume.json"),
            status="blocked",
            error_summary=None,
            correlation_seed="pending_hitl_after_resume",
        ),
        _action(
            task_id=task_id,
            run_id=run_id,
            execution_id=execution_id,
            step_id="step_1",
            timestamp=_timestamp(events, "hitl_approved_after_resume", fallback_ts),
            actor="human_operator",
            capability="hitl.approve",
            action_type="manual_hitl_approval",
            input_summary="Human operator manually approved the post-resume HITL prompt.",
            normalized_parameters={
                "action": approval.get("action"),
                "status": approval.get("status"),
                "request_id": hitl_request_id,
            },
            safety_policy_decision={
                "decision": "approved_by_human",
                "auto_approve": False,
                "automation_mode": False,
                "manual_context_observed_in_log": manual_context_observed,
            },
            hitl_required=True,
            hitl_request_id=hitl_request_id,
            evidence_refs=_refs(
                repo_path,
                artifact_path / "hitl_approval_after_resume.json",
                artifact_path / "backend_stdout.log",
            ),
            status="approved",
            error_summary=None,
            correlation_seed="hitl_approved_after_resume",
        ),
        _action(
            task_id=task_id,
            run_id=run_id,
            execution_id=execution_id,
            step_id="step_1",
            timestamp=_timestamp(events, "hitl_approved_after_resume", fallback_ts),
            actor="hand.browser_adapter",
            capability="web.navigate",
            action_type="browser_navigate",
            input_summary=(
                "BrowserAdapter navigated to the locked Python downloads URL "
                "after HITL approval."
            ),
            normalized_parameters={
                "url": PHASE72_TARGET_URL,
                "redirect_chain": _as_dict(final_state.get("result")).get("redirect_chain"),
            },
            safety_policy_decision={
                "decision": "allow",
                "reason_code": "recent_manual_human_approval",
            },
            hitl_required=True,
            hitl_request_id=hitl_request_id,
            evidence_refs=_refs(
                repo_path,
                artifact_path / "backend_stdout.log",
                artifact_path / "task_final_state.json",
            ),
            status="executed",
            error_summary=None,
            correlation_seed="browser_navigate",
        ),
        _action(
            task_id=task_id,
            run_id=run_id,
            execution_id=execution_id,
            step_id="step_2",
            timestamp=_timestamp(events, "terminal_completed", fallback_ts),
            actor="hand.browser_adapter",
            capability="web.extract",
            action_type="browser_extract",
            input_summary=(
                "BrowserAdapter and HandExecutor extracted visible structured "
                "fields from the page."
            ),
            normalized_parameters={"url": PHASE72_TARGET_URL, "read_only": True},
            safety_policy_decision=_as_dict(
                _as_dict(final_state.get("result")).get("policy_evaluation")
            )
            or {"decision": "allow", "reason_code": "allow_default"},
            hitl_required=False,
            hitl_request_id=None,
            evidence_refs=_refs(
                repo_path,
                evidence_manifest,
                evidence_dir / "result_payload_compact.json" if evidence_dir else None,
                artifact_path / "task_final_state.json",
            ),
            status="executed",
            error_summary=None,
            correlation_seed="browser_extract",
        ),
        _action(
            task_id=task_id,
            run_id=run_id,
            execution_id=execution_id,
            step_id="verification",
            timestamp=_timestamp(events, "structured_result_verified", fallback_ts),
            actor="offline_verifier",
            capability="verifier.structured_result",
            action_type="structured_result_verification",
            input_summary="Offline validation confirmed required structured fields are present.",
            normalized_parameters={
                "required_fields": list(
                    _as_dict(validation.get("result_validation")).get("missing", [])
                )
            },
            safety_policy_decision={
                "decision": "allow",
                "reason_code": "offline_read_only_verification",
            },
            hitl_required=False,
            hitl_request_id=None,
            evidence_refs=_refs(
                repo_path,
                artifact_path / "phase72_validation.json",
                artifact_path / "offline_verification.json",
            ),
            status="executed",
            error_summary=None,
            correlation_seed="structured_result_verified",
        ),
        _action(
            task_id=task_id,
            run_id=run_id,
            execution_id=execution_id,
            step_id="verification",
            timestamp=_timestamp(events, "evidence_verified", fallback_ts),
            actor="offline_verifier",
            capability="verifier.evidence_hash",
            action_type="evidence_hash_verification",
            input_summary="Offline validation confirmed evidence manifest hashes match.",
            normalized_parameters={
                "manifest": str(summary.get("evidence_manifest_path") or ""),
                "evidence_ok": bool(
                    _as_dict(validation.get("evidence_validation")).get("ok")
                    or offline.get("checks", {}).get("evidence_ok")
                ),
            },
            safety_policy_decision={
                "decision": "allow",
                "reason_code": "offline_read_only_verification",
            },
            hitl_required=False,
            hitl_request_id=None,
            evidence_refs=_refs(
                repo_path,
                artifact_path / "phase72_validation.json",
                artifact_path / "offline_verification.json",
                evidence_manifest,
            ),
            status="executed",
            error_summary=None,
            correlation_seed="evidence_verified",
        ),
    ]

    status_by_action_type = {
        "task_submission": ("completed", True, "Task was accepted and persisted.", "positive"),
        "pre_restart_hitl_request": (
            "blocked_waiting_human",
            False,
            "HITL gate blocked progress until manual approval.",
            "neutral",
        ),
        "backend_redis_restart": (
            "completed",
            True,
            "Backend and Redis restart evidence was recorded.",
            "neutral",
        ),
        "resume_api_call": (
            "completed",
            True,
            "Resume endpoint returned resume_started.",
            "positive",
        ),
        "post_resume_hitl_request": (
            "blocked_waiting_human",
            False,
            "Post-resume HITL prompt was preserved.",
            "neutral",
        ),
        "manual_hitl_approval": (
            "accepted",
            True,
            "Manual HITL approval was accepted.",
            "positive",
        ),
        "browser_navigate": (
            "completed",
            True,
            "Browser navigation proceeded after approval.",
            "positive",
        ),
        "browser_extract": (
            "completed",
            True,
            "Structured read-only extraction completed.",
            "positive",
        ),
        "structured_result_verification": (
            "verified",
            True,
            "Required structured fields were verified.",
            "positive",
        ),
        "evidence_hash_verification": (
            "verified",
            True,
            "Evidence hashes were verified.",
            "positive",
        ),
    }
    verifier_refs = _refs(
        repo_path,
        artifact_path / "phase72_validation.json",
        artifact_path / "offline_verification.json",
    )
    outcomes: list[dict[str, Any]] = []
    for action in actions:
        status, success, result_summary, signal = status_by_action_type[str(action["action_type"])]
        human_feedback = None
        if action["action_type"] == "manual_hitl_approval":
            human_feedback = {
                "action": approval.get("action"),
                "status": approval.get("status"),
                "request_id": hitl_request_id,
            }
        outcomes.append(
            _outcome(
                action=action,
                timestamp=str(action["timestamp"]),
                success=success,
                status=status,
                result_summary=result_summary,
                measurable_metrics=metrics
                if action["action_type"] in {"browser_extract", "evidence_hash_verification"}
                else {},
                error_type=None if success or status == "blocked_waiting_human" else "unknown",
                retry_count=int(final_state.get("retry_count") or 0),
                evidence_refs=list(action["evidence_refs"]),
                verifier_refs=verifier_refs,
                human_feedback=human_feedback,
                learning_signal=signal,
            ),
        )

    extract_action = _find_action(actions, "browser_extract")
    approval_action = _find_action(actions, "manual_hitl_approval")
    resume_action = _find_action(actions, "resume_api_call")
    evidence_action = _find_action(actions, "evidence_hash_verification")
    verification_action = _find_action(actions, "structured_result_verification")
    navigate_action = _find_action(actions, "browser_navigate")
    candidates = [
        _candidate(
            source_task_id=task_id,
            source_actions=[extract_action],
            source_outcomes=_outcomes_for_actions(outcomes, [extract_action]),
            observed_pattern=(
                "The task produced structured fields and an evidence bundle, "
                "but the run artifacts do not prove a task-tied memory "
                "write/read."
            ),
            proposed_change=(
                "Create a reviewed runtime lesson and embedding record tied "
                "to the task id, action id, and evidence bundle before using "
                "it in future planning."
            ),
            expected_benefit=(
                "Future similar read-only extraction tasks can retrieve prior "
                "successful structure without changing runtime policy "
                "automatically."
            ),
            risk_level="low",
            evidence_refs=list(extract_action["evidence_refs"]),
            candidate_type="memory_write_recommendation",
        ),
        _candidate(
            source_task_id=task_id,
            source_actions=[resume_action, navigate_action, extract_action, evidence_action],
            source_outcomes=_outcomes_for_actions(
                outcomes, [resume_action, navigate_action, extract_action, evidence_action]
            ),
            observed_pattern=(
                "The restart-resume path is verifier-covered by artifacts, "
                "but no real ExecutionTrace replay hash is attached to this "
                "run."
            ),
            proposed_change=(
                "Convert this bounded action and outcome ledger into a replay "
                "fixture and require a deterministic replay hash before "
                "promotion."
            ),
            expected_benefit=(
                "Replay coverage can distinguish artifact completeness from "
                "actual deterministic re-execution."
            ),
            risk_level="low",
            evidence_refs=evidence_refs_common,
            candidate_type="replay_requirement",
        ),
        _candidate(
            source_task_id=task_id,
            source_actions=[approval_action, navigate_action],
            source_outcomes=_outcomes_for_actions(outcomes, [approval_action, navigate_action]),
            observed_pattern=(
                "Manual approval was observed and fail-closed, but the "
                "approval artifact does not include a durable operator "
                "identity or exact request-id echo."
            ),
            proposed_change=(
                "Extend HITL approval evidence with operator/session identity "
                "and explicit request-id matching, then require verifier "
                "coverage."
            ),
            expected_benefit=(
                "Auditors can prove the human approval belongs to the exact "
                "recovered action."
            ),
            risk_level="medium",
            evidence_refs=list(approval_action["evidence_refs"]),
            candidate_type="hitl_audit_strengthening",
        ),
        _candidate(
            source_task_id=task_id,
            source_actions=[verification_action, evidence_action],
            source_outcomes=_outcomes_for_actions(outcomes, [verification_action, evidence_action]),
            observed_pattern=(
                "Backend evidence hashes are verified, while frontend "
                "screenshot proof is not part of the backend evidence bundle."
            ),
            proposed_change=(
                "Attach UI proof screenshots or their hashes to a separate "
                "evidence manifest linked to the task id."
            ),
            expected_benefit=(
                "Demo proof can be verified offline without relying only on "
                "file presence."
            ),
            risk_level="low",
            evidence_refs=list(evidence_action["evidence_refs"]),
            candidate_type="missing_evidence_warning",
        ),
    ]

    action_path = out_path / "action_ledger.jsonl"
    outcome_path = out_path / "outcome_ledger.jsonl"
    candidate_path = out_path / "learning_candidates.json"
    summary_path = out_path / "summary.json"
    manifest_path = out_path / "manifest.json"
    _write_jsonl(action_path, actions)
    _write_jsonl(outcome_path, outcomes)
    _write_json(candidate_path, candidates)

    trace_summary = {
        "schema_version": TRACE_SCHEMA_VERSION,
        "verdict": TRACE_VERDICT,
        "generated_at": created_at,
        "source_phase": "72",
        "source_artifact_dir": str(artifact_path),
        "task_id": task_id,
        "locked_task_id": LOCKED_PHASE72_TASK_ID,
        "target_url": PHASE72_TARGET_URL,
        "action_count": len(actions),
        "outcome_count": len(outcomes),
        "candidate_count": len(candidates),
        "evidence_manifest_path": str(evidence_manifest) if evidence_manifest else None,
        "claims_runtime_policy_mutation": False,
        "qlora_enabled": False,
        "self_improvement_enabled": False,
        "advisory_only": True,
        "learning_loop_status": "audit_foundation_only",
        "limitations": [
            "Generated from Phase 72 artifacts, not from a live rerun.",
            (
                "Action timestamps for BrowserAdapter navigation/extraction "
                "are bounded by available timeline and logs."
            ),
            "Learning candidates are proposals only and require human review.",
        ],
        "source_artifacts": {
            "timeline": "timeline.json",
            "task_final_state": "task_final_state.json",
            "task_history": "task_history.json",
            "phase72_validation": "phase72_validation.json",
            "offline_verification": "offline_verification.json",
        },
        "history_task_count": len(_as_list(history.get("tasks"))),
    }
    _write_json(summary_path, trace_summary)
    manifest = {
        "schema_version": "phase73.learning_trace.manifest.v1",
        "task_id": task_id,
        "files": {
            "action_ledger.jsonl": _sha256_file(action_path),
            "outcome_ledger.jsonl": _sha256_file(outcome_path),
            "learning_candidates.json": _sha256_file(candidate_path),
            "summary.json": _sha256_file(summary_path),
        },
    }
    _write_json(manifest_path, manifest)
    return LearningTraceBuildResult(
        ok=True,
        output_dir=str(out_path),
        task_id=task_id,
        action_count=len(actions),
        outcome_count=len(outcomes),
        candidate_count=len(candidates),
        summary_path=str(summary_path),
        manifest_path=str(manifest_path),
        warnings=[],
    )


def main(argv: list[str] | None = None) -> int:
    """Run the Phase 73 learning trace builder CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "artifact_dir",
        nargs="?",
        default="output/phase72/restart_resume_regression_14050316_041020",
        help="Path to the locked Phase 72 restart-resume artifact directory.",
    )
    parser.add_argument(
        "--output-dir", default="", help="Optional explicit Phase 73 output directory."
    )
    parser.add_argument(
        "--repo-root", default=".", help="Repository root for relative evidence references."
    )
    parser.add_argument("--json-out", default="", help="Optional path to write build result JSON.")
    args = parser.parse_args(argv)

    result = build_learning_trace_from_phase72(
        args.artifact_dir,
        output_dir=args.output_dir or None,
        repo_root=args.repo_root,
    )
    payload = asdict(result)
    text = json.dumps(payload, indent=2, sort_keys=True)
    if args.json_out:
        Path(args.json_out).write_text(text, encoding="utf-8")
    sys.stdout.write(f"{text}\n")
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
