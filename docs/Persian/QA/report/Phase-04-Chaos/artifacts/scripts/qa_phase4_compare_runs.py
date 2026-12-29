#!/usr/bin/env python3
"""Compare Phase-04 run-1 vs run-2 deterministic fingerprints."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare Phase-04 run fingerprints")
    parser.add_argument("--repo-root", default=".", help="Repository root")
    parser.add_argument("--phase-dir", default="Docs/Persian/QA/report/Phase-04-Chaos", help="Phase-04 directory")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo_root = Path(args.repo_root).resolve()
    phase_dir = (repo_root / args.phase_dir).resolve()
    run1 = phase_dir / "artifacts/run-1/fingerprints/index.json"
    run2 = phase_dir / "artifacts/run-2/fingerprints/index.json"

    if not run1.exists() or not run2.exists():
        missing = [str(path.as_posix()) for path in (run1, run2) if not path.exists()]
        _write_json(
            phase_dir / "artifacts/diffs/phase04_determinism_diff.json",
            {"generated_at": _now_iso(), "error": "missing_index", "missing": missing, "overall_match": False},
        )
        return 1

    a = _load_json(run1)
    b = _load_json(run2)
    map_a = {str(item["run_id"]): str(item["fingerprint_hash"]) for item in a.get("records", [])}
    map_b = {str(item["run_id"]): str(item["fingerprint_hash"]) for item in b.get("records", [])}
    run_ids = sorted(set(map_a) | set(map_b))
    mismatches: list[dict[str, Any]] = []
    for run_id in run_ids:
        left = map_a.get(run_id)
        right = map_b.get(run_id)
        if left != right:
            mismatches.append({"run_id": run_id, "run_1_hash": left, "run_2_hash": right})

    suite_hash_match = str(a.get("suite_hash") or "") == str(b.get("suite_hash") or "")
    payload = {
        "generated_at": _now_iso(),
        "run_1_suite_hash": a.get("suite_hash"),
        "run_2_suite_hash": b.get("suite_hash"),
        "suite_hash_match": suite_hash_match,
        "run_count_1": len(map_a),
        "run_count_2": len(map_b),
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
        "overall_match": suite_hash_match and len(mismatches) == 0,
    }
    _write_json(phase_dir / "artifacts/diffs/phase04_determinism_diff.json", payload)
    return 0 if payload["overall_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
