from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_phase2_5_reliability_gate_script_passes() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    script = repo_root / "scripts" / "ci" / "check_phase2_5_reliability_gates.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--repo-root", "."],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    assert payload["pass"] is True
