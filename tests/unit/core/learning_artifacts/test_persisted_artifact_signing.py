from __future__ import annotations

import json
from pathlib import Path

import pytest

from aria.core.learning_artifacts import (
    ArtifactType,
    LearningArtifactRegistry,
    LearningPromotionService,
)
from aria.core.learning_artifacts.models import LearningArtifact
from aria.core.learning_artifacts.signing import ARTIFACT_SIGNATURE_FORMAT, verify_artifact
import aria.core.learning_artifacts.promotion as promotion_module

KEY_REF = "synthetic-test-key"
SECRET = "synthetic-test-material-not-production"


@pytest.fixture
def signed_candidate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        promotion_module, "resolve_signing_context", lambda: (True, KEY_REF, SECRET)
    )
    registry = LearningArtifactRegistry(root_dir=str(tmp_path / "artifacts"))
    service = LearningPromotionService(registry=registry)
    artifact = registry.create_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="synthetic-run",
        source_step_ids=["synthetic-step"],
        created_by="test",
        payload={"rule_id": "safe-test"},
        metadata={"note": "original"},
    )
    path = registry.artifact_path(
        artifact_type=artifact.artifact_type,
        artifact_id=artifact.artifact_id,
        version=artifact.version,
    )
    return service, registry, artifact, path, path.with_suffix(".sig.json")


def test_signature_verifies_after_persistence_and_repeat_is_read_only(signed_candidate) -> None:
    service, _, artifact, path, sidecar = signed_candidate
    assert service._verify_or_sign_artifact(artifact=artifact).allowed
    loaded = LearningArtifact.model_validate_json(path.read_text(encoding="utf-8"))
    assert loaded.signature is not None
    assert json.loads(sidecar.read_text(encoding="utf-8"))["format"] == ARTIFACT_SIGNATURE_FORMAT
    assert verify_artifact(
        loaded, key_ref=KEY_REF, secret=SECRET, signature=loaded.signature.signature
    )
    before = path.read_bytes(), sidecar.read_bytes()
    assert service._verify_or_sign_artifact(artifact=artifact, allow_new=False).allowed
    assert (path.read_bytes(), sidecar.read_bytes()) == before


@pytest.mark.parametrize(
    "kind",
    ["payload", "metadata", "digest", "sidecar", "format", "missing_sidecar", "missing_embedded"],
)
def test_tampered_signature_or_artifact_is_not_resigned(signed_candidate, kind: str) -> None:
    service, _, artifact, path, sidecar = signed_candidate
    assert service._verify_or_sign_artifact(artifact=artifact).allowed
    raw = json.loads(path.read_bytes())
    if kind == "payload":
        raw["payload"]["rule_id"] = "tampered"
    elif kind == "metadata":
        raw["metadata"]["note"] = "tampered"
    elif kind == "digest":
        raw["digest"] = "0" * 64
    elif kind in {"sidecar", "format"}:
        record = json.loads(sidecar.read_bytes())
        record["signature" if kind == "sidecar" else "format"] = "invalid"
        sidecar.write_text(json.dumps(record), encoding="utf-8")
    elif kind == "missing_sidecar":
        sidecar.unlink()
    elif kind == "missing_embedded":
        raw["signature"] = None
    path.write_text(json.dumps(raw), encoding="utf-8")
    before = path.read_bytes(), sidecar.read_bytes() if sidecar.exists() else None
    decision = service._verify_or_sign_artifact(artifact=artifact)
    assert not decision.allowed
    assert decision.reason_code == "learning_signature_verification_failed"
    assert path.read_bytes() == before[0]
    assert (sidecar.read_bytes() if sidecar.exists() else None) == before[1]


@pytest.mark.parametrize("key_ref,secret", [("wrong-key", SECRET), (KEY_REF, "wrong-secret")])
def test_wrong_key_or_reference_does_not_replace_signature(
    signed_candidate, monkeypatch, key_ref, secret
) -> None:
    service, _, artifact, path, sidecar = signed_candidate
    assert service._verify_or_sign_artifact(artifact=artifact).allowed
    before = path.read_bytes(), sidecar.read_bytes()
    monkeypatch.setattr(
        promotion_module, "resolve_signing_context", lambda: (True, key_ref, secret)
    )
    assert not service._verify_or_sign_artifact(artifact=artifact).allowed
    assert (path.read_bytes(), sidecar.read_bytes()) == before


def test_both_signatures_removed_cannot_resign_at_staged_or_final_boundary(
    signed_candidate,
) -> None:
    service, _, artifact, path, sidecar = signed_candidate
    assert service._verify_or_sign_artifact(artifact=artifact).allowed
    data = json.loads(path.read_bytes())
    data["signature"] = None
    path.write_text(json.dumps(data), encoding="utf-8")
    sidecar.unlink()
    assert not service._verify_or_sign_artifact(artifact=artifact, allow_new=False).allowed
    assert not sidecar.exists()


