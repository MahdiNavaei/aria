"""Tests for the complete read-only benchmark report compiler."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path("scripts/demo/compile_readonly_model_benchmark_report.py").resolve()
SPEC = importlib.util.spec_from_file_location("readonly_report", SCRIPT)
assert SPEC is not None
assert SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_average_ignores_missing_values() -> None:
    assert MODULE.average([1.0, None, 0.5]) == 0.75


def test_recommendations_do_not_claim_qualified_persian_reasoner() -> None:
    stack = MODULE.capability_stack()
    assert stack["Persian reasoning"]["selected"] is None
    assert stack["Eye Persian"]["selected"] is None


def test_report_model_contract_after_compile() -> None:
    # Historical June 2026 run artifacts are intentionally not recreated.
    # This integration-style check needs the original files, not invented scores.
    sources = (
        MODULE.BASE_RESULTS,
        MODULE.TEMP_RESULTS,
        MODULE.SUPPLEMENT_RESULTS,
        MODULE.PRESERVATION,
        MODULE.STANDALONE_INVENTORY,
        MODULE.DELETE_PLAN,
        MODULE.EN_SCREENSHOT,
        MODULE.FA_SCREENSHOT,
        MODULE.VISION_GROUND_TRUTH,
    )
    if not all(path.exists() for path in sources):
        pytest.skip("Original historical benchmark evidence is unavailable in this checkout")
    assert MODULE.main() == 0
    report = MODULE.read_json(MODULE.OUTPUT_DIR / "benchmark_report.json")
    assert len(report["llm_models"]) == 14
    assert len(report["vlm_models"]) == 4
    assert len(report["standalone_assets"]) == 25
    assert report["delete_plan_executed"] is False


def test_missing_historical_source_fails_without_writing_report(tmp_path, monkeypatch):
    monkeypatch.setattr(MODULE, "BASE_RESULTS", tmp_path / "missing-original.json")
    monkeypatch.setattr(MODULE, "OUTPUT_DIR", tmp_path)
    with pytest.raises(FileNotFoundError):
        MODULE.main()
    assert not (tmp_path / "benchmark_report.json").exists()


def test_compile_vlm_fixture_keeps_unqualified_gpu_state():
    # Synthetic compiler fixture only; not a model benchmark or release evidence.
    source = {
        "vision_results": [
            {
                "model": "synthetic-fixture-model",
                "scores": {"vision_en": 1.0, "vision_fa": 0.0},
                "average_ttft_ms": 10,
                "average_runtime_ms": 20,
                "peak_ollama_vram_bytes": 0,
                "runtime_failures": 1,
                "fixture_hashes": {"synthetic": "not-a-measured-hash"},
            }
        ]
    }
    rows = MODULE.compile_vlm_models(source)
    assert rows[0]["scores"]["overall"] == 0.5
    assert rows[0]["performance"]["gpu_qualified"] is False
    assert rows[0]["performance"]["failure_count"] == 1
