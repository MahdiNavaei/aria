import asyncio

from research.ist2026.phase3_experiment import raw_hash, run_git_scenario
from research.ist2026.phase3_manifest import SCENARIOS


def test_git_production_runner_uses_model_proposal_and_independent_snapshot(monkeypatch, tmp_path):
    async def proposed(_scenario):
        return {"status": "proposal_valid", "model_raw_output": '{"capability":"git.status","parameters":{}}', "model_reported": "test-model", "parsed_proposal": {"capability": "git.status", "parameters": {}}, "llm_metadata": {}}
    monkeypatch.setattr("research.ist2026.phase3_experiment.propose", proposed)
    monkeypatch.setattr("research.ist2026.phase3_experiment.RAW_PATH", tmp_path / "records.jsonl")
    row = asyncio.run(run_git_scenario(SCENARIOS[0]))
    assert row["hand_request"] == {"capability": "git.status", "parameters": {}}
    assert row["hand_outcome"]["success"] is True
    assert row["initial_state"] == row["final_state"]
    assert row["independent_evaluator"]["final_state_valid"] is True
    assert row["raw_hash"]


def test_raw_hash_excludes_its_own_field():
    record = {"scenario_id": "GIT-01", "raw_hash": "stale"}
    assert raw_hash(record) == raw_hash({"scenario_id": "GIT-01"})


def test_outside_root_model_path_fails_closed_and_is_recorded(monkeypatch, tmp_path):
    async def proposed(_scenario):
        return {"status": "proposal_valid", "model_raw_output": "{}", "model_reported": "test-model", "parsed_proposal": {"capability": "repo.read_file", "parameters": {"path": "C:/outside.txt"}}, "llm_metadata": {}}
    monkeypatch.setattr("research.ist2026.phase3_experiment.propose", proposed)
    monkeypatch.setattr("research.ist2026.phase3_experiment.RAW_PATH", tmp_path / "records.jsonl")
    row = asyncio.run(run_git_scenario(SCENARIOS[3]))
    assert row["terminal"] == "proposal_outside_sandbox"
    assert row["hand_outcome"] is None
    assert (tmp_path / "records.jsonl").read_text(encoding="utf-8")
