#!/usr/bin/env python3
"""Backfill canonical rollout attribution blocks for legacy learning events."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def _normalize_attribution(
    *,
    attribution: dict[str, Any] | None,
    reason_code: str,
    segments: list[str],
) -> dict[str, Any]:
    raw = dict(attribution or {})
    raw_slice = raw.get("slice")
    if isinstance(raw_slice, dict):
        slice_payload = raw_slice
    else:
        slice_payload = {}
    raw_window = raw.get("comparison_window")
    if isinstance(raw_window, dict):
        comparison_window = raw_window
    else:
        comparison_window = {}
    run_ids = raw.get("contributing_run_ids")
    if isinstance(run_ids, list):
        normalized_run_ids = [str(item) for item in run_ids if str(item).strip()]
    else:
        normalized_run_ids = []
    return {
        "slice": {
            "tool": str(slice_payload.get("tool") or "unknown"),
            "domain": str(slice_payload.get("domain") or "unknown"),
            "tenant": str(slice_payload.get("tenant") or "default"),
            "segment": str(slice_payload.get("segment") or (segments[0] if segments else "default")),
        },
        "trigger_metric": str(raw.get("trigger_metric") or reason_code),
        "comparison_window": {
            "label": str(comparison_window.get("label") or "unspecified"),
            "start": str(comparison_window.get("start") or ""),
            "end": str(comparison_window.get("end") or ""),
        },
        "contributing_run_ids": normalized_run_ids,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Backfill rollout attribution for legacy event files")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--glob", default="artifacts/rollouts/*_events.jsonl")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    files = sorted(repo_root.glob(args.glob))
    updated_files = 0
    updated_events = 0
    invalid_lines: list[dict[str, Any]] = []

    for path in files:
        lines = path.read_text(encoding="utf-8").splitlines()
        rewritten = False
        rewritten_lines: list[str] = []
        for line_no, line in enumerate(lines, start=1):
            if not line.strip():
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                invalid_lines.append({"file": str(path), "line": line_no})
                rewritten_lines.append(line)
                continue
            reason_code = str(payload.get("reason_code") or "")
            segments = payload.get("segments")
            segment_list = [str(item) for item in segments] if isinstance(segments, list) else []
            normalized = _normalize_attribution(
                attribution=payload.get("attribution") if isinstance(payload.get("attribution"), dict) else None,
                reason_code=reason_code,
                segments=segment_list,
            )
            if payload.get("attribution") != normalized:
                payload["attribution"] = normalized
                rewritten = True
                updated_events += 1
            rewritten_lines.append(json.dumps(payload, ensure_ascii=False, sort_keys=True))
        if rewritten:
            updated_files += 1
            if not args.dry_run:
                path.write_text("\n".join(rewritten_lines) + "\n", encoding="utf-8")

    result = {
        "pass": len(invalid_lines) == 0,
        "dry_run": args.dry_run,
        "glob": args.glob,
        "scanned_files": len(files),
        "updated_files": updated_files,
        "updated_events": updated_events,
        "invalid_lines": invalid_lines,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
