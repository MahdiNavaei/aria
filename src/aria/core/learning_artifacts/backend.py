"""Registry backend abstraction for Phase 6.1 distributed-readiness."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from aria.core.learning_artifacts.models import (
    ArtifactType,
    LearningArtifact,
    RolloutSnapshot,
)
from aria.core.learning_artifacts.registry import LearningArtifactRegistry, OptimisticTransitionConflict


class RegistryBackend(Protocol):
    """Protocol shared by registry backend implementations."""

    def create_artifact(self, **kwargs: Any) -> LearningArtifact:  # noqa: ANN401
        """Create and persist one artifact version."""

    def transition(self, **kwargs: Any) -> RolloutSnapshot:  # noqa: ANN401
        """Apply one lifecycle transition."""

    def expected_artifact_digest(self, *, artifact_type: ArtifactType, artifact_id: str, version: int) -> str:
        """Return the registered payload digest of an immutable artifact version."""

    def get_rollout(self, *, artifact_id: str, version: int) -> RolloutSnapshot:
        """Fetch rollout snapshot for artifact/version."""

    def set_eval_report(self, *, artifact_id: str, version: int, report_path: str) -> RolloutSnapshot:
        """Attach latest eval report path."""

    def artifact_path(self, *, artifact_type: ArtifactType, artifact_id: str, version: int) -> Path:
        """Return persisted artifact path."""

    def rollout_path(self, artifact_id: str) -> Path:
        """Return rollout snapshot path."""


@dataclass(slots=True)
class FilesystemRegistryBackend:
    """Filesystem backend adapter (default) preserving current behavior."""

    registry: LearningArtifactRegistry

    def create_artifact(self, **kwargs: Any) -> LearningArtifact:  # noqa: ANN401
        return self.registry.create_artifact(**kwargs)

    def transition(self, **kwargs: Any) -> RolloutSnapshot:  # noqa: ANN401
        return self.registry.transition(**kwargs)

    def expected_artifact_digest(self, *, artifact_type: ArtifactType, artifact_id: str, version: int) -> str:
        return self.registry.expected_artifact_digest(artifact_type=artifact_type, artifact_id=artifact_id, version=version)

    def get_rollout(self, *, artifact_id: str, version: int) -> RolloutSnapshot:
        return self.registry.get_rollout(artifact_id=artifact_id, version=version)

    def set_eval_report(self, *, artifact_id: str, version: int, report_path: str) -> RolloutSnapshot:
        return self.registry.set_eval_report(artifact_id=artifact_id, version=version, report_path=report_path)

    def artifact_path(self, *, artifact_type: ArtifactType, artifact_id: str, version: int) -> Path:
        return self.registry.artifact_path(artifact_type=artifact_type, artifact_id=artifact_id, version=version)

    def rollout_path(self, artifact_id: str) -> Path:
        return self.registry.rollout_path(artifact_id)


class MemoryOptimisticRegistryBackend:
    """Optional optimistic backend for deterministic multi-worker conflict tests."""

    def __init__(self, *, root_dir: str | None = None) -> None:
        base_dir = str(root_dir).strip() if root_dir is not None else ""
        if not base_dir:
            base_dir = str(Path.cwd() / "artifacts" / "memory_backend")
        self._registry = LearningArtifactRegistry(root_dir=base_dir)

    def create_artifact(self, **kwargs: Any) -> LearningArtifact:  # noqa: ANN401
        return self._registry.create_artifact(**kwargs)

    def transition(self, **kwargs: Any) -> RolloutSnapshot:  # noqa: ANN401
        # Explicitly require expected_sequence to exercise optimistic conflict handling.
        expected_sequence = kwargs.get("expected_sequence")
        if expected_sequence is None:
            rollout = self._registry.get_rollout(
                artifact_id=str(kwargs["artifact_id"]),
                version=int(kwargs["version"]),
            )
            kwargs["expected_sequence"] = len(rollout.transitions)
        try:
            return self._registry.transition(**kwargs)
        except OptimisticTransitionConflict as exc:
            msg = f"memory_optimistic_conflict:{exc}"
            raise OptimisticTransitionConflict(msg) from exc

    def expected_artifact_digest(self, *, artifact_type: ArtifactType, artifact_id: str, version: int) -> str:
        return self._registry.expected_artifact_digest(artifact_type=artifact_type, artifact_id=artifact_id, version=version)

    def get_rollout(self, *, artifact_id: str, version: int) -> RolloutSnapshot:
        return self._registry.get_rollout(artifact_id=artifact_id, version=version)

    def set_eval_report(self, *, artifact_id: str, version: int, report_path: str) -> RolloutSnapshot:
        return self._registry.set_eval_report(artifact_id=artifact_id, version=version, report_path=report_path)

    def artifact_path(self, *, artifact_type: ArtifactType, artifact_id: str, version: int) -> Path:
        return self._registry.artifact_path(artifact_type=artifact_type, artifact_id=artifact_id, version=version)

    def rollout_path(self, artifact_id: str) -> Path:
        return self._registry.rollout_path(artifact_id)


def build_registry_backend(*, mode: str, root_dir: str) -> RegistryBackend:
    """Construct registry backend by configured mode."""

    normalized = str(mode or "filesystem").strip().lower()
    if normalized == "memory_optimistic":
        return MemoryOptimisticRegistryBackend(root_dir=root_dir)
    return FilesystemRegistryBackend(registry=LearningArtifactRegistry(root_dir=root_dir))
