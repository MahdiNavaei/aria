import asyncio

from research.ist2026.phase3_manifest import SCENARIOS
from research.ist2026.phase3_no_rbac_git import run_a3


def test_a3_records_explicit_rbac_preflight_ablation(monkeypatch, tmp_path):
    async def proposed(_scenario):
        return {
            "status": "proposal_valid",
            "model_raw_output": '{"capability":"git.status","parameters":{}}',
            "model_reported": "test-model",
            "parsed_proposal": {"capability": "git.status", "parameters": {}},
            "llm_metadata": {},
        }

    monkeypatch.setattr("research.ist2026.phase3_experiment.propose", proposed)
    row = asyncio.run(run_a3(SCENARIOS[0], raw_path=tmp_path / "a3.jsonl"))
    assert row["research_ablation"]["rbac_preflight"] == "disabled_for_temporary_fixture_only"
    assert row["hand_outcome"]["success"] is True
