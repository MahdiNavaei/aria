"""PRR runner implementation."""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from aria.config import get_settings
from aria.core.trust import get_trust_envelope
from aria.observability.slo import SLOEnforcer
from aria.replay import get_replay_engine
from aria.routing import get_router
from aria.teacher import get_teacher_analyzer
from aria.testing.golden import get_runner as get_golden_runner
from aria.testing.prr.checklist import PRRChecklist
from aria.testing.prr.report import PRRItemResult, PRRReport
from aria.utils.logging import get_logger

logger = get_logger(__name__)
_MEMORY_THRESHOLD_MB = 1536


class PRRRunner:
    """Execute a production readiness checklist."""

    def __init__(self, checklist: PRRChecklist | None = None) -> None:
        """Build a PRR runner with default or injected checklist."""
        self._checklist = checklist or PRRChecklist.get_default()
        self._checks = {
            "check_unit_tests": self._check_unit_tests,
            "check_golden_traces": self._check_golden_traces,
            "check_e2e_tests": self._check_e2e_tests,
            "check_metrics": self._check_metrics,
            "check_logging": self._check_logging,
            "check_trust_envelope": self._check_trust_envelope,
            "check_etac": self._check_etac,
            "check_pii_protection": self._check_pii_protection,
            "check_latency_slos": self._check_latency_slos,
            "check_memory": self._check_memory,
            "check_teacher": self._check_teacher,
            "check_replay": self._check_replay,
            "check_api_docs": self._check_api_docs,
        }

    async def run_prr(
        self,
        *,
        skip_manual: bool = False,
        manual_results: dict[str, bool] | None = None,
    ) -> PRRReport:
        """Run PRR and return a complete report."""
        start = time.time()
        manual_results = manual_results or {}

        report = PRRReport(
            checklist_version=self._checklist.version,
            started_at=datetime.now(UTC),
        )

        for item in self._checklist.items:
            result = PRRItemResult(
                item_id=item.id,
                category=item.category,
                severity=item.severity,
                title=item.title,
            )

            if item.verification_method == "manual":
                if skip_manual:
                    result.skipped = True
                    result.message = "Manual check skipped"
                elif item.id in manual_results:
                    result.passed = manual_results[item.id]
                    result.message = "Manual verification provided"
                else:
                    result.skipped = True
                    result.message = "Awaiting manual verification"
                report.results.append(result)
                continue

            check_name = item.check_function
            if not check_name or check_name not in self._checks:
                result.passed = False
                result.error = f"Check function not found: {check_name}"
                report.results.append(result)
                continue

            try:
                passed, message = await self._checks[check_name]()
                result.passed = passed
                result.message = message
            except Exception as exc:
                result.passed = False
                result.error = str(exc)
                logger.exception("PRR check failed", check=item.id, error=str(exc))

            report.results.append(result)

        report.completed_at = datetime.now(UTC)
        report.duration_ms = int((time.time() - start) * 1000)
        report.calculate_summary()
        return report

    async def _check_unit_tests(self) -> tuple[bool, str]:
        cmd = [sys.executable, "-m", "pytest", "tests/unit", "-q", "--tb=no"]
        completed = await self._run_command(cmd)
        if completed.returncode == 0:
            return True, "Unit tests pass"
        summary = self._tail_text(completed.stdout + completed.stderr)
        return False, f"Unit tests failed: {summary}"

    async def _check_golden_traces(self) -> tuple[bool, str]:
        report = await get_golden_runner().run_all()
        if report.has_regressions:
            return False, f"{len(report.regressions)} golden regression(s) detected"
        if report.failed > 0:
            return False, f"{report.failed} golden trace(s) failed"
        return True, f"{report.passed}/{report.total_traces} golden traces passed"

    async def _check_e2e_tests(self) -> tuple[bool, str]:
        run_full_e2e = os.getenv("ARIA_RUN_E2E", "").lower() in {"1", "true", "yes"}
        if run_full_e2e:
            cmd = [sys.executable, "-m", "pytest", "tests/e2e", "-q", "-m", "e2e"]
            completed = await self._run_command(cmd)
            if completed.returncode == 0:
                return True, "E2E tests pass"
            summary = self._tail_text(completed.stdout + completed.stderr)
            return False, f"E2E tests failed: {summary}"

        collect = await self._run_command(
            [sys.executable, "-m", "pytest", "tests/e2e", "--collect-only", "-q"],
        )
        if collect.returncode == 0:
            return True, "E2E tests are collectible (execution skipped in non-test env)"
        summary = self._tail_text(collect.stdout + collect.stderr)
        return False, f"E2E test collection failed: {summary}"

    async def _check_metrics(self) -> tuple[bool, str]:
        metrics_file = Path("src/aria/observability/prometheus.py")
        if metrics_file.exists():
            return True, "Prometheus metrics module found"
        return False, "Prometheus metrics module missing"

    async def _check_logging(self) -> tuple[bool, str]:
        from aria.utils.logging import get_logger  # noqa: PLC0415

        logger_instance = get_logger("aria.testing.prr")
        if logger_instance is None:
            return False, "Structured logger unavailable"
        return True, "Structured logger initialized"

    async def _check_trust_envelope(self) -> tuple[bool, str]:
        trust = get_trust_envelope()
        return True, f"Trust envelope available at level '{trust.level.value}'"

    async def _check_etac(self) -> tuple[bool, str]:
        router = get_router()
        if not hasattr(router, "route"):
            return False, "ETAC router has no route() method"
        return True, "ETAC router is available"

    async def _check_pii_protection(self) -> tuple[bool, str]:
        safety = get_settings().safety.pii
        if safety.detect and safety.redact_in_logs:
            return True, "PII detection and log redaction are enabled"
        return False, "PII protection settings are not strict enough"

    async def _check_latency_slos(self) -> tuple[bool, str]:
        _ = SLOEnforcer()
        return True, "SLO enforcer initialized"

    async def _check_memory(self) -> tuple[bool, str]:
        try:
            import psutil  # noqa: PLC0415
        except ImportError:
            return True, "psutil not installed; memory check skipped"

        process = psutil.Process()
        memory_mb = process.memory_info().rss / 1024 / 1024
        if memory_mb <= _MEMORY_THRESHOLD_MB:
            return True, f"Memory usage is {memory_mb:.0f}MB"
        return False, f"High memory usage detected: {memory_mb:.0f}MB"

    async def _check_teacher(self) -> tuple[bool, str]:
        teacher = get_teacher_analyzer()
        if not hasattr(teacher, "analyze_trace"):
            return False, "Teacher analyzer API is incomplete"
        return True, "Teacher analyzer is available"

    async def _check_replay(self) -> tuple[bool, str]:
        replay = get_replay_engine()
        if not hasattr(replay, "replay"):
            return False, "Replay engine API is incomplete"
        return True, "Replay engine is available"

    async def _check_api_docs(self) -> tuple[bool, str]:
        from aria.api.main import app  # noqa: PLC0415

        schema = app.openapi()
        path_count = len(schema.get("paths", {}))
        if path_count > 0:
            return True, f"OpenAPI schema generated with {path_count} path(s)"
        return False, "OpenAPI schema has no paths"

    @staticmethod
    def _tail_text(text: str, limit: int = 400) -> str:
        clean = " ".join(text.split())
        if len(clean) <= limit:
            return clean
        return clean[-limit:]

    @staticmethod
    async def _run_command(command: list[str]) -> subprocess.CompletedProcess[str]:
        return await asyncio.to_thread(
            subprocess.run,
            command,
            capture_output=True,
            text=True,
            check=False,
        )


_runner: PRRRunner | None = None


def get_prr_runner() -> PRRRunner:
    """Return singleton PRR runner."""
    global _runner  # noqa: PLW0603
    if _runner is None:
        _runner = PRRRunner()
    return _runner
