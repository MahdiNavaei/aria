from research.ist2026.scripts.run_phase3_microbenchmark import run


def test_microbenchmark_reports_required_percentiles():
    result = run(n=5)
    assert result["n_per_mechanism"] == 5
    assert set(result["results"]) == {
        "bare_capability_dispatch", "rbac_preflight", "policy_firewall", "safety_matrix", "evidence_serialization", "full_local_governance",
    }
    assert all(item["p99_ms"] >= item["median_ms"] >= 0 for item in result["results"].values())
