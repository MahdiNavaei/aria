#!/usr/bin/env python3
"""Generate deterministic replay hashes for Phase 7 baseline manifest."""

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
    parser = argparse.ArgumentParser(description="Generate Phase7 baseline replay hashes")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--manifest", default="evals/golden/baseline_manifest.json")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    manifest_path = (repo_root / args.manifest).resolve()
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))

    updates = 0
    for item in payload.get("golden_replays", []):
        if not isinstance(item, dict):
            continue
        fixture = str(item.get("trace_fixture") or "")
        if not fixture:
            continue
        _, replay_hash = replay_fixture_file_sync(repo_root / fixture)
        item["expected_replay_hash"] = replay_hash
        updates += 1

    manifest_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    result = {
        "pass": True,
        "manifest": str(manifest_path),
        "updated_items": updates,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
