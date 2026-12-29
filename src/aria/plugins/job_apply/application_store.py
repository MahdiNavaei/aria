"""Application Result Persistence.

Stores ApplicationResult objects as JSON files in the applications directory.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aria.config import get_settings
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ApplicationStore:
    """Persist and retrieve application results."""

    def __init__(self, directory: str | Path | None = None) -> None:
        settings = get_settings().job_apply
        self._dir = Path(directory or settings.applications_dir)
        self._dir.mkdir(parents=True, exist_ok=True)

    def save(self, result: dict[str, Any]) -> str:
        """Save an application result. Returns the filename."""
        timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        job_id = result.get("job_id", "unknown")[:20]
        filename = f"{timestamp}_{job_id}.json"
        filepath = self._dir / filename

        filepath.write_text(
            json.dumps(result, indent=2, default=str, ensure_ascii=False),
            encoding="utf-8",
        )

        logger.info("Application result saved", path=str(filepath))
        return filename

    def list_all(self, limit: int = 50) -> list[dict[str, Any]]:
        """List all application results, newest first."""
        results = []
        files = sorted(self._dir.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True)

        for filepath in files[:limit]:
            try:
                data = json.loads(filepath.read_text(encoding="utf-8"))
                data["_filename"] = filepath.name
                results.append(data)
            except (json.JSONDecodeError, OSError) as exc:
                logger.debug("Failed to load application result", path=str(filepath), error=str(exc))

        return results

    def get(self, filename: str) -> dict[str, Any] | None:
        """Get a single application result by filename."""
        filepath = self._dir / filename
        if not filepath.exists():
            return None
        try:
            return json.loads(filepath.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None
