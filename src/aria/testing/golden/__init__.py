"""Golden traces for regression testing."""

from aria.testing.golden.report import OutcomeResult, RegressionReport, TraceResult
from aria.testing.golden.repository import GoldenTraceRepository, get_repository
from aria.testing.golden.runner import GoldenTraceRunner, get_runner
from aria.testing.golden.trace import ExpectedOutcome, GoldenTrace, TraceStep

__all__ = [
    "ExpectedOutcome",
    "GoldenTrace",
    "GoldenTraceRepository",
    "GoldenTraceRunner",
    "OutcomeResult",
    "RegressionReport",
    "TraceResult",
    "TraceStep",
    "get_repository",
    "get_runner",
]
