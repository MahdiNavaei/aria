#!/usr/bin/env python3
"""Generate Phase2.5 reliability evidence manifest."""

from __future__ import annotations

import argparse
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


REQUIRED_TESTS = [
    "tests/unit/core/reliability/test_effect_ledger.py",
    "tests/unit/core/reliability/test_idempotency.py",
    "tests/unit/core/reliability/test_retry_policy.py",
    "tests/unit/core/reliability/test_circuit_bulkhead.py",
    "tests/unit/core/reliability/test_backpressure.py",
    "tests/unit/core/reliability/test_dlq_router.py",
    "tests/unit/core/reliability/test_otel_messaging.py",
    "tests/unit/core/reliability/test_retry_budget_and_quarantine.py",
    "tests/unit/events/test_envelope_operation_id_enforcement.py",
    "tests/unit/scripts/test_replay_cli.py",
    "tests/unit/scripts/test_replay_cli_modes.py",
    "tests/unit/scripts/test_dlq_stats.py",
    "tests/unit/scripts/test_phase2_5_reliability_gates.py",
    "tests/integration/test_slice_brain_kafka_worker_redis_idempotent.py",
    "tests/integration/test_slice_dlq_replay_no_double_effect.py",
    "tests/integration/test_slice_backpressure_pause_resume.py",
    "tests/integration/test_dlq_poison_pill_routes_and_triage_groups.py",
    "tests/integration/test_replay_dry_run_then_apply_no_double_effect.py",
    "tests/integration/test_kafka_trace_context_policy.py",
    "tests/integration/test_reliability_chaos_lite_tool_adapter.py",
    "tests/integration/test_kafka_consumer_rebalance_duplicate_effect_dedupe.py",
]


def _git_sha(repo_root: Path) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return "unknown"
    return proc.stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate reliability evidence manifest")
    parser.add_argument("--repo-root", default=".", help="Repository root")
    parser.add_argument("--out", required=True, help="Output JSON path")
    parser.add_argument("--dlq-stats-sample", default="", help="Optional path to dlq_stats output sample")
    parser.add_argument("--replay-dry-run-sample", default="", help="Optional path to replay dry-run output sample")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    out_path = Path(args.out)
    missing_tests = [path for path in REQUIRED_TESTS if not (repo_root / path).exists()]

    payload: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "git_sha": _git_sha(repo_root),
        "required_tests": REQUIRED_TESTS,
        "missing_tests": missing_tests,
        "dlq_stats_sample": args.dlq_stats_sample or None,
        "replay_dry_run_sample": args.replay_dry_run_sample or None,
        "pass": not missing_tests,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
