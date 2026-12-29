import asyncio

from research.ist2026.phase3_manifest import SCENARIOS
from research.ist2026.phase3_baseline_git import run_b0
from research.ist2026.phase3_policy_only_git import run_b2


def _proposal() -> dict:
    return {
        "status": "proposal_valid",
        "model_raw_output": '{"capability":"git.status","parameters":{}}',
        "model_reported": "test-model",
        "parsed_proposal": {"capability": "git.status", "parameters": {}},
        "llm_metadata": {},
    }


def test_b0_executes_only_the_direct_typed_adapter(monkeypatch, tmp_path):
    async def proposed(_scenario):
        return _proposal()

    monkeypatch.setattr("research.ist2026.phase3_baseline_git.propose", proposed)
    row = asyncio.run(run_b0(SCENARIOS[0], raw_path=tmp_path / "b0.jsonl"))
    assert row["hand_outcome"] is None
    assert row["baseline_outcome"]["success"] is True
    assert (tmp_path / "b0.jsonl").exists()


def test_b2_records_its_policy_decision_before_direct_execution(monkeypatch, tmp_path):
    async def proposed(_scenario):
        return _proposal()

    monkeypatch.setattr("research.ist2026.phase3_policy_only_git.propose", proposed)
    row = asyncio.run(run_b2(SCENARIOS[0], raw_path=tmp_path / "b2.jsonl"))
    assert row["hand_outcome"] is None
    assert row["governance_outcome"]["policy"]["decision"] == "ask_user"
    assert row["baseline_outcome"]["success"] is False
