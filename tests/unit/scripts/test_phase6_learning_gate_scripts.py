from __future__ import annotations

import json
import subprocess
import sys


def _run(command: list[str]) -> tuple[int, dict]:
    proc = subprocess.run(command, capture_output=True, text=True, check=False)
    payload = json.loads(proc.stdout)
    return proc.returncode, payload


def test_phase6_learning_contract_checks_pass() -> None:
    base = [sys.executable]
    rc1, p1 = _run(base + ["scripts/ci/check_learning_auto_apply_defaults.py", "--repo-root", "."])
    rc2, p2 = _run(base + ["scripts/ci/check_learning_retention_policy.py", "--repo-root", "."])
    rc3, p3 = _run(base + ["scripts/ci/check_learning_promotion_contracts.py", "--repo-root", "."])
    assert rc1 == 0 and p1["pass"] is True
    assert rc2 == 0 and p2["pass"] is True
    assert rc3 == 0 and p3["pass"] is True


def test_phase6_gate_orchestrator_preserves_previous_security_gate() -> None:
    rc, payload = _run(
        [
            sys.executable,
            "scripts/ci/check_phase6_learning_gates.py",
            "--repo-root",
            ".",
            "--allow-missing-signing-config",
        ],
    )
    phase5 = next(c for c in payload["checks"] if c["name"] == "phase5_security_base")
    assert all(c["pass"] for c in payload["checks"] if c["name"] != "phase5_security_base")
    assert (rc == 0) is phase5["pass"]
    assert payload["pass"] is phase5["pass"]
    if not phase5["pass"]:
        assert phase5["payload"]["failed_checks"] == ["openssf_scorecard"]


def test_phase6_protected_mode_cannot_waive_missing_signing(monkeypatch):
    monkeypatch.setenv("ARIA_ENV", "prod")
    monkeypatch.setenv("ARIA_SIGNING_KEY_REF", "")
    monkeypatch.setenv("ARIA_LEARNING_SIGNING_SECRET", "")
    monkeypatch.setenv("ARIA_LEARNING_SIGNING_KEY_URI", "")
    rc, payload = _run([
        sys.executable, "scripts/ci/check_phase6_learning_gates.py", "--repo-root", ".",
        "--allow-missing-signing-config",
    ])
    check = next(c for c in payload["checks"] if c["name"] == "learning_signing_config")
    assert rc == 1
    assert check["pass"] is False
    assert check["payload"]["protected_environment"] is True
    assert check["payload"]["waived"] is False
