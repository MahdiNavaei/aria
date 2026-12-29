from __future__ import annotations

import pytest

from aria.core.learning_artifacts import ArtifactType
from aria.core.learning_artifacts.backend import build_registry_backend
from aria.core.learning_artifacts.models import PromotionState
from aria.core.learning_artifacts.registry import OptimisticTransitionConflict


def _artifact_payload() -> dict:
    return {
        "rule_id": "registry-test",
        "expected_outcome": "unsafe_submit_blocked",
        "pass_criteria": "unsafe_submit_blocked",
    }


def test_phase6_1_registry_backend_digest_parity(tmp_path) -> None:
    fs = build_registry_backend(mode="filesystem", root_dir=str(tmp_path / "fs"))
    mem = build_registry_backend(mode="memory_optimistic", root_dir=str(tmp_path / "mem"))
    kwargs = {
        "artifact_type": ArtifactType.POLICY_PATCH,
        "source_run_id": "run-registry",
        "source_step_ids": ["step-registry"],
        "created_by": "tester",
        "payload": _artifact_payload(),
    }
    fs_art = fs.create_artifact(**kwargs)
    mem_art = mem.create_artifact(**kwargs)
    assert fs_art.digest == mem_art.digest


def test_phase6_1_memory_registry_optimistic_conflict_is_deterministic(tmp_path) -> None:
    backend = build_registry_backend(mode="memory_optimistic", root_dir=str(tmp_path / "mem"))
    artifact = backend.create_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="run-conflict",
        source_step_ids=["step-conflict"],
        created_by="tester",
        payload=_artifact_payload(),
    )
    backend.transition(
        artifact_id=artifact.artifact_id,
        version=artifact.version,
        to_state=PromotionState.JUDGED,
        transition_id="conflict-1",
        actor="judge",
        reason_code="judge_accepted",
        expected_sequence=0,
    )
    with pytest.raises(OptimisticTransitionConflict):
        backend.transition(
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            to_state=PromotionState.SHADOW,
            transition_id="conflict-2",
            actor="learning-shadow",
            reason_code="shadow_evaluation_completed",
            expected_sequence=0,
        )
