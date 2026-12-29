"""Offline verifier for Phase 72 restart-resume artifact packs."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from aria.api.restart_resume_regression import (
    PHASE72_DOMAIN,
    PHASE72_TARGET_URL,
    evidence_manifest_path_from_ref,
    scan_forbidden_phase72_signatures,
    validate_phase72_structured_result,
    validate_restart_resume_event_sequence,
    verify_phase72_evidence_manifest,
)


@dataclass(frozen=True)
class ArtifactVerification:
    """Offline verification result for an operator-provided artifact pack."""

    ok: bool
    artifact_dir: str
    task_id: str | None
    evidence_manifest_path: str | None
    checks: dict[str, bool]
    errors: list[str]
    warnings: list[str]


def _load_json(path: Path, errors: list[str]) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        errors.append(f"missing_file:{path.name}")
    except json.JSONDecodeError as exc:
        errors.append(f"invalid_json:{path.name}:{exc}")
    return None


def _as_dict(value: object) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _resolve_manifest_path(
    *,
    repo_root: Path,
    summary: dict[str, Any],
    final_state: dict[str, Any],
) -> Path | None:
    candidate = str(summary.get("evidence_manifest_path") or "").strip()
    if candidate:
        path = Path(candidate)
        return path if path.is_absolute() else repo_root / path

    evidence_ref = final_state.get("evidence_bundle_ref")
    result = final_state.get("result")
    if not isinstance(evidence_ref, dict) and isinstance(result, dict):
        evidence_ref = result.get("evidence_bundle_ref")
    manifest = evidence_manifest_path_from_ref(
        evidence_ref if isinstance(evidence_ref, dict) else None,
    )
    if manifest is None:
        return None
    return manifest if manifest.is_absolute() else repo_root / manifest


def _history_contains_completed(history: dict[str, Any], task_id: str | None) -> bool:
    if not task_id:
        return False
    tasks = history.get("tasks") if isinstance(history.get("tasks"), list) else []
    for task in tasks:
        if not isinstance(task, dict):
            continue
        if str(task.get("task_id") or "") != task_id:
            continue
        return str(task.get("status") or "").strip().lower() == "completed"
    return False


def _scan_artifacts(artifact_dir: Path, manifest_path: Path | None) -> tuple[str, ...]:
    text = ""
    for root in [artifact_dir, manifest_path.parent if manifest_path else None]:
        if root is None or not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path.suffix.lower() in {".json", ".log", ".txt", ".md"}:
                text += "\n" + path.read_text(encoding="utf-8", errors="ignore")
    return scan_forbidden_phase72_signatures(text)


def verify_artifact_dir(
    artifact_dir: str | Path,
    *,
    repo_root: str | Path = ".",
) -> ArtifactVerification:
    """Verify a completed Phase 72 restart-resume artifact directory offline."""
    artifact_path = Path(artifact_dir).resolve()
    repo_path = Path(repo_root).resolve()
    errors: list[str] = []
    warnings: list[str] = []

    summary = _as_dict(_load_json(artifact_path / "summary.json", errors))
    timeline_payload = _load_json(artifact_path / "timeline.json", errors)
    final_state = _as_dict(_load_json(artifact_path / "task_final_state.json", errors))
    history = _as_dict(_load_json(artifact_path / "task_history.json", errors))
    metrics = _as_dict(_load_json(artifact_path / "dashboard_metrics.json", errors))
    task_created = _as_dict(_load_json(artifact_path / "task_created.json", errors))
    approval = _as_dict(_load_json(artifact_path / "hitl_approval_after_resume.json", errors))
    before_hitl = _as_dict(_load_json(artifact_path / "hitl_pending_before_restart.json", errors))
    after_hitl = _as_dict(_load_json(artifact_path / "hitl_pending_after_resume.json", errors))

    task_id = str(summary.get("task_id") or final_state.get("session_id") or "").strip() or None
    status = str(final_state.get("status") or "").strip().lower()
    expected_domain = PHASE72_DOMAIN.lower()
    result = final_state.get("result") if isinstance(final_state.get("result"), dict) else {}
    result_validation = validate_phase72_structured_result(result)
    manifest_path = _resolve_manifest_path(
        repo_root=repo_path,
        summary=summary,
        final_state=final_state,
    )
    evidence_validation = verify_phase72_evidence_manifest(manifest_path)
    timeline_events = []
    if isinstance(timeline_payload, list):
        timeline_events = [
            str(item.get("event") or "")
            for item in timeline_payload
            if isinstance(item, dict)
        ]
    timeline_validation = validate_restart_resume_event_sequence(timeline_events)

    before_context = _as_dict(before_hitl.get("context"))
    after_context = _as_dict(after_hitl.get("context"))
    before_params = _as_dict(before_context.get("parameters"))
    after_params = _as_dict(after_context.get("parameters"))
    safety_findings = _scan_artifacts(artifact_path, manifest_path)

    checks = {
        "artifact_dir_exists": artifact_path.exists(),
        "summary_exists": (artifact_path / "summary.json").exists(),
        "timeline_exists": (artifact_path / "timeline.json").exists(),
        "task_id_exists": bool(task_id),
        "summary_target_ok": str(summary.get("target_url") or "") == PHASE72_TARGET_URL,
        "task_created_domain_ok": str(task_created.get("domain") or "").lower() == expected_domain,
        "final_state_domain_ok": str(final_state.get("domain") or "").lower() == expected_domain,
        "timeline_complete": timeline_validation.ok,
        "task_completed": status == "completed",
        "approval_accepted": str(approval.get("status") or "").strip().lower() == "accepted",
        "before_hitl_target_ok": str(before_params.get("url") or "") == PHASE72_TARGET_URL,
        "after_hitl_target_ok": str(after_params.get("url") or "") == PHASE72_TARGET_URL,
        "after_hitl_capability_ok": str(after_context.get("capability") or "") == "web.navigate",
        "structured_fields_ok": result_validation.ok,
        "evidence_ok": bool(evidence_validation.get("ok")),
        "history_completed": _history_contains_completed(history, task_id),
        "metrics_nonzero": int(metrics.get("tasks_today") or 0) > 0,
        "hitl_metric_nonzero": float(metrics.get("hitl_rate") or 0.0) > 0.0,
        "safety_scan_clean": not safety_findings,
    }

    if not result_validation.ok:
        errors.extend(f"missing_structured_field:{field}" for field in result_validation.missing)
        warnings.extend(result_validation.warnings)
    if not timeline_validation.ok:
        errors.extend(f"timeline_missing:{field}" for field in timeline_validation.missing)
        warnings.extend(timeline_validation.warnings)
    if not checks["evidence_ok"]:
        errors.append(f"evidence_verification_failed:{evidence_validation}")
    if safety_findings:
        errors.extend(f"forbidden_signature:{finding}" for finding in safety_findings)
    for name, passed in checks.items():
        if not passed:
            errors.append(f"check_failed:{name}")

    return ArtifactVerification(
        ok=not errors,
        artifact_dir=str(artifact_path),
        task_id=task_id,
        evidence_manifest_path=str(manifest_path) if manifest_path else None,
        checks=checks,
        errors=errors,
        warnings=warnings,
    )


def main(argv: list[str] | None = None) -> int:
    """Run the offline artifact verifier CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact_dir", help="Path to output/phase72/restart_resume_regression_*")
    parser.add_argument(
        "--repo-root",
        default=".",
        help="Repository root for relative evidence paths",
    )
    parser.add_argument("--json-out", default="", help="Optional path to write verification JSON")
    args = parser.parse_args(argv)

    result = verify_artifact_dir(args.artifact_dir, repo_root=args.repo_root)
    payload = asdict(result)
    text = json.dumps(payload, indent=2, sort_keys=True)
    if args.json_out:
        Path(args.json_out).write_text(text, encoding="utf-8")
    sys.stdout.write(f"{text}\n")
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
