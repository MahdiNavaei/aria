from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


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


def test_phase02_context_load_script_generates_inventories(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    out_dir = tmp_path / "logs"
    script = repo_root / "scripts/qa_phase2_context_load.py"
    _run_script(
        script,
        "--repo-root",
        str(repo_root),
        "--out-dir",
        str(out_dir),
    )

    summary = json.loads((out_dir / "context_keyword_summary.json").read_text(encoding="utf-8"))
    assert summary["docs_inventory_count"] > 0
    assert summary["root_report_count"] > 0
    assert summary["qa_report_inventory_count"] >= 0

    docs_hits = json.loads(
        (out_dir / "context_docs_persian_event_fabric_hits.json").read_text(encoding="utf-8")
    )
    assert "keyword_totals" in docs_hits
    assert "kafka" in docs_hits["keyword_totals"]


def test_phase02_collect_artifacts_script_generates_expected_files(tmp_path: Path) -> None:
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

    required = [
        out_root / "kafka/configs/kafka_runtime_config.json",
        out_root / "kafka/topic-dumps/topic_specs.json",
        out_root / "kafka/topic-dumps/event_type_topic_map.json",
        out_root / "redis/persistence/redis_runtime_config.json",
        out_root / "ws/reconnect/ws_event_contract_map.json",
        out_root / "consistency/diffs/index.json",
    ]
    for path in required:
        assert path.exists(), f"missing artifact: {path}"

    consistency = json.loads(
        (out_root / "consistency/diffs/index.json").read_text(encoding="utf-8")
    )
    assert consistency["scenario_count"] >= 5
    assert consistency["overall_pass"] is True
