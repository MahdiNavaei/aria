"""Content-addressed artifact store with lifecycle management."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ArtifactType(str, Enum):
    SKILL = "skill"
    POLICY = "policy"
    UIREF = "ui_ref"
    SNAPSHOT = "snapshot"
    OBSERVATION = "observation"


class ArtifactStatus(str, Enum):
    LEARNED = "learned"
    VALIDATED = "validated"
    STABLE = "stable"


class ArtifactMetadata(BaseModel):
    """Metadata for a stored artifact."""

    artifact_id: str
    artifact_type: ArtifactType
    content_hash: str
    status: ArtifactStatus
    scope: str
    domain: str | None = None
    version: int
    created_at: str
    updated_at: str
    use_count: int
    success_count: int
    source: str


class ArtifactStore:
    """Content-addressed artifact store with SHA-256 naming.

    Naming convention::

        {type}__{semantic}__{date}__{shorthash}.yaml
    """

    def __init__(self, base_path: str = "data/artifacts") -> None:
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        self._index: dict[str, ArtifactMetadata] = {}
        self._load_index()

    # ------------------------------------------------------------------
    # Index persistence
    # ------------------------------------------------------------------

    def _load_index(self) -> None:
        index_path = self.base_path / "index.json"
        if not index_path.exists():
            return
        try:
            data = json.loads(index_path.read_text(encoding="utf-8"))
            for key, meta in data.items():
                self._index[key] = ArtifactMetadata(**meta)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to load artifact index", error=str(exc))

    def _save_index(self) -> None:
        index_path = self.base_path / "index.json"
        data = {k: v.model_dump() for k, v in self._index.items()}
        index_path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

    # ------------------------------------------------------------------
    # Hashing / path generation
    # ------------------------------------------------------------------

    @staticmethod
    def compute_hash(content: Any) -> str:
        """Compute SHA-256 of *content*."""
        if isinstance(content, dict):
            raw = json.dumps(content, sort_keys=True)
        elif isinstance(content, bytes):
            return hashlib.sha256(content).hexdigest()
        else:
            raw = str(content)
        return hashlib.sha256(raw.encode()).hexdigest()

    def _generate_path(
        self,
        artifact_type: ArtifactType,
        semantic_name: str,
        content_hash: str,
        scope: str = "global",
        domain: str | None = None,
    ) -> Path:
        date_str = datetime.now(UTC).strftime("%Y%m%d")
        short_hash = content_hash[:8]
        clean = semantic_name.lower().replace(" ", "_").replace("-", "_")
        filename = f"{artifact_type.value}__{clean}__{date_str}__{short_hash}.yaml"
        sub = domain if domain else scope
        return self.base_path / artifact_type.value / "v1" / sub / filename

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    async def store(
        self,
        artifact_type: ArtifactType,
        artifact_id: str,
        content: dict[str, Any],
        semantic_name: str,
        scope: str = "global",
        domain: str | None = None,
        source: str = "learning",
    ) -> ArtifactMetadata:
        """Store an artifact with content-addressed naming."""
        import yaml  # noqa: PLC0415

        content_hash = self.compute_hash(content)
        path = self._generate_path(artifact_type, semantic_name, content_hash, scope, domain)
        path.parent.mkdir(parents=True, exist_ok=True)

        existing = self._index.get(artifact_id)
        version = (existing.version + 1) if existing else 1
        now = datetime.now(UTC).isoformat()

        metadata = ArtifactMetadata(
            artifact_id=artifact_id,
            artifact_type=artifact_type,
            content_hash=content_hash,
            status=ArtifactStatus.LEARNED,
            scope=scope,
            domain=domain,
            version=version,
            created_at=existing.created_at if existing else now,
            updated_at=now,
            use_count=existing.use_count if existing else 0,
            success_count=existing.success_count if existing else 0,
            source=source,
        )

        full_content = {"_metadata": metadata.model_dump(mode="json"), **content}
        path.write_text(
            yaml.dump(full_content, allow_unicode=True, default_flow_style=False),
            encoding="utf-8",
        )

        self._index[artifact_id] = metadata
        self._save_index()

        logger.info(
            "Artifact stored",
            artifact_id=artifact_id,
            type=artifact_type.value,
            hash=content_hash[:8],
            path=str(path),
        )
        return metadata

    async def load(self, artifact_id: str) -> tuple[dict[str, Any], ArtifactMetadata] | None:
        """Load artifact by ID."""
        import yaml  # noqa: PLC0415

        metadata = self._index.get(artifact_id)
        if not metadata:
            return None
        short = metadata.content_hash[:8]
        for path in self.base_path.rglob("*.yaml"):
            if short in path.name:
                raw = yaml.safe_load(path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    raw.pop("_metadata", None)
                    return raw, metadata
        return None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    _VALID_PROMOTIONS: dict[ArtifactStatus, list[ArtifactStatus]] = {
        ArtifactStatus.LEARNED: [ArtifactStatus.VALIDATED],
        ArtifactStatus.VALIDATED: [ArtifactStatus.STABLE, ArtifactStatus.LEARNED],
        ArtifactStatus.STABLE: [ArtifactStatus.VALIDATED],
    }

    async def promote(self, artifact_id: str, new_status: ArtifactStatus) -> bool:
        metadata = self._index.get(artifact_id)
        if not metadata:
            return False
        if new_status not in self._VALID_PROMOTIONS.get(metadata.status, []):
            logger.warning(
                "Invalid promotion",
                artifact_id=artifact_id,
                current=metadata.status.value,
                requested=new_status.value,
            )
            return False
        metadata.status = new_status
        metadata.updated_at = datetime.now(UTC).isoformat()
        self._index[artifact_id] = metadata
        self._save_index()
        logger.info("Artifact promoted", artifact_id=artifact_id, new_status=new_status.value)
        return True

    async def record_use(self, artifact_id: str, success: bool) -> None:
        metadata = self._index.get(artifact_id)
        if not metadata:
            return
        metadata.use_count += 1
        if success:
            metadata.success_count += 1
        metadata.updated_at = datetime.now(UTC).isoformat()
        if (
            metadata.status == ArtifactStatus.LEARNED
            and metadata.use_count >= 5
            and metadata.success_count / max(1, metadata.use_count) >= 0.8
        ):
            await self.promote(artifact_id, ArtifactStatus.VALIDATED)
        self._index[artifact_id] = metadata
        self._save_index()

    async def verify_integrity(self, artifact_id: str) -> bool:
        result = await self.load(artifact_id)
        if not result:
            return False
        content, metadata = result
        return self.compute_hash(content) == metadata.content_hash

    def list_metadata(self) -> list[ArtifactMetadata]:
        """Return all artifact metadata records."""
        return list(self._index.values())


# ------------------------------------------------------------------
# Singleton
# ------------------------------------------------------------------

_artifact_store: ArtifactStore | None = None


def get_artifact_store() -> ArtifactStore:
    global _artifact_store  # noqa: PLW0603
    if _artifact_store is None:
        try:
            from aria.config import get_settings  # noqa: PLC0415

            base = get_settings().learning.artifacts_dir
        except Exception:  # noqa: BLE001
            base = "data/artifacts"
        _artifact_store = ArtifactStore(base)
    return _artifact_store
