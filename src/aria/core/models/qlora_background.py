"""Background training policy and resource snapshot helpers for QLoRA."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ResourceSnapshot(BaseModel):
    """One instantaneous system utilization snapshot."""

    cpu_percent: float
    ram_percent: float
    gpu_util_percent: float
    gpu_free_vram_mb: int
    user_idle_seconds: int = 0


class QLoRABackgroundPolicy(BaseModel):
    """Policy that decides when background training is allowed."""

    enabled: bool = True
    poll_interval_seconds: int = 20
    max_parallel_runs: int = 1
    low_priority: bool = True
    cpu_percent_max: int = 45
    ram_percent_max: int = 80
    gpu_util_percent_max: int = 60
    gpu_free_vram_mb_min: int = 2800
    retry_backoff_seconds: int = 300
    min_user_idle_seconds: int = 120
    min_pause_between_runs_seconds: int = 120
    max_chunk_runtime_seconds: int = 900
    cpu_threads_cap: int = 2
    pressure_check_interval_seconds: int = 5
    pressure_grace_samples: int = 3
    cooldown_after_pressure_seconds: int = 900
    pause_when_processes_running: bool = True
    blocked_processes: list[str] = Field(default_factory=list)
    allowed_processes: list[str] = Field(default_factory=list)

    def should_run(
        self,
        snapshot: ResourceSnapshot,
        *,
        running_processes: set[str] | None = None,
    ) -> tuple[bool, str]:
        """Return whether training should run now and the blocking reason."""
        if not self.enabled:
            return False, "disabled"
        if snapshot.cpu_percent > self.cpu_percent_max:
            return False, "cpu_busy"
        if snapshot.ram_percent > self.ram_percent_max:
            return False, "ram_busy"
        if snapshot.gpu_util_percent > self.gpu_util_percent_max:
            return False, "gpu_busy"
        if snapshot.gpu_free_vram_mb < self.gpu_free_vram_mb_min:
            return False, "vram_low"
        if snapshot.user_idle_seconds < self.min_user_idle_seconds:
            return False, "user_active"
        if self.pause_when_processes_running and running_processes:
            blocked = {name.lower() for name in self.blocked_processes}
            allowed = {name.lower() for name in self.allowed_processes}
            for process_name in running_processes:
                normalized = process_name.lower()
                if normalized in allowed:
                    continue
                if normalized in blocked:
                    return False, f"blocked_process:{normalized}"
        return True, "ok"
