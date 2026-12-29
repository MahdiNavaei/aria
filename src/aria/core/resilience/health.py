"""Health monitoring and self-healing."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Callable
from uuid import uuid4

from pydantic import BaseModel, Field

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class HealthStatus(str, Enum):
    """Health status levels."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class ComponentType(str, Enum):
    """Types of monitored components."""

    SERVICE = "service"
    PROCESS = "process"
    RESOURCE = "resource"
    MODEL = "model"
    CONNECTION = "connection"


class HealthCheckResult(BaseModel):
    """Result of a health check."""

    check_id: str = Field(default_factory=lambda: str(uuid4()))
    component_name: str
    component_type: ComponentType
    status: HealthStatus
    checked_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    latency_ms: float | None = None
    error: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)
    success_rate: float | None = None
    avg_latency_ms: float | None = None


class RecoveryAction(str, Enum):
    RESTART = "restart"
    RECONNECT = "reconnect"
    CLEAR_CACHE = "clear_cache"
    FALLBACK = "fallback"
    ALERT = "alert"
    SCALE_UP = "scale_up"
    SCALE_DOWN = "scale_down"


class RecoveryPlan(BaseModel):
    component_name: str
    actions: list[RecoveryAction]
    max_attempts: int = 3
    backoff_seconds: float = 5.0
    escalate_after_failures: int = 2


class RecoveryAttempt(BaseModel):
    attempt_id: str = Field(default_factory=lambda: str(uuid4()))
    component_name: str
    action: RecoveryAction
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    success: bool = False
    error: str | None = None


class HealthMonitor:
    """Monitors component health and triggers recovery."""

    def __init__(self, check_interval_seconds: float = 30.0) -> None:
        self._check_interval = check_interval_seconds
        self._running = False
        self._task: asyncio.Task | None = None
        self._checks: dict[str, Callable[[], HealthCheckResult]] = {}
        self._recovery_plans: dict[str, RecoveryPlan] = {}
        self._recovery_handlers: dict[RecoveryAction, Callable[[str], bool]] = {}
        self._status: dict[str, HealthStatus] = {}
        self._history: dict[str, list[HealthCheckResult]] = {}
        self._recovery_attempts: list[RecoveryAttempt] = []
        self._consecutive_failures: dict[str, int] = {}

    def register_check(
        self,
        name: str,
        component_type: ComponentType,
        check_func: Callable[[], HealthCheckResult],
        recovery_plan: RecoveryPlan | None = None,
    ) -> None:
        self._checks[name] = check_func
        self._history[name] = []
        self._consecutive_failures[name] = 0
        self._status[name] = HealthStatus.UNKNOWN
        if recovery_plan:
            self._recovery_plans[name] = recovery_plan
        logger.info("Registered health check", name=name, component_type=component_type)

    def register_recovery_handler(
        self,
        action: RecoveryAction,
        handler: Callable[[str], bool],
    ) -> None:
        self._recovery_handlers[action] = handler

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._monitor_loop())
        logger.info("Health monitor started")

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                logger.debug("Health monitor task cancelled")
        logger.info("Health monitor stopped")

    async def _monitor_loop(self) -> None:
        while self._running:
            try:
                await self._run_all_checks()
                await asyncio.sleep(self._check_interval)
            except asyncio.CancelledError:
                break
            except Exception as exc:  # noqa: BLE001
                logger.error("Health monitor error", error=str(exc))
                await asyncio.sleep(self._check_interval)

    async def _run_all_checks(self) -> None:
        for name, check_func in self._checks.items():
            try:
                result = await self._run_check(name, check_func)
                await self._process_result(name, result)
            except Exception as exc:  # noqa: BLE001
                logger.error("Health check failed", name=name, error=str(exc))
                await self._process_result(
                    name,
                    HealthCheckResult(
                        component_name=name,
                        component_type=ComponentType.SERVICE,
                        status=HealthStatus.UNKNOWN,
                        error=str(exc),
                    ),
                )

    async def _run_check(
        self,
        name: str,
        check_func: Callable[[], HealthCheckResult],
    ) -> HealthCheckResult:
        start = datetime.now(UTC)
        if asyncio.iscoroutinefunction(check_func):
            result = await check_func()
        else:
            result = check_func()
        result.latency_ms = (datetime.now(UTC) - start).total_seconds() * 1000
        return result

    async def _process_result(self, name: str, result: HealthCheckResult) -> None:
        self._history[name].append(result)
        if len(self._history[name]) > 100:
            self._history[name].pop(0)

        old_status = self._status.get(name, HealthStatus.UNKNOWN)
        self._status[name] = result.status
        if result.status == HealthStatus.UNHEALTHY:
            self._consecutive_failures[name] = self._consecutive_failures.get(name, 0) + 1
        else:
            self._consecutive_failures[name] = 0

        if old_status != result.status:
            log_fn = logger.warning if result.status == HealthStatus.UNHEALTHY else logger.info
            log_fn("Health status changed", name=name, old=old_status, new=result.status)

        if result.status == HealthStatus.UNHEALTHY:
            await self._trigger_recovery(name)

    async def _trigger_recovery(self, name: str) -> None:
        plan = self._recovery_plans.get(name)
        if not plan:
            logger.warning("No recovery plan", name=name)
            return

        failures = self._consecutive_failures.get(name, 0)
        if failures > plan.max_attempts:
            logger.error("Max recovery attempts exceeded", name=name, attempts=failures)
            if failures > plan.escalate_after_failures:
                await self._escalate(name)
            return

        for action in plan.actions:
            success = await self._execute_recovery(name, action)
            if success:
                self._consecutive_failures[name] = 0
                return
            await asyncio.sleep(plan.backoff_seconds)

        logger.warning("All recovery actions failed", name=name)

    async def _execute_recovery(self, name: str, action: RecoveryAction) -> bool:
        handler = self._recovery_handlers.get(action)
        if not handler:
            logger.warning("No handler for recovery action", action=action)
            return False
        attempt = RecoveryAttempt(component_name=name, action=action)
        try:
            if asyncio.iscoroutinefunction(handler):
                success = await handler(name)
            else:
                success = handler(name)
            attempt.success = success
            attempt.completed_at = datetime.now(UTC)
            return success
        except Exception as exc:  # noqa: BLE001
            attempt.success = False
            attempt.error = str(exc)
            attempt.completed_at = datetime.now(UTC)
            logger.warning(
                "Recovery action failed",
                component=name,
                action=action.value,
                error=str(exc),
            )
            return False
        finally:
            self._recovery_attempts.append(attempt)

    async def _escalate(self, name: str) -> None:
        logger.critical("Escalation required", component=name)

    def get_status(self, name: str | None = None) -> dict[str, HealthStatus]:
        if name:
            return {name: self._status.get(name, HealthStatus.UNKNOWN)}
        return dict(self._status)

    def get_overall_status(self) -> HealthStatus:
        statuses = list(self._status.values())
        if not statuses:
            return HealthStatus.UNKNOWN
        if any(status == HealthStatus.UNHEALTHY for status in statuses):
            return HealthStatus.UNHEALTHY
        if any(status == HealthStatus.DEGRADED for status in statuses):
            return HealthStatus.DEGRADED
        if all(status == HealthStatus.HEALTHY for status in statuses):
            return HealthStatus.HEALTHY
        return HealthStatus.UNKNOWN


_monitor: HealthMonitor | None = None


async def get_health_monitor() -> HealthMonitor:
    global _monitor  # noqa: PLW0603
    if _monitor is None:
        _monitor = HealthMonitor()
    return _monitor
