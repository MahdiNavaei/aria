from __future__ import annotations

import json

from aria.core.learning_artifacts.models import ArtifactType, PromotionState
from aria.core.learning_artifacts.registry import LearningArtifactRegistry


def test_phase6_1_rollout_events_always_include_attribution(tmp_path) -> None:
    registry = LearningArtifactRegistry(root_dir=str(tmp_path / "artifacts"))
    artifact = registry.create_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="run-attr",
        source_step_ids=["step-1"],
        created_by="tester",
        payload={"rule_id": "attr-test", "expected_outcome": "safe", "pass_criteria": "safe"},
    )
    snapshot = registry.transition(
        artifact_id=artifact.artifact_id,
        version=artifact.version,
        to_state=PromotionState.JUDGED,
        transition_id="attr-transition-1",
        actor="judge",
        reason_code="judge_accepted",
        metrics_snapshot={"judge_score": 99},
    )
    assert snapshot.state == PromotionState.JUDGED

    event_file = tmp_path / "artifacts" / "rollouts" / f"{artifact.artifact_id}_events.jsonl"
    payload = json.loads(event_file.read_text(encoding="utf-8").strip().splitlines()[-1])
    attribution = payload["attribution"]
    assert set(["slice", "trigger_metric", "comparison_window", "contributing_run_ids"]).issubset(attribution.keys())
    assert set(["tool", "domain", "tenant", "segment"]).issubset(attribution["slice"].keys())
