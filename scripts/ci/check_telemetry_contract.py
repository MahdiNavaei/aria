#!/usr/bin/env python3
"""Validate Phase8 telemetry contract presence and key instrumentation anchors."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


REQUIRED_DOC = Path("docs/observability/telemetry-contract.md")
REQUIRED_SOURCE_PATHS = [
    Path("src/aria/core/events/envelope_contract.py"),
    Path("src/aria/adapters/kafka/event_bus.py"),
    Path("src/aria/adapters/kafka/consumer.py"),
    Path("src/aria/core/reliability/metrics.py"),
    Path("src/aria/core/teacher_judge/pipeline.py"),
]
REQUIRED_METRIC_TOKENS = [
    "aria_reliability_retry_stream_routed_total",
    "aria_reliability_ordered_retry_barrier_events_total",
    "aria_reliability_quarantine_events_total",
    "aria_teacher_judge_calls_total",
    "aria_gen_ai_client_operation_duration_seconds",
    "aria_gen_ai_client_token_usage_total",
]
REQUIRED_LOG_CORRELATION_TOKENS = [
    "trace_id",
    "run_id",
    "step_id",
    "event_id",
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Phase8 telemetry contract")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument(
        "--out",
        default="observability/evidence/phase8/telemetry_contract_check.json",
    )
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    errors: list[str] = []
    checks: dict[str, object] = {}

    doc_path = repo_root / REQUIRED_DOC
    checks["telemetry_contract_doc"] = str(doc_path)
    if not doc_path.exists():
        errors.append(f"missing_doc:{REQUIRED_DOC}")

    source_digests: dict[str, str] = {}
    combined_source_text = ""
    for rel in REQUIRED_SOURCE_PATHS:
        path = repo_root / rel
        if not path.exists():
            errors.append(f"missing_source:{rel}")
            continue
        text = path.read_text(encoding="utf-8")
        combined_source_text += "\n" + text
        source_digests[str(rel)] = _sha256(path)
    checks["source_digests"] = source_digests

    for token in REQUIRED_METRIC_TOKENS:
        if token not in combined_source_text:
            errors.append(f"missing_metric_token:{token}")

    doc_text = doc_path.read_text(encoding="utf-8") if doc_path.exists() else ""
    for field in REQUIRED_LOG_CORRELATION_TOKENS:
        if field not in doc_text:
            errors.append(f"missing_log_field_in_doc:{field}")

    payload = {
        "pass": len(errors) == 0,
        "repo_root": str(repo_root),
        "checks": checks,
        "errors": errors,
    }

    out_path = (repo_root / args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
