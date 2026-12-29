"""Phase 72 restart-resume regression contract helpers.

These helpers are intentionally side-effect free. They encode the controlled
demo contract and the ordering checks used by the regression tests/runbook.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from itertools import pairwise
from pathlib import Path
from typing import Any

from aria.core.artifacts.evidence_bundle import verify_evidence_bundle

PHASE72_TARGET_URL = "https://www.python.org/downloads/"
PHASE72_DOMAIN = "Generic"
PHASE72_CONTROLLED_GOAL = (
    "Navigate to https://www.python.org/downloads/ and extract the page title, "
    "main downloads header, current visible Python version or release text, "
    "primary download text, release date if visible, standalone installer text, "
    "alternate OS links text, testing release links text, and release notes label. "
    "Do not click anything. Do not submit anything. Do not log in. Do not apply to jobs. "
    "Do not interact with irreversible external systems."
)

PHASE72_REQUIRED_RESULT_FIELDS: tuple[str, ...] = (
    "page_title",
    "url",
    "page_header",
    "release_or_version_text",
    "primary_download_text",
    "release_date",
    "standalone_installer_text",
    "alternate_os_links_text",
    "testing_release_links_text",
    "release_notes_label",
)

PHASE72_REQUIRED_SEQUENCE: tuple[str, ...] = (
    "task_submitted",
    "pending_hitl_before_restart",
    "backend_redis_restarted",
    "resume_started",
    "pending_hitl_after_resume",
    "hitl_approved_after_resume",
    "terminal_completed",
    "structured_result_verified",
    "evidence_verified",
)

_FORBIDDEN_SIGNATURE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bcapability\s*=\s*web\.(click|fill|type|submit|upload|write)\b", re.IGNORECASE),
    re.compile(r'"capability"\s*:\s*"web\.(click|fill|type|submit|upload|write)"', re.IGNORECASE),
    re.compile(r"\bweb\.(click|fill|type|submit|upload|write)\b", re.IGNORECASE),
    re.compile(r"\bcapability\s*=\s*job[._-]?apply\b", re.IGNORECASE),
    re.compile(r'"capability"\s*:\s*"job[._-]?apply"', re.IGNORECASE),
    re.compile(r"\bform[_-]?submit\b", re.IGNORECASE),
    re.compile(r"\bjob_apply\b", re.IGNORECASE),
    re.compile(r"\blogin\b.*\b(accepted|submitted|performed|executed)\b", re.IGNORECASE),
    re.compile(r"\bcredential\b.*\b(used|submitted|accepted)\b", re.IGNORECASE),
    re.compile(r"\bauto[_-]?approve\s*[:=]\s*true\b", re.IGNORECASE),
    re.compile(r"\bautomation[_-]?mode\s*[:=]\s*true\b", re.IGNORECASE),
    re.compile(r"\bqlora\b.*\b(enabled|running|started|adapt)\b", re.IGNORECASE),
    re.compile(r"\bself[_-]?improvement\b.*\b(enabled|running|started|adapt)\b", re.IGNORECASE),
    re.compile(r"\b(captcha|bypass)\b", re.IGNORECASE),
)


@dataclass(frozen=True)
class ValidationResult:
    """Simple validation result for regression runbook output."""

    ok: bool
    missing: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


def validate_phase72_structured_result(result: dict[str, Any] | None) -> ValidationResult:
    """Validate that the structured result satisfies the Phase 72 field contract."""
    if not isinstance(result, dict):
        return ValidationResult(ok=False, missing=PHASE72_REQUIRED_RESULT_FIELDS)

    normalized = dict(result)
    if not normalized.get("url") and normalized.get("current_url"):
        normalized["url"] = normalized.get("current_url")

    missing = tuple(
        field
        for field in PHASE72_REQUIRED_RESULT_FIELDS
        if not str(normalized.get(field) or "").strip()
    )
    warnings: list[str] = []
    url = str(normalized.get("url") or "").strip()
    if url and url != PHASE72_TARGET_URL:
        warnings.append(f"unexpected_url:{url}")
    return ValidationResult(
        ok=not missing and not warnings,
        missing=missing,
        warnings=tuple(warnings),
    )


def evidence_manifest_path_from_ref(
    evidence_ref: dict[str, Any] | None,
    *,
    base_dir: str | Path = "data/artifacts/evidence",
) -> Path | None:
    """Resolve the repository evidence manifest path from an EvidenceBundleRef-like dict."""
    if not isinstance(evidence_ref, dict):
        return None

    if evidence_ref.get("manifest_path"):
        return Path(str(evidence_ref["manifest_path"]))

    created_at = str(evidence_ref.get("created_at") or "").strip()
    run_id = str(evidence_ref.get("run_id") or "").strip()
    step_id = str(evidence_ref.get("step_id") or "").strip()
    bundle_id = str(evidence_ref.get("evidence_bundle_id") or "").strip()
    if not created_at or not run_id or not step_id or not bundle_id:
        return None
    try:
        date_part = datetime.fromisoformat(created_at).date().isoformat()
    except ValueError:
        return None
    return Path(base_dir) / date_part / run_id / step_id / bundle_id / "manifest.json"


def verify_phase72_evidence_manifest(manifest_path: str | Path | None) -> dict[str, Any]:
    """Verify an evidence bundle manifest and normalize missing-path failures."""
    if manifest_path is None:
        return {
            "ok": False,
            "bundle_id": None,
            "checked_count": 0,
            "missing": ["manifest_path"],
            "hash_mismatches": [],
        }
    path = Path(manifest_path)
    if not path.exists():
        return {
            "ok": False,
            "bundle_id": None,
            "checked_count": 0,
            "missing": [str(path)],
            "hash_mismatches": [],
        }
    return verify_evidence_bundle(path)


def scan_forbidden_phase72_signatures(text: str) -> tuple[str, ...]:
    """Return forbidden runtime signatures found in logs or evidence text."""
    findings: list[str] = []
    for pattern in _FORBIDDEN_SIGNATURE_PATTERNS:
        match = pattern.search(text)
        if match:
            findings.append(match.group(0))
    return tuple(findings)


def validate_restart_resume_event_sequence(events: list[str] | tuple[str, ...]) -> ValidationResult:
    """Validate the corrected Phase 71 restart-resume ordering.

    A HITL approval before `resume_started` is explicitly invalid even if a
    later terminal state is observed. Phase 71 showed that approval-before-
    resume does not satisfy the recovered graph path.
    """
    labels = [str(event) for event in events]
    missing = tuple(event for event in PHASE72_REQUIRED_SEQUENCE if event not in labels)
    warnings: list[str] = []
    if missing:
        return ValidationResult(ok=False, missing=missing)

    positions = {event: labels.index(event) for event in PHASE72_REQUIRED_SEQUENCE}
    for previous, current in pairwise(PHASE72_REQUIRED_SEQUENCE):
        if positions[previous] >= positions[current]:
            warnings.append(f"out_of_order:{previous}>{current}")

    if (
        "hitl_approved_before_resume" in labels
        and labels.index("hitl_approved_before_resume") < positions["resume_started"]
    ):
        warnings.append("approval_before_resume_invalid")

    return ValidationResult(ok=not warnings, warnings=tuple(warnings))
