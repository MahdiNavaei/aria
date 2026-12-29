"""State checkpointing utilities."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from aria.core.resilience import get_resilience_config
from aria.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class Checkpoint:
    checkpoint_id: str
    created_at: datetime
    payload: dict[str, Any]


class CheckpointManager:
    """Checkpoint manager with memory and disk tiers."""

    def __init__(self) -> None:
        config = get_resilience_config().get("resilience", {}).get("checkpointing", {})
        storage = config.get("storage", {})
        self._max_in_memory = int(storage.get("primary", {}).get("max_checkpoints", 10))
        secondary = storage.get("secondary", {})
        self._disk_path = Path(secondary.get("path", "~/.aria/checkpoints")).expanduser()
        self._disk_path.mkdir(parents=True, exist_ok=True)
        self._memory: list[Checkpoint] = []

    def save(self, payload: dict[str, Any]) -> Checkpoint:
        """Save a checkpoint."""
        checkpoint = Checkpoint(
            checkpoint_id=str(uuid4()),
            created_at=datetime.now(UTC),
            payload=payload,
        )
        self._memory.append(checkpoint)
        if len(self._memory) > self._max_in_memory:
            self._memory.pop(0)
        self._save_to_disk(checkpoint)
        return checkpoint

    def load_latest(self) -> Checkpoint | None:
        """Load latest checkpoint (memory first, then disk)."""
        if self._memory:
            return self._memory[-1]
        return self._load_latest_from_disk()

    def _save_to_disk(self, checkpoint: Checkpoint) -> None:
        path = self._disk_path / f"{checkpoint.checkpoint_id}.json"
        payload = {
            "checkpoint_id": checkpoint.checkpoint_id,
            "created_at": checkpoint.created_at.isoformat(),
            "payload": checkpoint.payload,
        }
        try:
            path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except OSError as exc:
            logger.warning("Failed to write checkpoint", error=str(exc))

    def _load_latest_from_disk(self) -> Checkpoint | None:
        files = sorted(self._disk_path.glob("*.json"), key=lambda p: p.stat().st_mtime)
        if not files:
            return None
        latest = files[-1]
        try:
            data = json.loads(latest.read_text(encoding="utf-8"))
            return Checkpoint(
                checkpoint_id=data["checkpoint_id"],
                created_at=datetime.fromisoformat(data["created_at"]),
                payload=data["payload"],
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to load checkpoint", error=str(exc))
            return None


_checkpoint_manager: CheckpointManager | None = None


def get_checkpoint_manager() -> CheckpointManager:
    global _checkpoint_manager  # noqa: PLW0603
    if _checkpoint_manager is None:
        _checkpoint_manager = CheckpointManager()
    return _checkpoint_manager
