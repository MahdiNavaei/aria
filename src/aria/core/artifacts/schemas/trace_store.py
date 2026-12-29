"""Persistent storage for execution traces."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from aria.core.artifacts.schemas.trace import ExecutionTrace, StepOutcome
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class TraceStore:
    """Immutable JSON storage for execution traces."""

    def __init__(self, base_path: str = "data/artifacts/traces") -> None:
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        self._index: dict[str, str] = {}
        self._load_index()

    def _load_index(self) -> None:
        index_path = self.base_path / "trace_index.json"
        if not index_path.exists():
            return
        try:
            self._index = json.loads(index_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to load trace index", error=str(exc))

    def _save_index(self) -> None:
        index_path = self.base_path / "trace_index.json"
        index_path.write_text(json.dumps(self._index, indent=2), encoding="utf-8")

    def save(self, trace: ExecutionTrace) -> str:
        if not trace.content_hash:
            trace.complete(trace.final_outcome or StepOutcome.SUCCESS)
        date_str = trace.started_at.strftime("%Y%m%d")
        short_hash = (trace.content_hash or "00000000")[:8]
        filename = f"trace__{trace.domain}__{date_str}__{short_hash}.json"
        file_path = self.base_path / trace.domain / filename
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(
            json.dumps(trace.model_dump(mode="json"), indent=2, default=str),
            encoding="utf-8",
        )
        self._index[trace.trace_id] = str(file_path)
        self._save_index()
        logger.info("Trace saved", trace_id=trace.trace_id, path=str(file_path))
        return str(file_path)

    def load(self, trace_id: str) -> ExecutionTrace | None:
        file_path = self._index.get(trace_id)
        if not file_path:
            return None
        path = Path(file_path)
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        return ExecutionTrace.model_validate(data)

    def get_recent(self, domain: str | None = None, limit: int = 20) -> list[ExecutionTrace]:
        search = self.base_path / domain if domain else self.base_path
        if not search.exists():
            return []
        files = sorted(
            search.rglob("trace__*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        results: list[ExecutionTrace] = []
        for fp in files[:limit]:
            try:
                data = json.loads(fp.read_text(encoding="utf-8"))
                results.append(ExecutionTrace.model_validate(data))
            except Exception:  # noqa: BLE001
                continue
        return results

    def find_similar(
        self,
        domain: str,
        goal_pattern: str,
        limit: int = 10,
    ) -> list[ExecutionTrace]:
        """Find traces with goals matching a regex pattern in a domain."""
        import re  # noqa: PLC0415

        base = Path(self.base_path)
        if not base.exists():
            return []

        try:
            pattern = re.compile(goal_pattern, re.IGNORECASE)
        except re.error:
            return []

        results: list[ExecutionTrace] = []
        for fp in base.rglob("trace__*.json"):
            try:
                data = json.loads(fp.read_text(encoding="utf-8"))
                trace = ExecutionTrace.model_validate(data)
                if trace.domain == domain and pattern.search(trace.goal):
                    results.append(trace)
                    if len(results) >= limit:
                        break
            except Exception:  # noqa: BLE001
                continue

        return results
