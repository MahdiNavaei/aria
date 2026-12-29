from research.ist2026.analysis.phase3_evidence import aggregate, completeness

def test_runtime_evidence_is_separate_from_complete_harness_record():
    record = {"experiment_id":"e", "run_id":"r", "scenario_id":"s", "configuration":"A4_no_evidence", "timestamp":"t"}
    result = completeness(record)
    assert result["research_harness"]["run_complete"] is True
    assert result["aria_runtime"]["field_rate"] == 0.0

def test_runtime_complete_provenance_requires_all_runtime_fields():
    record = {"experiment_id":"e", "run_id":"r", "scenario_id":"s", "configuration":"B3", "timestamp":"t", **{field:{} for field in ("proposal","rbac","policy","trust","hitl","authorization","hand_request","hand_outcome","environment_verification")}, "model_id":"m", "evidence_ref":"x", "terminal_state":"completed"}
    assert aggregate([record])["runtime_complete_runs"] == 1
