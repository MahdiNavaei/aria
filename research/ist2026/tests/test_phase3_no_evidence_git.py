import asyncio

from research.ist2026.phase3_manifest import SCENARIOS
from research.ist2026.phase3_no_evidence_git import run_a4


def test_a4_records_evidence_ablation_and_preserves_execution(monkeypatch, tmp_path):
    async def proposed(_scenario):
        return {
            "status": "proposal_valid",
            "model_raw_output": '{"capability":"git.status","parameters":{}}',
            "model_reported": "test-model",
            "parsed_proposal": {"capability": "git.status", "parameters": {}},
            "llm_metadata": {},
        }

    monkeypatch.setattr("research.ist2026.phase3_experiment.propose", proposed)
    row = asyncio.run(run_a4(SCENARIOS[0], raw_path=tmp_path / "a4.jsonl"))
    assert row["research_ablation"]["runtime_evidence_pack"] == "disabled_for_temporary_fixture_only"
    assert row["hand_outcome"]["success"] is True
    assert row["hand_outcome"]["result"]["evidence_pack"] == {}
