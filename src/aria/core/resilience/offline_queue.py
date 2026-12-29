"""Offline queue for durable actions."""

from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Callable

from aria.core.resilience import get_resilience_config
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class QueuePriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


@dataclass
class OfflineAction:
    action_id: str
    action_type: str
    payload: dict[str, Any]
    created_at: datetime
    priority: QueuePriority = QueuePriority.NORMAL
    expires_at: datetime | None = None


class OfflineQueue:
    """SQLite-backed offline queue."""

    def __init__(self) -> None:
        config = get_resilience_config().get("resilience", {}).get("offline_queue", {})
        storage = config.get("storage", {})
        path = storage.get("path", "~/.aria/offline_queue.db")
        self._db_path = Path(path).expanduser()
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self._db_path)
        self._conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS offline_queue (
                action_id TEXT PRIMARY KEY,
                action_type TEXT NOT NULL,
                payload TEXT NOT NULL,
                created_at TEXT NOT NULL,
                priority TEXT NOT NULL,
                expires_at TEXT
            )
            """,
        )
        self._conn.commit()

    def enqueue(
        self,
        action_id: str,
        action_type: str,
        payload: dict[str, Any],
        priority: QueuePriority = QueuePriority.NORMAL,
        ttl_hours: int | None = None,
    ) -> None:
        expires_at = None
        if ttl_hours:
            expires_at = datetime.now(UTC) + timedelta(hours=ttl_hours)
        self._conn.execute(
            """
            INSERT OR REPLACE INTO offline_queue
            (action_id, action_type, payload, created_at, priority, expires_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                action_id,
                action_type,
                json_dump(payload),
                datetime.now(UTC).isoformat(),
                priority.value,
                expires_at.isoformat() if expires_at else None,
            ),
        )
        self._conn.commit()

    def dequeue(self) -> OfflineAction | None:
        self._cleanup_expired()
        cursor = self._conn.execute(
            """
            SELECT * FROM offline_queue
            ORDER BY
              CASE priority
                WHEN 'critical' THEN 0
                WHEN 'high' THEN 1
                WHEN 'normal' THEN 2
                ELSE 3
              END,
              created_at ASC
            LIMIT 1
            """,
        )
        row = cursor.fetchone()
        if not row:
            return None
        self._conn.execute("DELETE FROM offline_queue WHERE action_id = ?", (row["action_id"],))
        self._conn.commit()
        return OfflineAction(
            action_id=row["action_id"],
            action_type=row["action_type"],
            payload=json_load(row["payload"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            priority=QueuePriority(row["priority"]),
            expires_at=datetime.fromisoformat(row["expires_at"]) if row["expires_at"] else None,
        )

    def _cleanup_expired(self) -> None:
        now = datetime.now(UTC).isoformat()
        self._conn.execute(
            "DELETE FROM offline_queue WHERE expires_at IS NOT NULL AND expires_at < ?",
            (now,),
        )
        self._conn.commit()

    def process(
        self,
        handler: Callable[[OfflineAction], bool],
        max_batch: int = 5,
        delay_seconds: float = 2.0,
    ) -> int:
        processed = 0
        for _ in range(max_batch):
            action = self.dequeue()
            if not action:
                break
            success = False
            try:
                success = handler(action)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Offline action failed", error=str(exc), action_id=action.action_id)
            if not success:
                self.enqueue(
                    action_id=action.action_id,
                    action_type=action.action_type,
                    payload=action.payload,
                    priority=action.priority,
                )
            processed += 1
            time.sleep(delay_seconds)
        return processed


def json_dump(payload: dict[str, Any]) -> str:
    import json

    return json.dumps(payload, ensure_ascii=False)


def json_load(payload: str) -> dict[str, Any]:
    import json

    return json.loads(payload)


_queue: OfflineQueue | None = None


def get_offline_queue() -> OfflineQueue:
    global _queue  # noqa: PLW0603
    if _queue is None:
        _queue = OfflineQueue()
    return _queue
