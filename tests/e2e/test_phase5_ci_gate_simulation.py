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
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    assert payload["pass"] is True
