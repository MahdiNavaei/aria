from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.mark.integration
def test_phase6_1_threshold_tuning_produces_patch_and_evidence(tmp_path) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    events_dir = tmp_path / "artifacts" / "rollouts"
    events_dir.mkdir(parents=True, exist_ok=True)
    event = {
        "at": datetime.now(UTC).isoformat(),
        "metrics_snapshot": {
            "error_rate": 0.19,
            "regret_rate": 0.13,
            "safety_incident_rate": 0.07,
            "latency_increase_ratio": 0.33,
            "cost_increase_ratio": 0.29,
        },
    }
    (events_dir / "phase6_1_events.jsonl").write_text(json.dumps(event) + "\n", encoding="utf-8")

    out_json = "outputs/phase6_1_threshold_proposal_test.json"
    out_patch = "outputs/phase6_1_threshold_patch_test.yaml"
    proc = subprocess.run(
        [
            sys.executable,
            "scripts/learning/propose_learning_thresholds.py",
            "--repo-root",
            str(tmp_path),
            "--events-glob",
            "artifacts/rollouts/*_events.jsonl",
            "--lookback-days",
            "14",
            "--out-json",
            out_json,
            "--out-patch",
            out_patch,
        ],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["pass"] is True
    assert payload["auto_applied"] is False
    assert (tmp_path / out_json).exists()
    assert (tmp_path / out_patch).exists()
