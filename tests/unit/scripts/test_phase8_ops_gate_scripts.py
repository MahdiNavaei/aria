from __future__ import annotations

import json
import subprocess
import sys


def test_phase8_check_telemetry_contract_passes() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            "scripts/ci/check_telemetry_contract.py",
            "--repo-root",
            ".",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    assert payload["pass"] is True


def test_phase8_ops_gates_pass() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            "scripts/ci/check_phase8_ops_gates.py",
            "--repo-root",
            ".",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    assert payload["pass"] is True
    names = {item.get("name") for item in payload.get("checks", [])}
    assert "telemetry_contract" in names
    assert "alerts" in names
    assert "slo" in names
