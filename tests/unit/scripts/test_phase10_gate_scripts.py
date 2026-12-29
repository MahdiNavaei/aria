from __future__ import annotations

import json
import subprocess
import sys


def test_phase10_gate_script_smoke_passes() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            "scripts/ci/check_phase10_load_soak_canary_gates.py",
            "--repo-root",
            ".",
            "--run-smoke",
            "--run-drills",
            "--run-internal-tools",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["pass"] is True
    names = {item.get("name") for item in payload.get("checks", [])}
    assert "required_files" in names
    assert "required_evidence_files" in names
