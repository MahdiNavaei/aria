"""GPU monitoring and OOM recovery."""

from __future__ import annotations

import functools
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum
from threading import Lock
from typing import Any, Callable, TypeVar
from uuid import uuid4

from aria.utils.logging import get_logger

logger = get_logger(__name__)

T = TypeVar("T")


@dataclass
class GPUInfo:
    device_id: int
    name: str
    total_memory_mb: float
    used_memory_mb: float
    free_memory_mb: float


class GPUMonitor:
    """Monitor GPU VRAM usage."""

    def __init__(self) -> None:
        self._available = self._has_cuda()

    def _has_cuda(self) -> bool:
        try:
            import torch  # type: ignore

            return torch.cuda.is_available()
        except Exception:  # noqa: BLE001
            return False

    def get_gpu_info(self, device_id: int = 0) -> GPUInfo | None:
        if not self._available:
            return None
        import torch  # type: ignore

        total = torch.cuda.get_device_properties(device_id).total_memory / (1024 * 1024)
        used = torch.cuda.memory_allocated(device_id) / (1024 * 1024)
        free = max(total - used, 0)
        name = torch.cuda.get_device_name(device_id)
        return GPUInfo(
            device_id=device_id,
            name=name,
            total_memory_mb=total,
            used_memory_mb=used,
            free_memory_mb=free,
        )

    def get_available_memory(self, device_id: int = 0) -> float:
        info = self.get_gpu_info(device_id)
        return info.free_memory_mb if info else 0.0


@dataclass
class VRAMReservation:
    token_id: str
    size_mb: float
    purpose: str
    created_at: datetime


class VRAMManager:
    """VRAM reservation manager."""

    def __init__(self, device_id: int = 0) -> None:
        self._device_id = device_id
        self._reservations: dict[str, VRAMReservation] = {}
        self._lock = Lock()

    def reserve(self, size_mb: float, purpose: str) -> VRAMReservation | None:
        if not self.can_allocate(size_mb):
            return None
        token = str(uuid4())
        reservation = VRAMReservation(
            token_id=token,
            size_mb=size_mb,
            purpose=purpose,
            created_at=datetime.now(UTC),
        )
        with self._lock:
            self._reservations[token] = reservation
        return reservation

    def release(self, reservation: VRAMReservation) -> None:
        with self._lock:
            self._reservations.pop(reservation.token_id, None)

    def can_allocate(self, size_mb: float) -> bool:
        monitor = get_gpu_monitor()
        available = monitor.get_available_memory(self._device_id)
        reserved = sum(r.size_mb for r in self._reservations.values())
        buffer_mb = 500
        info = monitor.get_gpu_info(self._device_id)
        if info:
            buffer_mb = info.total_memory_mb * 0.10
        return (available - reserved - buffer_mb) >= size_mb


class RecoveryAction(str, Enum):
    CLEAR_CACHE = "clear_cache"
    REDUCE_CONTEXT = "reduce_context"
    REDUCE_BATCH = "reduce_batch"
    FALLBACK_CPU = "fallback_cpu"


@dataclass
class OOMEvent:
    timestamp: datetime
    operation: str
    gpu_info: GPUInfo | None
    recovery_actions: list[RecoveryAction]
    recovered: bool
    final_error: str | None = None


class OOMRecoveryConfig:
    def __init__(
        self,
        max_retries: int = 3,
        context_reduction_percent: float = 25.0,
        batch_reduction_factor: float = 0.5,
        fallback_to_cpu: bool = True,
        clear_cache_on_retry: bool = True,
    ) -> None:
        self.max_retries = max_retries
        self.context_reduction_percent = context_reduction_percent
        self.batch_reduction_factor = batch_reduction_factor
        self.fallback_to_cpu = fallback_to_cpu
        self.clear_cache_on_retry = clear_cache_on_retry


