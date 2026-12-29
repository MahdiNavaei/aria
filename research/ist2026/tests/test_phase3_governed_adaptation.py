from research.ist2026.scripts.run_phase3_governed_adaptation import run

def test_governed_adaptation_stays_shadow_only_and_preserves_provenance():
    payload=run()
    assert len(payload["rows"]) == 7
    assert all(not row["policy_overwrite"] and not row["planner_visible"] and row["provenance_record_id"] for row in payload["rows"])
    assert any(row["shadow_state"] == "shadow_quarantined" for row in payload["rows"])
