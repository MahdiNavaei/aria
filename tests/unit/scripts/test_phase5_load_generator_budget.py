from __future__ import annotations

import importlib.util
from pathlib import Path
import random
import sys


def _load_module():
    script_path = (
        Path(__file__).resolve().parents[3]
        / "Docs"
        / "Persian"
        / "QA"
        / "report"
        / "Phase-05-Performance"
        / "scripts"
        / "load_generator.py"
    )
    spec = importlib.util.spec_from_file_location("phase5_load_generator", script_path)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _request_summary():
    return {
        "overall": {"latency_ms": {"p99_to_p95_ratio": 1.5}},
        "respond_only": {"latency_ms": {"p95": 1000.0}},
        "hitl_resume": {"latency_ms": {"p95": 800.0}},
    }


def _ws_summary():
    return {"latency_ms": {"p95": 50.0}}


def test_short_load_memory_rule_uses_delta_not_slope():
    module = _load_module()
    budget_eval, budget_details = module.evaluate_budgets(
        mode="load",
        request_summary=_request_summary(),
        ws_summary=_ws_summary(),
        collector_summary={
            "duration_seconds": 8.0,
            "rss_slope_bytes_per_sec": 1_500_000.0,
            "rss_delta_bytes": 8_000_000,
            "system_cpu_p95": 55.0,
            "sustained_cpu_over_80_ratio": 0.0,
        },
    )
    assert budget_eval["memory_slope_flat"] is True
    assert budget_details["memory_rule"] == "abs(rss_delta_bytes) <= 16777216"


def test_soak_memory_rule_uses_slope():
    module = _load_module()
    budget_eval, budget_details = module.evaluate_budgets(
        mode="soak",
        request_summary=_request_summary(),
        ws_summary=_ws_summary(),
        collector_summary={
            "duration_seconds": 1200.0,
            "rss_slope_bytes_per_sec": 350_000.0,
            "rss_delta_bytes": 8_000_000,
            "system_cpu_p95": 55.0,
            "sustained_cpu_over_80_ratio": 0.0,
        },
    )
    assert budget_eval["memory_slope_flat"] is False
    assert budget_details["memory_rule"] == "abs(rss_slope_bytes_per_sec) <= 200000"


def test_cpu_sustained_requires_both_p95_and_over80_ratio():
    module = _load_module()
    budget_eval, _ = module.evaluate_budgets(
        mode="load",
        request_summary=_request_summary(),
        ws_summary=_ws_summary(),
        collector_summary={
            "duration_seconds": 20.0,
            "rss_slope_bytes_per_sec": 0.0,
            "rss_delta_bytes": 2_000_000,
            "system_cpu_p95": 79.0,
            "sustained_cpu_over_80_ratio": 0.11,
        },
    )
    assert budget_eval["cpu_under_80_sustained"] is False


async def test_runtime_harness_patches_hitl_store_source_of_truth():
    module = _load_module()
    original_hitl_get = module.hitl_node_module.get_state_store
    harness = module.RuntimeHarness(rng=random.Random(5050), timeout_rate=0.0, spike_rate=0.0)
    async with harness:
        assert module.hitl_node_module.get_state_store is not original_hitl_get
        store = await module.hitl_node_module.get_state_store()
        assert isinstance(store, module.FakeStateStore)
    assert module.hitl_node_module.get_state_store is original_hitl_get
