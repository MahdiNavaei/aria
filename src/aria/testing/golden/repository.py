"""Golden trace repository management."""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path

from aria.core.artifacts.schemas.trace import StepOutcome
from aria.core.artifacts.schemas.trace_store import TraceStore
from aria.testing.golden.trace import ExpectedOutcome, GoldenTrace, OutcomeType, TraceStep
from aria.utils.logging import get_logger

logger = get_logger(__name__)


def _default_base_path() -> Path:
    override = os.getenv("ARIA_GOLDEN_TRACES_PATH")
    if override:
        return Path(override)
    return Path(__file__).resolve().parents[4] / "golden_traces"


class GoldenTraceRepository:
    """Load, query, and persist golden traces from the filesystem."""

    def __init__(self, base_path: str | Path | None = None) -> None:
        """Initialize repository with optional filesystem base path."""
        self._base_path = Path(base_path) if base_path else _default_base_path()
        self._traces: dict[str, GoldenTrace] = {}
        self._loaded = False

    def load_all(self) -> int:
        """Load all traces from repository path."""
        self._traces.clear()
        if not self._base_path.exists():
            self._loaded = True
            logger.info("Golden trace repository path not found", path=str(self._base_path))
            return 0

        count = 0
        for yaml_file in sorted(self._base_path.rglob("*.yaml")):
            try:
                trace = GoldenTrace.from_yaml(yaml_file)
                self._traces[trace.id] = trace
                count += 1
            except Exception as exc:
                logger.exception("Failed to load golden trace", file=str(yaml_file), error=str(exc))

        self._loaded = True
        logger.info("Golden traces loaded", count=count, base_path=str(self._base_path))
        return count

    def _ensure_loaded(self) -> None:
        if not self._loaded:
            self.load_all()

    def get(self, trace_id: str) -> GoldenTrace | None:
        """Get one trace by id."""
        self._ensure_loaded()
        return self._traces.get(trace_id)

    def list_all(self) -> list[GoldenTrace]:
        """Return all traces."""
        self._ensure_loaded()
        return list(self._traces.values())

    def filter_by_domain(self, domain: str) -> list[GoldenTrace]:
        """Return traces in a domain."""
        return [trace for trace in self.list_all() if trace.domain == domain]

    def filter_by_tags(self, tags: list[str]) -> list[GoldenTrace]:
        """Return traces containing any of the requested tags."""
        wanted = set(tags)
        return [trace for trace in self.list_all() if wanted.intersection(trace.tags)]

    def filter_teacher_approved(self) -> list[GoldenTrace]:
        """Return teacher-approved traces only."""
        return [trace for trace in self.list_all() if trace.teacher_approved]

    def get_compatible(self, version: str) -> list[GoldenTrace]:
        """Return traces compatible with the given version."""
        return [trace for trace in self.list_all() if trace.is_compatible_with(version)]

    def add_trace(self, trace: GoldenTrace) -> None:
        """Store a new trace in-memory and on disk."""
        self._traces[trace.id] = trace
        domain_path = self._base_path / trace.domain
        domain_path.mkdir(parents=True, exist_ok=True)
        file_path = domain_path / f"{trace.id}.yaml"
        trace.to_yaml(file_path)
        logger.info("Golden trace added", trace_id=trace.id, path=str(file_path))

    def promote_from_execution(
        self,
        trace_id: str,
        version: str,
        teacher_feedback_id: str | None = None,
        trace_store: TraceStore | None = None,
    ) -> GoldenTrace | None:
        """Promote a successful execution trace into a golden trace."""
        store = trace_store or TraceStore()
        execution_trace = store.load(trace_id)
        if execution_trace is None:
            logger.error("Execution trace not found for promotion", trace_id=trace_id)
            return None

        steps: list[TraceStep] = [
            TraceStep(
                step_index=step.step_index,
                capability=step.input.capability,
                parameters=step.input.parameters,
                expected_success=step.output.outcome == StepOutcome.SUCCESS,
            )
            for step in execution_trace.steps
        ]

        golden = GoldenTrace(
            id=f"golden_{trace_id}_{version.replace('.', '_')}",
            version=version,
            min_compatible_version=version,
            domain=execution_trace.domain,
            description=f"Promoted from execution trace {trace_id}",
            tags=["promoted"],
            teacher_approved=teacher_feedback_id is not None,
            teacher_feedback_id=teacher_feedback_id,
            approved_at=datetime.now(UTC) if teacher_feedback_id else None,
            approved_by="teacher" if teacher_feedback_id else None,
            steps=steps,
            expected_outcomes=[
                ExpectedOutcome(
                    outcome_type=OutcomeType.TASK_COMPLETED,
                    description="Execution completed successfully",
                    verification_key="expected.status",
                    expected_value="completed",
                    exact_match=True,
                ),
            ],
            source_trace_id=trace_id,
        )
        self.add_trace(golden)
        return golden


_repository: GoldenTraceRepository | None = None


def get_repository() -> GoldenTraceRepository:
    """Return process-level golden trace repository singleton."""
    global _repository  # noqa: PLW0603
    if _repository is None:
        _repository = GoldenTraceRepository()
    return _repository