class OOMHandler:
    """Handles CUDA OOM with recovery strategies."""

    def __init__(self, config: OOMRecoveryConfig | None = None) -> None:
        self._config = config or OOMRecoveryConfig()
        self._oom_events: list[OOMEvent] = []

    def handle_oom(
        self,
        func: Callable[..., T],
        *args: Any,
        context_size: int | None = None,
        batch_size: int | None = None,
        **kwargs: Any,
    ) -> T:
        current_context = context_size
        current_batch = batch_size
        actions_taken: list[RecoveryAction] = []

        for attempt in range(self._config.max_retries + 1):
            try:
                modified_kwargs = dict(kwargs)
                if current_context and "context_size" in kwargs:
                    modified_kwargs["context_size"] = current_context
                if current_batch and "batch_size" in kwargs:
                    modified_kwargs["batch_size"] = current_batch
                return func(*args, **modified_kwargs)
            except Exception as exc:  # noqa: BLE001
                if not self._is_oom_error(exc):
                    raise
                logger.warning("OOM error", attempt=attempt + 1, error=str(exc))
                if attempt >= self._config.max_retries:
                    if self._config.fallback_to_cpu:
                        actions_taken.append(RecoveryAction.FALLBACK_CPU)
                        return self._run_on_cpu(func, *args, **kwargs)
                    event = OOMEvent(
                        timestamp=datetime.now(UTC),
                        operation=func.__name__,
                        gpu_info=get_gpu_monitor().get_gpu_info(),
                        recovery_actions=actions_taken,
                        recovered=False,
                        final_error=str(exc),
                    )
                    self._oom_events.append(event)
                    raise RuntimeError("OOM recovery failed") from exc

                actions_taken.extend(self._attempt_recovery(current_context, current_batch))
                if current_context:
                    reduction = int(current_context * self._config.context_reduction_percent / 100)
                    current_context = max(512, current_context - reduction)
                if current_batch:
                    current_batch = max(1, int(current_batch * self._config.batch_reduction_factor))

        raise RuntimeError("OOM recovery exhausted")

    def wrap(self, func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            return self.handle_oom(func, *args, **kwargs)

        return wrapper

    def _is_oom_error(self, error: Exception) -> bool:
        error_str = str(error).lower()
        return any(
            phrase in error_str
            for phrase in [
                "out of memory",
                "cuda out of memory",
                "oom",
                "memory allocation failed",
            ]
        )

    def _attempt_recovery(
        self,
        context_size: int | None,
        batch_size: int | None,
    ) -> list[RecoveryAction]:
        actions: list[RecoveryAction] = []
        if self._config.clear_cache_on_retry:
            try:
                import torch  # type: ignore

                torch.cuda.empty_cache()
                actions.append(RecoveryAction.CLEAR_CACHE)
            except Exception as exc:  # noqa: BLE001
                logger.debug("Failed to clear CUDA cache during OOM recovery", error=str(exc))
        if context_size:
            actions.append(RecoveryAction.REDUCE_CONTEXT)
        if batch_size:
            actions.append(RecoveryAction.REDUCE_BATCH)
        return actions

    def _run_on_cpu(self, func: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        try:
            import torch  # type: ignore

            with torch.device("cpu"):
                return func(*args, **kwargs)
        except Exception:
            return func(*args, **kwargs)


@contextmanager
def gpu_memory_guard(required_mb: float, purpose: str, device_id: int = 0):
    """Context manager for guarded GPU allocations."""
    manager = get_vram_manager(device_id)
    reservation = manager.reserve(required_mb, purpose)
    if reservation is None:
        raise RuntimeError(f"Cannot allocate {required_mb}MB VRAM for {purpose}")
    try:
        yield reservation
    finally:
        manager.release(reservation)


_gpu_monitor: GPUMonitor | None = None
_vram_managers: dict[int, VRAMManager] = {}
_oom_handler: OOMHandler | None = None


def get_gpu_monitor() -> GPUMonitor:
    global _gpu_monitor  # noqa: PLW0603
    if _gpu_monitor is None:
        _gpu_monitor = GPUMonitor()
    return _gpu_monitor


def get_vram_manager(device_id: int = 0) -> VRAMManager:
    if device_id not in _vram_managers:
        _vram_managers[device_id] = VRAMManager(device_id)
    return _vram_managers[device_id]


def get_oom_handler() -> OOMHandler:
    global _oom_handler  # noqa: PLW0603
    if _oom_handler is None:
        _oom_handler = OOMHandler()
    return _oom_handler
