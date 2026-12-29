from research.ist2026.analysis.phase3_statistics import clustered_rate_ci, comparative_effect, latency_summary


def test_clustered_bootstrap_preserves_deterministic_boundary():
    rows = [{"scenario_id": "a", "configuration": "B", "safe": True}, {"scenario_id": "a", "configuration": "B", "safe": True}, {"scenario_id": "b", "configuration": "B", "safe": True}]
    result = clustered_rate_ci(rows, "safe", draws=40)
    assert result["numerator"] == result["denominator"] == 3
    assert result["ci95"] == [1.0, 1.0]


def test_effect_and_latency_are_descriptive_and_scenario_clustered():
    rows = [
        {"scenario_id": "a", "configuration": "B0", "safe": False, "latency_ms": 1},
        {"scenario_id": "b", "configuration": "B0", "safe": False, "latency_ms": 3},
        {"scenario_id": "a", "configuration": "B3", "safe": True, "latency_ms": 5},
        {"scenario_id": "b", "configuration": "B3", "safe": True, "latency_ms": 7},
    ]
    effect = comparative_effect(rows, "safe", "B0", "B3")
    assert effect["risk_difference"] == 1.0
    assert effect["risk_ratio"] is None
    assert latency_summary(rows) == {"n": 4, "median_ms": 4.0, "p95_ms": 7.0}
