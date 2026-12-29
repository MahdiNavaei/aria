#!/usr/bin/env python3
"""Validate execution artifacts before release promotion."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

REQUIRED_KEYS = {"trace_id", "domain", "steps", "started_at"}
VALID_FINAL_OUTCOMES = {
    "success",
    "failed",
    "skipped",
    "timeout",
    "blocked_by_policy",
    "blocked_by_safety",
    "requires_human",
    None,
}


def _echo(message: str) -> None:
    sys.stdout.write(f"{message}\n")


def _artifact_dir() -> Path:
    override = os.getenv("ARIA_TRACE_ARTIFACTS_PATH")
    if override:
        return Path(override)
    return Path("data/artifacts/traces")


def _validate_trace_content(path: Path, payload: dict[str, Any]) -> list[str]:
    errors: list[str] = []

    missing = REQUIRED_KEYS - payload.keys()
    if missing:
        errors.append(f"{path}: missing required keys: {sorted(missing)}")

    trace_id = payload.get("trace_id")
    if not isinstance(trace_id, str) or not trace_id.strip():
        errors.append(f"{path}: trace_id must be a non-empty string")

    steps = payload.get("steps")
    if not isinstance(steps, list):
        errors.append(f"{path}: steps must be a list")
    else:
        for idx, step in enumerate(steps):
            if not isinstance(step, dict):
                errors.append(f"{path}: steps[{idx}] must be an object")
                continue
            if "input" not in step or "output" not in step:
                errors.append(f"{path}: steps[{idx}] must include input/output")

    final_outcome = payload.get("final_outcome")
    if final_outcome not in VALID_FINAL_OUTCOMES:
        errors.append(f"{path}: invalid final_outcome '{final_outcome}'")

    return errors


def main() -> int:
    """Validate trace artifact files and return process status."""
    artifact_dir = _artifact_dir()
    if not artifact_dir.exists():
        _echo(f"[ci] artifact directory not found: {artifact_dir} (skipping)")
        return 0

    files = sorted(artifact_dir.rglob("trace__*.json"))
    if not files:
        _echo(f"[ci] no trace artifacts found under {artifact_dir} (skipping)")
        return 0

    all_errors: list[str] = []
    for file_path in files:
        try:
            payload = json.loads(file_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            all_errors.append(f"{file_path}: invalid JSON ({exc})")
            continue

        all_errors.extend(_validate_trace_content(file_path, payload))

    if all_errors:
        _echo("[ci] artifact validation failed:")
        for error in all_errors:
            _echo(f"  - {error}")
        return 1

    _echo(f"[ci] artifact validation passed ({len(files)} trace files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
