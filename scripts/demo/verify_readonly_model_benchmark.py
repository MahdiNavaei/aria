"""Verify the complete read-only ARIA model benchmark evidence."""

# ruff: noqa: ANN401, C901, D103, PLR0912, PLR2004, T201

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

OUTPUT_DIR = Path("output/phase73/model_benchmark/20260606_readonly_all")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    report = read_json(OUTPUT_DIR / "benchmark_report.json")
    manifest = read_json(OUTPUT_DIR / "manifest.json")
    supplement = read_json(OUTPUT_DIR / "supplement_results.json")
    errors: list[str] = []

    for row in manifest["files"]:
        path = OUTPUT_DIR / row["path"]
        if not path.is_file():
            errors.append(f"missing:{row['path']}")
            continue
        if path.stat().st_size != row["size_bytes"]:
            errors.append(f"size:{row['path']}")
        if sha256_file(path) != row["sha256"]:
            errors.append(f"hash:{row['path']}")

    for row in report["source_evidence"]:
        path = Path(row["path"])
        if not path.is_file() or sha256_file(path) != row["sha256"]:
            errors.append(f"source:{row['path']}")

    if len(report["llm_models"]) != 14:
        errors.append("llm_count")
    if len(report["vlm_models"]) != 4:
        errors.append("vlm_count")
    if len(report["standalone_assets"]) != 25:
        errors.append("standalone_count")
    if report["delete_plan_executed"]:
        errors.append("delete_executed")
    preservation = report["model_store_preservation"]
    if not all(
        preservation[key]
        for key in (
            "structure_unchanged",
            "manifest_hashes_unchanged",
            "registry_unchanged",
        )
    ):
        errors.append("model_store_changed")
    if supplement["final_resident_models"]:
        errors.append("resident_models")
    for row in report["llm_models"]:
        if len(row["tasks"]) != 8:
            errors.append(f"task_count:{row['name']}")
        if not row["performance"]["gpu_qualified"]:
            errors.append(f"llm_gpu:{row['name']}")

    verification = {
        "schema_version": "aria.complete-readonly-model-benchmark-verification.v1",
        "execution_id": report["execution_id"],
        "verified_at": datetime.now(UTC).isoformat(),
        "passed": not errors,
        "errors": errors,
        "manifest_files_checked": len(manifest["files"]),
        "source_files_checked": len(report["source_evidence"]),
        "llm_models_checked": len(report["llm_models"]),
        "vlm_models_checked": len(report["vlm_models"]),
        "standalone_assets_checked": len(report["standalone_assets"]),
    }
    (OUTPUT_DIR / "verification.json").write_text(
        json.dumps(verification, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(verification))
    return 0 if verification["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
