#!/usr/bin/env python3
"""Phase9 canary and flag-attribution readiness gate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml


REQUIRED_FLAG_NAMES = {
    "PHASE9_GOLDEN_PATH_ENABLED",
    "PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION",
    "PHASE9_KILL_SWITCH_DISABLE_TEACHER_JUDGE",
    "PHASE9_KILL_SWITCH_DISABLE_LEARNING_APPLY",
    "PHASE9_KILL_SWITCH_FORCE_SAFE_MODE_CONFIRM",
    "PHASE9_KILL_SWITCH_QUARANTINE_NEW_RUNS",
}


def _read_yaml(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(payload, dict):
        msg = f"Expected object YAML in {path}"
        raise ValueError(msg)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Phase9 canary/flag readiness")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--out", default="evidence/phase9/canary_flags_result.json")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    errors: list[str] = []
    checks: list[dict[str, Any]] = []

    flags_path = repo_root / "feature_flags/phase9_flags.yml"
    canary_doc = repo_root / "Docs/ops/phase9_canary_rollout.md"
    rollback_doc = repo_root / "Docs/ops/phase9_rollback_triggers.md"
    telemetry_doc = repo_root / "Docs/product/golden_path_telemetry.md"

    for required in [flags_path, canary_doc, rollback_doc, telemetry_doc]:
        if not required.exists():
            errors.append(f"missing_required_file:{required.relative_to(repo_root)}")

    if flags_path.exists():
        payload = _read_yaml(flags_path)
        flag_rows = payload.get("flags")
        names = {
            str(item.get("name"))
            for item in flag_rows
            if isinstance(flag_rows, list) and isinstance(item, dict)
        }
        missing_names = sorted(REQUIRED_FLAG_NAMES - names)
        checks.append(
            {
                "name": "required_phase9_flags",
                "pass": len(missing_names) == 0,
                "missing": missing_names,
            },
        )
        if missing_names:
            errors.extend(f"missing_phase9_flag:{item}" for item in missing_names)

        has_flag_set_version = bool(str(payload.get("flag_set_version") or "").strip())
        checks.append({"name": "flag_set_version", "pass": has_flag_set_version})
        if not has_flag_set_version:
            errors.append("missing_flag_set_version")

    if canary_doc.exists():
        text = canary_doc.read_text(encoding="utf-8")
        required_tokens = ["1% -> 5% -> 25% -> 50% -> 100%", "rollout_cohort", "flag_set_version", "journey_id"]
        missing_tokens = [token for token in required_tokens if token not in text]
        checks.append(
            {
                "name": "canary_doc_tokens",
                "pass": len(missing_tokens) == 0,
                "missing_tokens": missing_tokens,
            },
        )
        if missing_tokens:
            errors.extend(f"canary_doc_missing_token:{item}" for item in missing_tokens)

    if telemetry_doc.exists():
        text = telemetry_doc.read_text(encoding="utf-8")
        required_tokens = ["journey_id", "rollout_cohort", "flag_set_version"]
        missing_tokens = [token for token in required_tokens if token not in text]
        checks.append(
            {
                "name": "telemetry_attribution_tokens",
                "pass": len(missing_tokens) == 0,
                "missing_tokens": missing_tokens,
            },
        )
        if missing_tokens:
            errors.extend(f"telemetry_doc_missing_token:{item}" for item in missing_tokens)

    final = {"pass": len(errors) == 0, "errors": errors, "checks": checks}
    print(json.dumps(final, ensure_ascii=False, indent=2))
    out_path = (repo_root / args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if final["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
