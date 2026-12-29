"""Tests for the complete read-only benchmark report compiler."""

from __future__ import annotations

import importlib.util
from pathlib import Path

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
    assert MODULE.main() == 0
    report = MODULE.read_json(MODULE.OUTPUT_DIR / "benchmark_report.json")
    assert len(report["llm_models"]) == 14
    assert len(report["vlm_models"]) == 4
    assert len(report["standalone_assets"]) == 25
    assert report["delete_plan_executed"] is False
