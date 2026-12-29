#!/usr/bin/env python3
"""Summarize DLQ fingerprints and reason codes for triage."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


def _load_records(path: Path) -> list[dict[str, Any]]:
    if path.is_dir():
        records: list[dict[str, Any]] = []
        for item in sorted(path.glob("*.json")):
            records.extend(_load_records(item))
        return records
    content = path.read_text(encoding="utf-8").strip()
    if not content:
        return []
    if content.startswith("["):
        raw = json.loads(content)
        return [row for row in raw if isinstance(row, dict)]
    # jsonl
    rows: list[dict[str, Any]] = []
    for line in content.splitlines():
        line = line.strip()
        if not line:
            continue
        payload = json.loads(line)
        if isinstance(payload, dict):
            rows.append(payload)
    return rows


def _extract_dlq_fields(record: dict[str, Any]) -> tuple[str, str, str]:
    payload = record.get("payload") if isinstance(record.get("payload"), dict) else record
    failure = payload.get("failure") if isinstance(payload.get("failure"), dict) else {}
    metadata = record.get("metadata") if isinstance(record.get("metadata"), dict) else {}
    fingerprint = str(
        failure.get("error_fingerprint")
        or metadata.get("dlq_fingerprint")
        or "unknown",
    )
    reason_code = str(
        failure.get("reason_code")
        or metadata.get("dlq_reason_code")
        or "unknown_error",
    )
    failure_class = str(
        failure.get("failure_class")
        or metadata.get("dlq_failure_class")
        or "UNKNOWN",
    )
    return fingerprint, reason_code, failure_class


def main() -> int:
    parser = argparse.ArgumentParser(description="DLQ fingerprint triage summary")
    parser.add_argument("--input", required=True, type=Path, help="DLQ JSON/JSONL file or directory")
    parser.add_argument("--top", type=int, default=20, help="Top fingerprint count")
    parser.add_argument("--out", type=Path, help="Optional output JSON path")
    args = parser.parse_args()

    if not args.input.exists():
        print(json.dumps({"pass": False, "error": f"input_not_found:{args.input}"}, indent=2))
        return 1

    records = _load_records(args.input)
    grouped: dict[tuple[str, str, str], dict[str, Any]] = defaultdict(lambda: {"count": 0, "sample_event_id": None})
    for record in records:
        fingerprint, reason_code, failure_class = _extract_dlq_fields(record)
        key = (fingerprint, reason_code, failure_class)
        grouped[key]["count"] += 1
        grouped[key]["sample_event_id"] = grouped[key]["sample_event_id"] or record.get("event_id")

    rows = [
        {
            "fingerprint": key[0],
            "reason_code": key[1],
            "failure_class": key[2],
            "count": value["count"],
            "sample_event_id": value["sample_event_id"],
        }
        for key, value in grouped.items()
    ]
    rows.sort(key=lambda item: (-int(item["count"]), item["fingerprint"]))
    summary = {
        "pass": True,
        "records": len(records),
        "groups": len(rows),
        "top": rows[: max(1, int(args.top))],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

