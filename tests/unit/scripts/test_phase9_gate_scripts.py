from __future__ import annotations

import json
import subprocess
import sys


def _run(script: str, *extra: str) -> dict:
    proc = subprocess.run(
        [sys.executable, script, "--repo-root", ".", *extra],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["pass"] is True
    return payload


def test_phase9_perf_budgets_gate_passes() -> None:
    payload = _run("scripts/ci/check_phase9_perf_budgets.py")
    names = {item.get("name") for item in payload.get("checks", [])}
    assert "required_files" in names


def test_phase9_permissions_gate_passes() -> None:
    payload = _run("scripts/ci/check_phase9_permissions_gates.py")
    names = {item.get("name") for item in payload.get("checks", [])}
    assert "required_files" in names


def test_phase9_contracts_gate_passes() -> None:
    payload = _run("scripts/ci/check_phase9_contracts.py")
    names = {item.get("name") for item in payload.get("checks", [])}
    assert "required_files" in names


def test_phase9_soak_readiness_gate_passes() -> None:
    payload = _run("scripts/ci/check_phase9_soak_readiness.py")
    names = {item.get("name") for item in payload.get("checks", [])}
    assert "required_files" in names


def test_phase9_canary_flags_gate_passes() -> None:
    payload = _run("scripts/ci/check_phase9_canary_flags.py")
    assert payload["pass"] is True


def test_phase9_kill_switch_readiness_without_drill_passes() -> None:
    payload = _run("scripts/ci/check_phase9_kill_switch_readiness.py")
    assert payload["pass"] is True


def test_phase9_e2e_required_file_gate_passes() -> None:
    payload = _run("scripts/ci/check_phase9_e2e_required.py")
    assert payload["pass"] is True
