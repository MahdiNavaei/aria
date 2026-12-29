from __future__ import annotations

from aria.core.models.qlora_background import QLoRABackgroundPolicy, ResourceSnapshot


def test_background_policy_blocks_busy_resources() -> None:
    policy = QLoRABackgroundPolicy(
        cpu_percent_max=40,
        ram_percent_max=80,
        gpu_util_percent_max=50,
        gpu_free_vram_mb_min=3000,
    )
    snap = ResourceSnapshot(
        cpu_percent=65,
        ram_percent=50,
        gpu_util_percent=10,
        gpu_free_vram_mb=6000,
    )
    allowed, reason = policy.should_run(snap)
    assert allowed is False
    assert reason == "cpu_busy"


def test_background_policy_allows_idle_state() -> None:
    policy = QLoRABackgroundPolicy()
    snap = ResourceSnapshot(
        cpu_percent=10,
        ram_percent=35,
        gpu_util_percent=12,
        gpu_free_vram_mb=5000,
        user_idle_seconds=500,
    )
    allowed, reason = policy.should_run(snap)
    assert allowed is True
    assert reason == "ok"


def test_background_policy_blocks_when_user_active() -> None:
    policy = QLoRABackgroundPolicy(min_user_idle_seconds=120)
    snap = ResourceSnapshot(
        cpu_percent=10,
        ram_percent=30,
        gpu_util_percent=5,
        gpu_free_vram_mb=8000,
        user_idle_seconds=10,
    )
    allowed, reason = policy.should_run(snap)
    assert allowed is False
    assert reason == "user_active"


def test_background_policy_blocks_on_heavy_process() -> None:
    policy = QLoRABackgroundPolicy(
        blocked_processes=["code.exe", "valorant.exe"],
    )
    snap = ResourceSnapshot(
        cpu_percent=10,
        ram_percent=30,
        gpu_util_percent=5,
        gpu_free_vram_mb=8000,
        user_idle_seconds=500,
    )
    allowed, reason = policy.should_run(
        snap,
        running_processes={"code.exe", "explorer.exe"},
    )
    assert allowed is False
    assert reason.startswith("blocked_process:")


def test_background_policy_allow_override() -> None:
    policy = QLoRABackgroundPolicy(
        blocked_processes=["code.exe"],
        allowed_processes=["code.exe"],
    )
    snap = ResourceSnapshot(
        cpu_percent=10,
        ram_percent=30,
        gpu_util_percent=5,
        gpu_free_vram_mb=8000,
        user_idle_seconds=500,
    )
    allowed, reason = policy.should_run(
        snap,
        running_processes={"code.exe"},
    )
    assert allowed is True
    assert reason == "ok"
