from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


def _run_script(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    repo_root = Path(__file__).resolve().parents[3]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(repo_root / "src")
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=repo_root,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )


@pytest.mark.integration
def test_phase02_consistency_triplets_status_match(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    out_root = tmp_path / "phase02"
    script = repo_root / "scripts/qa_phase2_collect_artifacts.py"
    phase1_fingerprints = (
        repo_root / "docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints"
    )

    _run_script(
        script,
        "--repo-root",
        str(repo_root),
        "--out-root",
        str(out_root),
        "--phase1-fingerprints-dir",
        str(phase1_fingerprints),
    )

    index_path = out_root / "consistency/diffs/index.json"
    data = json.loads(index_path.read_text(encoding="utf-8"))
    assert data["scenario_count"] >= 5
    assert data["overall_pass"] is True
    assert all(bool(item["status_match"]) for item in data["scenarios"])

    respond_only = next(
        item for item in data["scenarios"] if item["scenario"] == "respond_only_success"
    )
    assert respond_only["db_status"] == "completed"
    assert respond_only["ws_status"] == "completed"
