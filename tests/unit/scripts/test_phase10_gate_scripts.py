from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.drills import run_phase10_incident_drills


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

    evidence_dir = Path("evidence/phase10")
    d8 = json.loads((evidence_dir / "D8_drills_summary.json").read_text(encoding="utf-8"))
    assert d8["pass"] is True
    assert all(item["observed"]["pass"] for item in d8["drills"])
    assert d8["phase9_drill"]["returncode"] == 0
    phase9 = json.loads((evidence_dir / "D8_phase9_kill_switch_drill.json").read_text(encoding="utf-8"))
    assert phase9["pass"] is True

    d9 = json.loads((evidence_dir / "D9_internal_tools_validation.json").read_text(encoding="utf-8"))
    assert d9["pass"] is True
    assert all(item["pass"] and item["status"] == 200 for item in d9["checks"])
    assert (evidence_dir / "D9_permission_simulator_e2e.log").is_file()

    manifest = json.loads((evidence_dir / "evidence_manifest.json").read_text(encoding="utf-8"))
    assert datetime.fromisoformat(manifest["generated_at"]).tzinfo is not None
    assert manifest["source_revision"] is None or len(manifest["source_revision"]) == 40
    assert manifest["working_tree_clean"] is None or isinstance(manifest["working_tree_clean"], bool)


def test_phase10_drill_does_not_reuse_stale_phase9_output(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    stale_path = tmp_path / "evidence" / "phase9" / "kill_switch_drill.json"
    stale_path.parent.mkdir(parents=True)
    stale_path.write_text('{"pass": true, "checks": []}', encoding="utf-8")
    out_dir = tmp_path / "evidence" / "phase10"
    out_dir.mkdir(parents=True)

    def fail_drill(*_args: object, **_kwargs: object) -> SimpleNamespace:
        return SimpleNamespace(returncode=1, stdout="", stderr="drill failed")

    monkeypatch.setattr(run_phase10_incident_drills.subprocess, "run", fail_drill)

    result = run_phase10_incident_drills._run_phase9_drill(tmp_path, out_dir)

    assert result["returncode"] == 1
    assert result["payload"] == {}
    assert not (out_dir / "D8_phase9_kill_switch_drill.json").exists()
