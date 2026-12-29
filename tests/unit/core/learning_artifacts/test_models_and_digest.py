from __future__ import annotations

from aria.core.learning_artifacts.models import ArtifactType, LearningArtifact
from aria.core.learning_artifacts.signing import canonical_digest


def test_phase6_artifact_digest_stable() -> None:
    payload = '{"a":1,"b":2}'
    first = canonical_digest(payload)
    second = canonical_digest(payload)
    assert first == second
    assert len(first) == 64


def test_phase6_artifact_schema_has_required_fields() -> None:
    artifact = LearningArtifact(
        artifact_id="policy_patch_abc",
        artifact_type=ArtifactType.POLICY_PATCH,
        version=1,
        semver="1.0.0",
        source_run_id="run-1",
        source_step_ids=["step-1"],
        payload={"rule_id": "r1"},
        digest=canonical_digest('{"rule_id":"r1"}'),
    )
    dumped = artifact.model_dump(mode="json")
    for field in (
        "artifact_id",
        "artifact_type",
        "version",
        "source_run_id",
        "source_step_ids",
        "payload",
        "digest",
        "provenance",
    ):
        assert field in dumped

