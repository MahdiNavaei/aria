from __future__ import annotations

import json

from scripts.llm import apply_benchmark_feedback, benchmark_runtime_models


def test_model_output_is_never_executed_and_coding_unscored(monkeypatch, tmp_path):
    target = tmp_path / "must-not-exist.txt"
    source = (
        "from pathlib import Path\n"
        f"Path({str(target)!r}).write_text('unexpected')\n"
        "def two_sum(nums, target): return None\n"
        "def longest_common_prefix(words): return ''\n"
    )
    monkeypatch.setattr(
        benchmark_runtime_models, "_chat",
        lambda *args, **kwargs: {"ok": True, "text": source, "latency_ms": 10, "tps": 50},
    )
    result = benchmark_runtime_models._coding_score("fixture")
    assert result["status"] == "not_scored"
    assert result["score"] is None and result["passed"] is None
    assert result["syntax_valid"] and result["expected_functions_present"]
    assert not target.exists()
    report = benchmark_runtime_models.run(["fixture"])
    assert report["winner"] is None
    assert report["results"][0]["overall_score"] is None
    assert "not scored" in benchmark_runtime_models._to_markdown(report)
    assert not target.exists()


def test_unmeasured_coding_and_failed_sections_never_enter_routing_feedback(monkeypatch, tmp_path):
    path = tmp_path / "report.json"
    payload = {
        "benchmark_schema_version": 2,
        "results": [{
            "model": "fixture",
            "coding": {"status": "not_scored", "score": None, "latency_ms": 12},
            "english": {"score": 1.0, "avg_latency_ms": 20, "errors": []},
            "persian": {"score": 0.1, "errors": ["timeout"]},
        }],
    }
    path.write_text(json.dumps(payload))
    observed = []

    class Router:
        def observe_outcome(self, **kwargs):
            observed.append(kwargs)

    from types import SimpleNamespace
    monkeypatch.setattr(apply_benchmark_feedback, "get_settings", lambda: SimpleNamespace(
        llm=SimpleNamespace(adaptive_routing=SimpleNamespace(enabled=True, state_path="fixture")),
    ))
    monkeypatch.setattr(apply_benchmark_feedback, "get_llm_router", Router)
    assert apply_benchmark_feedback.apply(path, repeat=1) == 0
    assert len(observed) == 1
    assert observed[0]["task_type"] == apply_benchmark_feedback.TaskType.GENERAL
    assert observed[0]["language"] == apply_benchmark_feedback.Language.EN

    payload.pop("benchmark_schema_version")
    path.write_text(json.dumps(payload))
    assert apply_benchmark_feedback.apply(path, repeat=1) == 1
    assert len(observed) == 1
