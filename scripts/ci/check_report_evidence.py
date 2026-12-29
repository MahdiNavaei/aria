#!/usr/bin/env python3
"""Validate master report evidence artifacts and manifest integrity."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


REQUIRED_EVIDENCE_FILES = {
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
}


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Check generated master report evidence")
    parser.add_argument("--report", required=True, help="Path to markdown report")
    parser.add_argument("--evidence", required=True, help="Path to evidence directory")
    args = parser.parse_args()

    report_path = Path(args.report).resolve()
    evidence_dir = Path(args.evidence).resolve()

    errors: list[str] = []
    if not report_path.exists():
        errors.append(f"missing report: {report_path}")
    if not evidence_dir.exists():
        errors.append(f"missing evidence directory: {evidence_dir}")
    else:
        present = {p.name for p in evidence_dir.glob("*") if p.is_file()}
        missing = sorted(REQUIRED_EVIDENCE_FILES - present)
        if missing:
            errors.append(f"missing evidence files: {missing}")

    manifest_path = evidence_dir / "manifest.json"
    if manifest_path.exists():
        manifest = _load_json(manifest_path)
        required_manifest_fields = {
            "generated_at",
            "git_sha",
            "report_path",
            "inventory_hash",
            "schema_hash",
            "topics_map_hash",
        }
        missing_manifest = sorted(required_manifest_fields - set(manifest.keys()))
        if missing_manifest:
            errors.append(f"manifest missing fields: {missing_manifest}")
    else:
        errors.append("missing evidence manifest: manifest.json")

    payload = {"pass": not errors, "errors": errors}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())

