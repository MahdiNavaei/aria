from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.e2e
def test_phase5_ci_gate_simulation(skip_if_not_e2e) -> None:  # noqa: ARG001
    repo_root = Path(__file__).resolve().parents[2]
    script = repo_root / "scripts" / "ci" / "check_phase5_tooling_gates.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--repo-root", ".", "--allow-missing-signing-config"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    payload = json.loads(proc.stdout)
    scorecard = next(c for c in payload["checks"] if c["name"] == "openssf_scorecard")
    assert all(c["returncode"] == 0 for c in payload["checks"] if c["name"] != "openssf_scorecard")
    assert (proc.returncode == 0) is (scorecard["returncode"] == 0)
    assert payload["pass"] is scorecard["payload"]["pass"]
    assert payload["failed_checks"] == (
        [] if scorecard["returncode"] == 0 else ["openssf_scorecard"]
    )
