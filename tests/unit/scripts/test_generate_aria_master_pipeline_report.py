from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REQUIRED_SECTIONS = [
    "# 1) Executive Overview (2 pages max, but dense)",
    "# 2) Absolute Entry Points (prove how the system starts)",
    "# 3) End-to-End Pipeline (step-by-step with sequence diagrams)",
    "# 4) Subsystem Deep Dive (Brain / Eye / Hand)",
    "# 5) Cloned Tools / Subprojects Inventory (MANDATORY)",
    "# 6) Data Plane Map (Kafka / Redis / DB) — prove everything",
    "# 7) Configuration & Environments",
    "# 8) Reality Check: mismatches, dead paths, and bypass risks",
    "# 9) Prioritized Fix Backlog + Phase Plan",
    "# 10) Data & Learning Fabric: Kafka / Redis / DB / Teacher / Judge / QLoRA + Full Schematics (MANDATORY, VERY DETAILED)",
    "# 11) Verification Plan (tests)",
]

EVIDENCE_FILENAMES = [
    "file_inventory.json",
    "entrypoints_catalog.json",
    "brain_eye_hand_wiring.json",
    "kafka_catalog.json",
    "redis_catalog.json",
    "db_vector_spark_catalog.json",
    "teacher_judge_learning_catalog.json",
    "qlora_training_catalog.json",
    "vendor_tools_catalog.json",
    "reality_check_findings.json",
    "top20_fixes.json",
    "report_validation.json",
    "manifest.json",
]


@pytest.fixture(scope="module")
def generated(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    repo_root = Path(__file__).resolve().parents[3]
    tmp_dir = tmp_path_factory.mktemp("master_pipeline_report")
    report_path = tmp_dir / "ARIA_MASTER_PIPELINE_REPORT.md"
    evidence_dir = tmp_dir / "evidence"

    env = os.environ.copy()
    env["PYTHONPATH"] = str(repo_root / "src")

    cmd = [
        sys.executable,
        str(repo_root / "scripts/generate_aria_master_pipeline_report.py"),
        "--repo-root",
        str(repo_root),
        "--aria-root",
        "src/aria",
        "--vendor-root",
        "vendor",
        "--docs-root",
        "docs",
        "--hitl-report",
        "docs/Persian/phases/reports/HITL_WIRING_HARDENING_REPORT_V2.md",
        "--out",
        str(report_path),
        "--evidence-dir",
        str(evidence_dir),
        "--lang",
        "fa",
    ]
    subprocess.run(cmd, check=True, cwd=repo_root, env=env)
    return {"repo_root": repo_root, "report_path": report_path, "evidence_dir": evidence_dir}


def test_required_sections_present(generated: dict[str, Path]) -> None:
    report_text = generated["report_path"].read_text(encoding="utf-8")
    for section in REQUIRED_SECTIONS:
        assert section in report_text, f"missing required section: {section}"


def test_evidence_files_generated(generated: dict[str, Path]) -> None:
    evidence_dir = generated["evidence_dir"]
    missing = [name for name in EVIDENCE_FILENAMES if not (evidence_dir / name).exists()]
    assert missing == [], f"missing evidence files: {missing}"


def test_claims_have_citations(generated: dict[str, Path]) -> None:
    report_text = generated["report_path"].read_text(encoding="utf-8")
    claim_lines = [line for line in report_text.splitlines() if "Claim:" in line]
    assert claim_lines, "no claim lines found"
    uncited = [line for line in claim_lines if "[EVID-" not in line]
    assert uncited == [], f"uncited claim lines: {uncited}"


def test_top20_fixes_count_and_schema(generated: dict[str, Path]) -> None:
    payload = json.loads(
        (generated["evidence_dir"] / "top20_fixes.json").read_text(encoding="utf-8")
    )
    fixes = payload.get("fixes", [])
    assert len(fixes) == 20
    required = {
        "id",
        "severity",
        "blast_radius",
        "confidence",
        "title",
        "files_to_change",
        "tests_to_add",
        "migration_note",
    }
    for item in fixes:
        assert required.issubset(item.keys())
        assert item["severity"] in {"P0", "P1", "P2"}


def test_validation_manifest_passes(generated: dict[str, Path]) -> None:
    validation = json.loads(
        (generated["evidence_dir"] / "report_validation.json").read_text(encoding="utf-8")
    )
    assert validation.get("pass") is True
    assert validation.get("missing_sections_count") == 0
    assert validation.get("uncited_claims_count") == 0
    assert validation.get("catalog_gaps_count") == 0
