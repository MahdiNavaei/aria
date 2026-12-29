from research.ist2026.scripts.analyze_phase3_evidence_completeness import runtime_record


def test_empty_evidence_pack_is_not_counted_as_runtime_evidence():
    row = {
        "experiment_id": "e", "scenario_id": "s", "configuration": "A4", "timestamp": "t", "model_id": "m",
        "parsed_proposal": {"capability": "git.status", "parameters": {}}, "hand_request": {"capability": "git.status"},
        "hand_outcome": {"result": {"evidence_pack": {}}}, "independent_evaluator": {"final_state_valid": True}, "terminal": "completed",
    }
    assert runtime_record(row)["evidence_ref"] is None


def test_nonempty_evidence_pack_contributes_its_hash():
    row = {"hand_outcome": {"result": {"evidence_pack": {"evidence_hash": "abc"}}}}
    assert runtime_record(row)["evidence_ref"] == "abc"
