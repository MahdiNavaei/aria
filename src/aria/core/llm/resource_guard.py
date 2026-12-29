"""Local runtime resource guard for Ollama-backed LLM/VLM calls."""

from __future__ import annotations

import asyncio
import shutil
import subprocess
import time
from dataclasses import dataclass
from typing import Any

from aria.config.llm import OllamaResourceGuardSettings
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ResourceGuardError(RuntimeError):
    """Raised when configured runtime resource constraints cannot be satisfied."""


@dataclass(slots=True, frozen=True)
class ResourceSample:
    """One CPU/GPU utilization sample used for admission control."""

    cpu_percent: float | None
    gpu_percent: float | None
    cpu_source: str
    gpu_source: str
    sampled_at: float

    def as_metadata(self) -> dict[str, Any]:
        """Return a JSON-safe summary for response metadata."""
        return {
            "cpu_percent": self.cpu_percent,
            "gpu_percent": self.gpu_percent,
            "cpu_source": self.cpu_source,
            "gpu_source": self.gpu_source,
            "sampled_at": self.sampled_at,
        }


class LocalInferenceResourceGuard:
    """Admission control to prevent local inference from saturating host resources."""

    def __init__(self, settings: OllamaResourceGuardSettings) -> None:
        self._settings = settings
        self._nvml_ready = False
        self._nvml_unavailable = False
        self._warned_unavailable = False

    @property
    def enabled(self) -> bool:
        """Whether guardrails are active."""
        return bool(self._settings.enabled)

    @property
    def max_concurrent_requests(self) -> int:
        """Concurrency cap for local inference requests."""
        return max(1, int(self._settings.max_concurrent_requests))

    async def wait_for_capacity(self, *, role: str, model: str) -> ResourceSample | None:
        """Block until resource thresholds are satisfied or fail fast by policy."""
        if not self.enabled:
            return None

        started = time.monotonic()
        last_sample: ResourceSample | None = None
        wait_rounds = 0
        max_wait = float(self._settings.max_wait_seconds)
        poll_interval = float(self._settings.poll_interval_seconds)

        while True:
            sample = await asyncio.to_thread(self._collect_sample)
            last_sample = sample

            if self._validate_signal_presence(sample):
                if self._within_thresholds(sample):
                    if wait_rounds > 0:
                        waited = time.monotonic() - started
                        logger.info(
                            "LLM resource guard admitted request after waiting",
                            role=role,
                            model=model,
                            waited_seconds=round(waited, 3),
                            cpu_percent=sample.cpu_percent,
                            gpu_percent=sample.gpu_percent,
                        )
                    return sample
            else:
                if self._settings.allow_when_telemetry_unavailable:
                    if not self._warned_unavailable:
                        self._warned_unavailable = True
                        logger.warning(
                            "LLM resource telemetry unavailable; allowing request by configuration",
                            role=role,
                            model=model,
                            cpu_source=sample.cpu_source,
                            gpu_source=sample.gpu_source,
                        )
                    return sample

            elapsed = time.monotonic() - started
            if elapsed >= max_wait:
                message = (
                    "resource_guard_threshold_exceeded: "
                    f"role={role} model={model} "
                    f"cpu={sample.cpu_percent} gpu={sample.gpu_percent} "
                    f"cpu_max={self._settings.cpu_max_percent} gpu_max={self._settings.gpu_max_percent} "
                    f"elapsed={elapsed:.2f}s"
                )
                if self._settings.enforce_hard_cap:
                    raise ResourceGuardError(message)
                logger.warning(message)
                return last_sample

            wait_rounds += 1
            await asyncio.sleep(poll_interval)

    def _validate_signal_presence(self, sample: ResourceSample) -> bool:
        if self._settings.require_cpu_signal and sample.cpu_percent is None:
            return False
        if self._settings.require_gpu_signal and sample.gpu_percent is None:
            return False
        return True

    def _within_thresholds(self, sample: ResourceSample) -> bool:
        cpu_ok = sample.cpu_percent is None or sample.cpu_percent <= float(self._settings.cpu_max_percent)
        gpu_ok = sample.gpu_percent is None or sample.gpu_percent <= float(self._settings.gpu_max_percent)
        return cpu_ok and gpu_ok

    def _collect_sample(self) -> ResourceSample:
        cpu_percent, cpu_source = self._read_cpu_percent()
        gpu_percent, gpu_source = self._read_gpu_percent()
        return ResourceSample(
            cpu_percent=cpu_percent,
            gpu_percent=gpu_percent,
            cpu_source=cpu_source,
            gpu_source=gpu_source,
            sampled_at=time.time(),
        )

    def _read_cpu_percent(self) -> tuple[float | None, str]:
        try:
            import psutil  # noqa: PLC0415
        except Exception:  # noqa: BLE001
            return None, "unavailable:psutil"

        try:
            value = float(psutil.cpu_percent(interval=float(self._settings.sample_interval_seconds)))
        except Exception:  # noqa: BLE001
            return None, "unavailable:psutil_error"
        return value, "psutil"

    def _read_gpu_percent(self) -> tuple[float | None, str]:
        nvml_value = self._read_gpu_percent_via_nvml()
        if nvml_value is not None:
            return nvml_value, "nvml"

        smi_value = self._read_gpu_percent_via_nvidia_smi()
        if smi_value is not None:
            return smi_value, "nvidia-smi"

        return None, "unavailable:gpu"

    def _read_gpu_percent_via_nvml(self) -> float | None:
        if self._nvml_unavailable:
            return None
        try:
            import pynvml  # noqa: PLC0415
        except Exception:  # noqa: BLE001
            self._nvml_unavailable = True
            return None

        try:
            if not self._nvml_ready:
                pynvml.nvmlInit()
                self._nvml_ready = True
            count = int(pynvml.nvmlDeviceGetCount())
            if count <= 0:
                return None
            values: list[float] = []
            for index in range(count):
                handle = pynvml.nvmlDeviceGetHandleByIndex(index)
                util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                values.append(float(util.gpu))
            return max(values) if values else None
        except Exception:  # noqa: BLE001
            self._nvml_unavailable = True
            return None

    @staticmethod
    def _read_gpu_percent_via_nvidia_smi() -> float | None:
        binary = shutil.which("nvidia-smi")
        if not binary:
            return None

        try:
            completed = subprocess.run(  # noqa: S603
                [binary, "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"],  # noqa: S607
                capture_output=True,
                text=True,
                check=False,
                timeout=1.5,
            )
        except Exception:  # noqa: BLE001
            return None
        if completed.returncode != 0:
            return None

        values: list[float] = []
        for raw_line in (completed.stdout or "").splitlines():
            text = raw_line.strip().replace("%", "")
            if not text:
                continue
            try:
                values.append(float(text))
            except ValueError:
                continue
        return max(values) if values else None
