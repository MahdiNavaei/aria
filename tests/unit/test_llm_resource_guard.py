from __future__ import annotations

import pytest

from aria.config.llm import OllamaResourceGuardSettings
from aria.core.llm.resource_guard import LocalInferenceResourceGuard, ResourceGuardError, ResourceSample


@pytest.mark.asyncio
async def test_resource_guard_disabled_returns_none() -> None:
    settings = OllamaResourceGuardSettings(enabled=False)
    guard = LocalInferenceResourceGuard(settings)

    result = await guard.wait_for_capacity(role="eye", model="aria-eye")
    assert result is None


@pytest.mark.asyncio
async def test_resource_guard_allows_when_within_thresholds(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = OllamaResourceGuardSettings(
        enabled=True,
        cpu_max_percent=70.0,
        gpu_max_percent=70.0,
    )
    guard = LocalInferenceResourceGuard(settings)
    monkeypatch.setattr(
        guard,
        "_collect_sample",
        lambda: ResourceSample(
            cpu_percent=31.0,
            gpu_percent=49.0,
            cpu_source="test",
            gpu_source="test",
            sampled_at=0.0,
        ),
    )

    result = await guard.wait_for_capacity(role="brain", model="aria-brain")
    assert result is not None
    assert result.cpu_percent == 31.0
    assert result.gpu_percent == 49.0


@pytest.mark.asyncio
async def test_resource_guard_raises_when_threshold_exceeded(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = OllamaResourceGuardSettings(
        enabled=True,
        cpu_max_percent=70.0,
        gpu_max_percent=70.0,
        max_wait_seconds=0.02,
        poll_interval_seconds=0.005,
        enforce_hard_cap=True,
    )
    guard = LocalInferenceResourceGuard(settings)
    monkeypatch.setattr(
        guard,
        "_collect_sample",
        lambda: ResourceSample(
            cpu_percent=85.0,
            gpu_percent=88.0,
            cpu_source="test",
            gpu_source="test",
            sampled_at=0.0,
        ),
    )

    with pytest.raises(ResourceGuardError, match="resource_guard_threshold_exceeded"):
        await guard.wait_for_capacity(role="brain", model="aria-brain")


@pytest.mark.asyncio
async def test_resource_guard_raises_when_required_telemetry_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = OllamaResourceGuardSettings(
        enabled=True,
        require_cpu_signal=True,
        require_gpu_signal=True,
        allow_when_telemetry_unavailable=False,
        max_wait_seconds=0.02,
        poll_interval_seconds=0.005,
        enforce_hard_cap=True,
    )
    guard = LocalInferenceResourceGuard(settings)
    monkeypatch.setattr(
        guard,
        "_collect_sample",
        lambda: ResourceSample(
            cpu_percent=25.0,
            gpu_percent=None,
            cpu_source="test",
            gpu_source="unavailable:gpu",
            sampled_at=0.0,
        ),
    )

    with pytest.raises(ResourceGuardError, match="resource_guard_threshold_exceeded"):
        await guard.wait_for_capacity(role="eye", model="aria-eye")


@pytest.mark.asyncio
async def test_resource_guard_allows_missing_telemetry_when_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = OllamaResourceGuardSettings(
        enabled=True,
        require_cpu_signal=True,
        require_gpu_signal=True,
        allow_when_telemetry_unavailable=True,
        max_wait_seconds=0.02,
        poll_interval_seconds=0.005,
        enforce_hard_cap=True,
    )
    guard = LocalInferenceResourceGuard(settings)
    monkeypatch.setattr(
        guard,
        "_collect_sample",
        lambda: ResourceSample(
            cpu_percent=15.0,
            gpu_percent=None,
            cpu_source="test",
            gpu_source="unavailable:gpu",
            sampled_at=0.0,
        ),
    )

    result = await guard.wait_for_capacity(role="eye", model="aria-eye")
    assert result is not None
    assert result.gpu_percent is None
