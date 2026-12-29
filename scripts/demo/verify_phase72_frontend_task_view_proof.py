"""Offline verifier for Phase 72.8 frontend task-view proof packs."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

LOCKED_TASK_ID = "eb9cd3c8-ab49-4dfb-acbd-4172664196a5"
LOCKED_RUN_ROOT_FRAGMENT = "output/phase72/restart_resume_regression_14050316_041020"
FRONTEND_TASK_VIEW_URL = f"http://127.0.0.1:5173/tasks/{LOCKED_TASK_ID}"
FORBIDDEN_TRUE_CLAIMS = (
    "claims_new_task_execution",
    "claims_hitl_approval",
    "claims_restart_resume_execution",
)
FORBIDDEN_TEXT = (
    "new live restart-resume execution passed",
    "approved hitl",
    "hitl approved by this proof",
    "created new task",
    "called /resume",
    "called /hitl",
)


@dataclass(frozen=True)
class FrontendProofVerification:
    """Offline verification result for a Phase 72.8 frontend proof pack."""

    ok: bool
    proof_dir: str
    task_id: str | None
    checks: dict[str, bool]
    errors: list[str]
    warnings: list[str]


def _load_json(path: Path, errors: list[str]) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        errors.append(f"missing_file:{path.name}")
    except json.JSONDecodeError as exc:
        errors.append(f"invalid_json:{path.name}:{exc}")
    return None


def _as_dict(value: object) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _norm_path_text(value: object) -> str:
    return str(value or "").replace("\\", "/")


def _text_claims_forbidden(proof_dir: Path) -> list[str]:
    text = ""
    for path in proof_dir.glob("*"):
        if path.is_file() and path.suffix.lower() in {".json", ".md", ".txt", ".log"}:
            text += "\n" + path.read_text(encoding="utf-8", errors="ignore").lower()
    return [needle for needle in FORBIDDEN_TEXT if needle in text]


def _has_screenshot_or_manual_placeholder(proof_dir: Path, manifest: dict[str, Any]) -> bool:
    screenshot_names = {"task_view_after_reload.png", "dashboard_metrics.png"}
    if any((proof_dir / name).exists() for name in screenshot_names):
        return True
    files = manifest.get("files") if isinstance(manifest.get("files"), list) else []
    return "manual_screenshot_checklist.md" in {str(item) for item in files} and (
        proof_dir / "manual_screenshot_checklist.md"
    ).exists()


def verify_frontend_proof_dir(proof_dir: str | Path) -> FrontendProofVerification:
    """Verify a Phase 72.8 frontend-only proof directory offline."""
    proof_path = Path(proof_dir).resolve()
    errors: list[str] = []
    warnings: list[str] = []

    metadata = _as_dict(_load_json(proof_path / "proof_metadata.json", errors))
    task_state = _as_dict(_load_json(proof_path / "task_state_snapshot.json", errors))
    metrics = _as_dict(_load_json(proof_path / "dashboard_metrics_snapshot.json", errors))
    manifest = _as_dict(_load_json(proof_path / "artifact_manifest.json", errors))

    task_id = str(metadata.get("locked_task_id") or "").strip() or None
    task_status = str(task_state.get("status") or "").strip().lower()
    run_root = _norm_path_text(metadata.get("locked_run_root"))
    task_view_url = str(metadata.get("task_view_url") or "").strip()
    manifest_task_view_url = str(manifest.get("task_view_url") or "").strip()
    forbidden_claims = [name for name in FORBIDDEN_TRUE_CLAIMS if metadata.get(name) is True]
    forbidden_text = _text_claims_forbidden(proof_path) if proof_path.exists() else []

    checks = {
        "proof_dir_exists": proof_path.exists(),
        "metadata_exists": (proof_path / "proof_metadata.json").exists(),
        "manifest_exists": (proof_path / "artifact_manifest.json").exists(),
        "task_state_exists": (proof_path / "task_state_snapshot.json").exists(),
        "metrics_exists": (proof_path / "dashboard_metrics_snapshot.json").exists(),
        "task_id_ok": task_id == LOCKED_TASK_ID,
        "run_root_ok": LOCKED_RUN_ROOT_FRAGMENT in run_root,
        "frontend_task_view_url_ok": task_view_url == FRONTEND_TASK_VIEW_URL,
        "manifest_task_view_url_ok": manifest_task_view_url == FRONTEND_TASK_VIEW_URL,
        "completed_task_snapshot": task_status == "completed",
        "metrics_present": bool(metrics),
        "screenshot_or_manual_placeholder": _has_screenshot_or_manual_placeholder(
            proof_path,
            manifest,
        ),
        "no_forbidden_boolean_claims": not forbidden_claims,
        "no_forbidden_text_claims": not forbidden_text,
    }

    if forbidden_claims:
        errors.extend(f"forbidden_claim_true:{name}" for name in forbidden_claims)
    if forbidden_text:
        errors.extend(f"forbidden_text_claim:{item}" for item in forbidden_text)
    for name, passed in checks.items():
        if not passed:
            errors.append(f"check_failed:{name}")

    if not (proof_path / "task_view_after_reload.png").exists():
        warnings.append("manual_screenshot_missing:task_view_after_reload.png")
    if not (proof_path / "dashboard_metrics.png").exists():
        warnings.append("manual_screenshot_missing:dashboard_metrics.png")

    return FrontendProofVerification(
        ok=not errors,
        proof_dir=str(proof_path),
        task_id=task_id,
        checks=checks,
        errors=errors,
        warnings=warnings,
    )


def main(argv: list[str] | None = None) -> int:
    """Run the offline frontend-proof verifier CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proof_dir", help="Path to output/phase72/frontend_task_view_proof_*")
    parser.add_argument("--json-out", default="", help="Optional path to write verification JSON")
    args = parser.parse_args(argv)

    result = verify_frontend_proof_dir(args.proof_dir)
    payload = asdict(result)
    text = json.dumps(payload, indent=2, sort_keys=True)
    if args.json_out:
        Path(args.json_out).write_text(text, encoding="utf-8")
    sys.stdout.write(f"{text}\n")
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
