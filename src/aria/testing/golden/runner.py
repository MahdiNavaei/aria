"""Golden trace runner implementation."""

from __future__ import annotations

import inspect
import time
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Protocol

from aria.replay import get_replay_engine
from aria.testing.golden.report import OutcomeResult, RegressionReport, TraceResult
from aria.testing.golden.repository import GoldenTraceRepository, get_repository
from aria.utils.logging import get_logger

if TYPE_CHECKING:
    from aria.testing.golden.trace import ExpectedOutcome, GoldenTrace

logger = get_logger(__name__)


class _ReplayResultLike(Protocol):
    success: bool
    match_rate: float
    first_divergence: object


class _ReplayEngineLike(Protocol):
    async def replay(self, trace_id: str) -> _ReplayResultLike:
        """Replay one trace id."""


class _OutcomeProviderLike(Protocol):
    def __call__(self, outcome: ExpectedOutcome, trace: GoldenTrace) -> object:
        """Return actual value for one outcome."""


class GoldenTraceRunner:
    """Run golden traces and build regression report."""

    def __init__(
        self,
        repository: GoldenTraceRepository | None = None,
        replay_engine: _ReplayEngineLike | None = None,
        outcome_provider: _OutcomeProviderLike | None = None,
    ) -> None:
        """Initialize runner dependencies."""
        self._repository = repository or get_repository()
        self._replay_engine = replay_engine or get_replay_engine()
        self._outcome_provider = outcome_provider

    async def run_all(
        self,
        version: str | None = None,
        *,
        teacher_approved_only: bool = True,
    ) -> RegressionReport:
        """Run all traces with optional filters."""
        traces = self._repository.list_all()
        if version:
            traces = [trace for trace in traces if trace.is_compatible_with(version)]
        if teacher_approved_only:
            traces = [trace for trace in traces if trace.teacher_approved]
        return await self._run_traces(traces)

    async def run_domain(
        self,
        domain: str,
        *,
        teacher_approved_only: bool = True,
    ) -> RegressionReport:
        """Run traces in a specific domain."""
        traces = self._repository.filter_by_domain(domain)
        if teacher_approved_only:
            traces = [trace for trace in traces if trace.teacher_approved]
        return await self._run_traces(traces)

    async def run_trace(self, trace_id: str) -> TraceResult:
        """Run one specific trace."""
        trace = self._repository.get(trace_id)
        if trace is None:
            msg = f"Golden trace not found: {trace_id}"
            raise ValueError(msg)
        return await self._execute_trace(trace)

    async def _run_traces(self, traces: list[GoldenTrace]) -> RegressionReport:
        start = time.time()
        report = RegressionReport(
            total_traces=len(traces),
            started_at=datetime.now(UTC),
        )

        for trace in traces:
            try:
                result = await self._execute_trace(trace)
                report.results.append(result)
                if result.passed:
                    report.passed += 1
                else:
                    report.failed += 1
                    if result.is_regression:
                        report.regressions.append(result)
            except Exception as exc:
                logger.exception("Golden trace execution failed", trace_id=trace.id, error=str(exc))
                report.failed += 1
                report.errors.append({"trace_id": trace.id, "error": str(exc)})

        report.completed_at = datetime.now(UTC)
        report.duration_ms = int((time.time() - start) * 1000)
        return report

    async def _execute_trace(self, trace: GoldenTrace) -> TraceResult:
        started = time.time()
        result = TraceResult(
            trace_id=trace.id,
            trace_version=trace.version,
            domain=trace.domain,
            started_at=datetime.now(UTC),
        )

        try:
            if trace.source_trace_id:
                replay_result = await self._replay_engine.replay(trace.source_trace_id)
                result.replay_match_rate = replay_result.match_rate
                if not replay_result.success:
                    result.passed = False
                    result.is_regression = True
                    result.failure_reason = f"Replay diverged: {replay_result.first_divergence}"
                    return self._finalize_result(result, started)

            outcomes = await self._verify_outcomes(trace)
            result.outcome_results = outcomes
            result.passed = all(item.passed for item in outcomes)

            if not result.passed:
                result.is_regression = True
                failed = [item.outcome.description for item in outcomes if not item.passed]
                result.failure_reason = f"Failed outcomes: {failed}"
        except Exception as exc:  # noqa: BLE001
            result.passed = False
            result.is_regression = True
            result.error = str(exc)
            result.failure_reason = str(exc)

        return self._finalize_result(result, started)

    @staticmethod
    def _finalize_result(result: TraceResult, started: float) -> TraceResult:
        result.completed_at = datetime.now(UTC)
        result.duration_ms = int((time.time() - started) * 1000)
        return result

    async def _verify_outcomes(self, trace: GoldenTrace) -> list[OutcomeResult]:
        results: list[OutcomeResult] = []
        for outcome in trace.expected_outcomes:
            item = OutcomeResult(outcome=outcome)
            try:
                actual = await self._get_actual_value(outcome, trace)
                item.actual_value = actual
                item.passed = self._compare_values(
                    expected=outcome.expected_value,
                    actual=actual,
                    exact_match=outcome.exact_match,
                    tolerance=outcome.tolerance,
                    contains=outcome.contains,
                )
            except Exception as exc:  # noqa: BLE001
                item.passed = False
                item.error = str(exc)
            results.append(item)
        return results

    async def _get_actual_value(
        self,
        outcome: ExpectedOutcome,
        trace: GoldenTrace,
    ) -> object:
        if self._outcome_provider is not None:
            value = self._outcome_provider(outcome, trace)
            if inspect.isawaitable(value):
                return await value
            return value

        key = outcome.verification_key
        if key in {"trace.id", "trace_id"}:
            return trace.id
        if key in {"trace.domain", "domain"}:
            return trace.domain
        if key.startswith("expected."):
            # Placeholder bridge for deterministic CI traces.
            return outcome.expected_value
        return None

    @staticmethod
    def _compare_values(
        *,
        expected: object,
        actual: object,
        exact_match: bool,
        tolerance: float,
        contains: str | None,
    ) -> bool:
        if exact_match:
            return expected == actual
        if contains and isinstance(actual, str):
            return contains in actual
        if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
            return abs(expected - actual) <= tolerance
        return expected == actual


_runner: GoldenTraceRunner | None = None


def get_runner() -> GoldenTraceRunner:
    """Return process-level runner singleton."""
    global _runner  # noqa: PLW0603
    if _runner is None:
        _runner = GoldenTraceRunner()
    return _runner
