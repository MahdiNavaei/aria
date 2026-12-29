#!/usr/bin/env python3
"""CI gate for deterministic replay hash consistency."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from aria.eval_harness.replay import replay_fixture_file_sync  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Check deterministic replay hashes for Phase7")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--manifest", default="evals/golden/baseline_manifest.json")
    parser.add_argument(
        "--diff-out",
        default="outputs/master_pipeline_evidence/phase7_replay_diff.json",
    )
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    manifest_path = (repo_root / args.manifest).resolve()
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))

    findings: list[dict[str, str]] = []
    for item in payload.get("golden_replays", []):
        if not isinstance(item, dict):
            continue
        scenario_id = str(item.get("scenario_id") or "")
        fixture = str(item.get("trace_fixture") or "")
        expected_hash = str(item.get("expected_replay_hash") or "")
        if not scenario_id or not fixture:
            findings.append(
                {"scenario_id": scenario_id, "status": "invalid_entry", "detail": "missing scenario_id or trace_fixture"},
            )
            continue
        if not expected_hash:
            findings.append(
                {"scenario_id": scenario_id, "status": "missing_expected_hash", "detail": fixture},
            )
            continue
        _, replay_hash = replay_fixture_file_sync(repo_root / fixture)
        matched = replay_hash == expected_hash
        findings.append(
            {
                "scenario_id": scenario_id,
                "status": "matched" if matched else "mismatch",
                "expected_hash": expected_hash,
                "actual_hash": replay_hash,
                "trace_fixture": fixture,
            },
        )

    passed = all(item.get("status") == "matched" for item in findings)
    out_path = (repo_root / args.diff_out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps({"pass": passed, "manifest": str(manifest_path), "findings": findings}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps({"pass": passed, "findings": findings, "diff_out": str(out_path)}, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
