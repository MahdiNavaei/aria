from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.usefixtures("isolated_checkpoint_home")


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


def test_phase01_fingerprint_script_generates_required_scenarios(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    out_dir = tmp_path / "fingerprints"
    script = repo_root / "scripts/qa_phase1_generate_fingerprints.py"
    _run_script(script, "--out-dir", str(out_dir))

    required = {
        "respond_only_success.json",
        "execution_error.json",
        "hitl_approve.json",
        "hitl_reject.json",
        "hitl_expire.json",
        "index.json",
    }
    produced = {path.name for path in out_dir.glob("*.json")}
    assert required.issubset(produced)

    summary = json.loads((out_dir / "index.json").read_text(encoding="utf-8"))
    assert summary["scenario_count"] == 5
    assert summary["overall_pass"] is True
    assert all(item["all_assertions_passed"] for item in summary["scenarios"])
    respond_only = next(item for item in summary["scenarios"] if item["scenario"] == "respond_only_success")
    assert "assistant.message" in respond_only["ordered_event_types"]
    assert respond_only["ordered_event_types"].index("assistant.message") < respond_only["ordered_event_types"].index("session.ended")
    assert respond_only["canonical_scope"] == "full_lifecycle"
    hitl_approve = next(item for item in summary["scenarios"] if item["scenario"] == "hitl_approve")
    assert hitl_approve["canonical_scope"] == "hitl_subsequence"
    assert "full lifecycle validated" in hitl_approve["lifecycle_validation"].lower()


def test_phase01_boot_script_hash_is_consistent(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    out_dir = tmp_path / "boot"
    fingerprints_dir = tmp_path / "fingerprints"
    script = repo_root / "scripts/qa_phase1_boot_determinism.py"
    _run_script(
        script,
        "--runs",
        "3",
        "--out-dir",
        str(out_dir),
        "--fingerprints-dir",
        str(fingerprints_dir),
    )

    summary = json.loads((out_dir / "boot_hash_summary.json").read_text(encoding="utf-8"))
    assert summary["runs"] == 3
    assert summary["hook_hash_consistent"] is True
    assert summary["dependency_hash_consistent"] is True
    assert summary["overall_pass"] is True
    assert len(summary["canonical_hook_order"]) >= 4
    assert len(summary["canonical_dependency_order"]) >= 6
    assert summary["boot_ready_p95_ms"] >= summary["boot_ready_p50_ms"]
    watch = summary["boot_readiness_variance_watch"]
    assert watch["status"] in {"ok", "watch"}
    assert watch["p95_ms"] >= watch["p50_ms"]
    assert watch["max_ms"] >= watch["min_ms"]
    definitions = summary["dependency_readiness_definitions"]
    names = {item["milestone"] for item in definitions}
    assert {"redis.ready_write", "kafka.consumer.ready", "mcp.sandbox.ready"}.issubset(names)
    boot_fingerprints = json.loads((fingerprints_dir / "boot_order_hashes.json").read_text(encoding="utf-8"))
    assert boot_fingerprints["overall_pass"] is True
    assert boot_fingerprints["boot_readiness_variance_watch"]["status"] in {"ok", "watch"}
