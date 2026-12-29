from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_phase6_1_backfill_rollout_attribution_updates_legacy_lines(tmp_path) -> None:
    rollouts = tmp_path / "artifacts" / "rollouts"
    rollouts.mkdir(parents=True, exist_ok=True)
    event_file = rollouts / "policy_patch_test_events.jsonl"
    event_file.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "artifact_id": "policy_patch_test",
                        "reason_code": "rollback_triggered",
                        "segments": ["default"],
                    },
                    ensure_ascii=False,
                ),
            ],
        )
        + "\n",
        encoding="utf-8",
    )

    proc = subprocess.run(
        [
            sys.executable,
            "scripts/learning/backfill_rollout_attribution.py",
            "--repo-root",
            str(tmp_path),
            "--glob",
            "artifacts/rollouts/*_events.jsonl",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    assert payload["updated_files"] == 1
    assert payload["updated_events"] == 1

    line = event_file.read_text(encoding="utf-8").strip()
    record = json.loads(line)
    assert "attribution" in record
    assert record["attribution"]["trigger_metric"] == "rollback_triggered"