def test_changed_payload_digest_cannot_be_signed_against_original_manifest(
    signed_candidate,
) -> None:
    service, _, artifact, path, sidecar = signed_candidate
    from aria.core.learning_artifacts.signing import artifact_payload_digest

    changed = artifact.model_copy(deep=True)
    changed.payload["rule_id"] = "tampered-before-signing"
    changed.digest = artifact_payload_digest(changed)
    path.write_text(changed.model_dump_json(indent=2), encoding="utf-8")
    assert not service._verify_or_sign_artifact(artifact=changed).allowed
    assert not sidecar.exists()


def _enter_canary(service, artifact, monkeypatch):
    from aria.core.learning_artifacts.governance import GovernanceDecision

    monkeypatch.setattr(
        LearningPromotionService,
        "validate_sandbox_runtime",
        lambda self: GovernanceDecision(True, "sandbox_runtime_validated", "ok", {}),
    )
    assert service.attach_judge_verdict(
        artifact=artifact,
        transition_id="judge-1",
        judge_accept=True,
        judge_score=98,
        reason_codes=["approved"],
    ).ok
    assert service.run_shadow(
        artifact=artifact, transition_id="shadow-1", context={"trigger": "synthetic"}
    ).ok
    assert service.prepare_pr(artifact=artifact, transition_id="pr-1").ok
    return service.enter_canary(
        artifact=artifact,
        transition_id="canary-1",
        eval_cases=[{"test_id": "case-1", "expected_outcome": "safe", "pass_criteria": "safe"}],
    )


def test_public_staged_transition_rejects_missing_signatures_without_resigning(
    signed_candidate, monkeypatch
) -> None:
    service, registry, artifact, path, sidecar = signed_candidate
    # The fixture payload needs the same expected outcome as the synthetic evaluation.
    artifact = registry.create_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="staged-run",
        source_step_ids=["step"],
        created_by="test",
        payload={"rule_id": "safe", "expected_outcome": "safe", "pass_criteria": "safe"},
    )
    path = registry.artifact_path(
        artifact_type=artifact.artifact_type,
        artifact_id=artifact.artifact_id,
        version=artifact.version,
    )
    sidecar = path.with_suffix(".sig.json")
    assert _enter_canary(service, artifact, monkeypatch).ok
    data = json.loads(path.read_bytes())
    data["signature"] = None
    path.write_text(json.dumps(data), encoding="utf-8")
    sidecar.unlink()
    result = service.promote_staged(artifact=artifact, transition_id="stage-1", rollout_percent=30)
    assert not result.ok and result.state == "canary"
    assert not sidecar.exists()
    assert (
        registry.get_rollout(artifact_id=artifact.artifact_id, version=artifact.version).state.value
        == "canary"
    )


def test_public_final_transition_rejects_tampering_and_keeps_staged_state(
    signed_candidate, monkeypatch
) -> None:
    service, registry, _, _, _ = signed_candidate
    artifact = registry.create_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="final-run",
        source_step_ids=["step"],
        created_by="test",
        payload={"rule_id": "safe", "expected_outcome": "safe", "pass_criteria": "safe"},
    )
    path = registry.artifact_path(
        artifact_type=artifact.artifact_type,
        artifact_id=artifact.artifact_id,
        version=artifact.version,
    )
    assert _enter_canary(service, artifact, monkeypatch).ok
    assert service.promote_staged(artifact=artifact, transition_id="stage-1", rollout_percent=30).ok
    data = json.loads(path.read_bytes())
    data["metadata"]["note"] = "tampered-after-canary"
    path.write_text(json.dumps(data), encoding="utf-8")
    before = path.with_suffix(".sig.json").read_bytes()
    result = service.promote_final(artifact=artifact, transition_id="promote-1")
    assert not result.ok and result.state == "staged"
    assert path.with_suffix(".sig.json").read_bytes() == before
    assert (
        registry.get_rollout(artifact_id=artifact.artifact_id, version=artifact.version).state.value
        == "staged"
    )


def test_valid_public_promotion_keeps_persisted_signature(signed_candidate, monkeypatch) -> None:
    service, registry, _, _, _ = signed_candidate
    artifact = registry.create_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="valid-final-run",
        source_step_ids=["step"],
        created_by="test",
        payload={"rule_id": "safe", "expected_outcome": "safe", "pass_criteria": "safe"},
    )
    path = registry.artifact_path(
        artifact_type=artifact.artifact_type,
        artifact_id=artifact.artifact_id,
        version=artifact.version,
    )
    assert _enter_canary(service, artifact, monkeypatch).ok
    sidecar = path.with_suffix(".sig.json")
    before = path.read_bytes(), sidecar.read_bytes()
    assert service.promote_staged(artifact=artifact, transition_id="stage-1", rollout_percent=30).ok
    result = service.promote_final(artifact=artifact, transition_id="promote-1")
    assert result.ok and result.state == "promoted"
    assert (path.read_bytes(), sidecar.read_bytes()) == before
