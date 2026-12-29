"""Idle-aware background worker for low-impact QLoRA training."""

from __future__ import annotations

import argparse
import asyncio
import ctypes
import os
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from aria.core.models.qlora_background import ResourceSnapshot
from aria.core.models.qlora_pipeline import QLoRAPipeline
from aria.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass(slots=True)
class WorkerConfig:
    """Runtime worker config."""

    once: bool
    dry_run: bool
    output_dir: str


def _normalize_repo_workdir() -> Path:
    """Force a stable repo-root CWD for relative data/config paths.

    Scheduled Task launches may not preserve the repository working directory.
    QLoRAPipeline uses relative paths such as ``data/qlora/runs.json`` at init time,
    so we normalize CWD here to prevent accidental writes to an inaccessible system path.
    """
    repo_root = Path(__file__).resolve().parents[2]
    cwd_before = Path.cwd()
    if cwd_before != repo_root:
        os.chdir(repo_root)
        logger.info(
            "QLoRA worker normalized working directory",
            cwd_before=str(cwd_before),
            cwd_after=str(repo_root),
        )
    return repo_root


def _cpu_ram_snapshot() -> tuple[float, float]:
    try:
        import psutil  # noqa: PLC0415

        cpu = float(psutil.cpu_percent(interval=0.3))
        ram = float(psutil.virtual_memory().percent)
        return cpu, ram
    except Exception:
        return 0.0, 0.0


def _running_processes() -> set[str]:
    try:
        import psutil  # noqa: PLC0415

        names: set[str] = set()
        for proc in psutil.process_iter(["name"]):
            name = (proc.info.get("name") or "").strip().lower()
            if name:
                names.add(name)
        return names
    except Exception:
        return set()


def _gpu_snapshot() -> tuple[float, int]:
    cmd = [
        "nvidia-smi",
        "--query-gpu=utilization.gpu,memory.free",
        "--format=csv,noheader,nounits",
    ]
    try:
        output = subprocess.check_output(cmd, text=True, encoding="utf-8", timeout=5)
        lines = [line.strip() for line in output.splitlines() if line.strip()]
        if not lines:
            return 0.0, 999_999
        first = lines[0]
        if "," not in first:
            return 0.0, 999_999
        util_raw, free_raw = [item.strip() for item in first.split(",")]
        return float(util_raw), int(float(free_raw))
    except Exception:
        return 0.0, 999_999


def _user_idle_seconds() -> int:
    if os.name != "nt":
        return 999_999
    try:

        class LASTINPUTINFO(ctypes.Structure):
            _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]

        info = LASTINPUTINFO()
        info.cbSize = ctypes.sizeof(LASTINPUTINFO)
        if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)) == 0:
            return 0
        tick_count = ctypes.windll.kernel32.GetTickCount()
        millis = max(0, int(tick_count - info.dwTime))
        return millis // 1000
    except Exception:
        return 0


def _snapshot() -> ResourceSnapshot:
    cpu, ram = _cpu_ram_snapshot()
    gpu_util, gpu_free = _gpu_snapshot()
    return ResourceSnapshot(
        cpu_percent=cpu,
        ram_percent=ram,
        gpu_util_percent=gpu_util,
        gpu_free_vram_mb=gpu_free,
        user_idle_seconds=_user_idle_seconds(),
    )


def _low_priority_flags() -> int:
    if os.name != "nt":
        return 0
    below_normal = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0x00004000)
    return int(below_normal)


async def _execute_training(
    args: list[str],
    *,
    command: str,
    policy,  # noqa: ANN001
    low_priority: bool,
    dry_run: bool,
    timeout_seconds: int,
    cpu_threads_cap: int,
) -> tuple[bool, str]:
    if dry_run:
        logger.info("Dry-run: skipping training execution", command=command)
        return True, "dry_run"

    kwargs: dict = {
        "shell": False,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "text": True,
        "encoding": "utf-8",
        "env": {
            **os.environ,
            "OMP_NUM_THREADS": str(max(1, cpu_threads_cap)),
            "MKL_NUM_THREADS": str(max(1, cpu_threads_cap)),
            "NUMEXPR_NUM_THREADS": str(max(1, cpu_threads_cap)),
        },
    }
    if low_priority:
        flags = _low_priority_flags()
        if flags:
            kwargs["creationflags"] = flags

    proc = subprocess.Popen(args, **kwargs)
    started = datetime.now(UTC)
    pressure_hits = 0
    check_interval = max(2, int(policy.pressure_check_interval_seconds))
    grace = max(1, int(policy.pressure_grace_samples))
    while True:
        code = proc.poll()
        if code is not None:
            break

        elapsed = int((datetime.now(UTC) - started).total_seconds())
        if elapsed > max(60, timeout_seconds):
            proc.kill()
            output, _ = proc.communicate()
            return False, f"timeout_after_{timeout_seconds}s\n{(output or '')[-1500:]}"

        snapshot = _snapshot()
        running_processes = _running_processes()
        allowed, reason = policy.should_run(snapshot, running_processes=running_processes)
        if not allowed:
            pressure_hits += 1
            if pressure_hits >= grace:
                proc.kill()
                output, _ = proc.communicate()
                return (
                    False,
                    f"runtime_pressure_pause:{reason}\n{(output or '')[-1200:]}",
                )
        else:
            pressure_hits = 0
        await asyncio.sleep(check_interval)

    output, _ = proc.communicate()
    if proc.returncode == 0:
        return True, output[-1500:] if output else "ok"
    tail = output[-2000:] if output else "training_failed"
    return False, tail


async def run_worker(config: WorkerConfig) -> int:
    _normalize_repo_workdir()
    pipeline = QLoRAPipeline()
    policy = pipeline.background_policy
    logger.info("QLoRA background worker started", once=config.once, dry_run=config.dry_run)

    while True:
        next_run = pipeline.next_pending_run()
        if next_run is None:
            if config.once:
                logger.info("No pending QLoRA runs")
                return 0
            await asyncio.sleep(max(5, policy.poll_interval_seconds))
            continue

        snapshot = _snapshot()
        running_processes = _running_processes()
        allowed, reason = policy.should_run(
            snapshot,
            running_processes=running_processes,
        )
        if not allowed:
            logger.info(
                "QLoRA worker deferred",
                run_id=next_run.run_id,
                reason=reason,
                cpu=snapshot.cpu_percent,
                ram=snapshot.ram_percent,
                gpu=snapshot.gpu_util_percent,
                vram_free_mb=snapshot.gpu_free_vram_mb,
                user_idle_seconds=snapshot.user_idle_seconds,
                blocked_process=(reason if reason.startswith("blocked_process:") else ""),
            )
            if config.once:
                return 0
            await asyncio.sleep(max(5, policy.poll_interval_seconds))
            continue

        args, command = pipeline.prepare_training_execution(
            next_run.run_id,
            output_dir=config.output_dir,
            low_impact=True,
        )
        pipeline.mark_running(next_run.run_id, command=command)
        started = datetime.now(UTC)
        ok, output = await _execute_training(
            args,
            command=command,
            policy=policy,
            low_priority=policy.low_priority,
            dry_run=config.dry_run,
            timeout_seconds=policy.max_chunk_runtime_seconds,
            cpu_threads_cap=policy.cpu_threads_cap,
        )
        duration = int((datetime.now(UTC) - started).total_seconds())
        if ok:
            chunk_steps = int(next_run.training_metrics.get("chunk_max_steps", 8))
            updated = pipeline.mark_training_chunk_complete(
                next_run.run_id,
                chunk_steps=chunk_steps,
                duration_sec=duration,
            )
            logger.info(
                "QLoRA training chunk completed",
                run_id=next_run.run_id,
                duration_sec=duration,
                completed_steps=updated.training_metrics.get("completed_steps", 0),
                target_steps=updated.training_metrics.get("target_steps", 0),
                status=updated.status,
            )
        else:
            if output.startswith("runtime_pressure_pause:"):
                reason = output.split("\n", 1)[0].replace("runtime_pressure_pause:", "", 1).strip()
                pipeline.mark_training_paused(
                    next_run.run_id,
                    reason=reason,
                    cooldown_seconds=policy.cooldown_after_pressure_seconds,
                )
                logger.info(
                    "QLoRA training paused due to pressure",
                    run_id=next_run.run_id,
                    duration_sec=duration,
                    reason=reason,
                )
            else:
                pipeline.mark_training_failed(next_run.run_id, error=output)
                logger.warning(
                    "QLoRA training failed", run_id=next_run.run_id, duration_sec=duration
                )

        if config.once:
            return 0
        await asyncio.sleep(max(5, policy.poll_interval_seconds))


def main() -> int:
    parser = argparse.ArgumentParser(description="Run low-impact background worker for QLoRA jobs.")
    parser.add_argument("--once", action="store_true", help="Process at most one loop iteration.")
    parser.add_argument("--dry-run", action="store_true", help="Do not execute training command.")
    parser.add_argument(
        "--output-dir", default="data/qlora/artifacts", help="Training artifact directory."
    )
    args = parser.parse_args()
    try:
        return asyncio.run(
            run_worker(
                WorkerConfig(
                    once=args.once,
                    dry_run=args.dry_run,
                    output_dir=args.output_dir,
                )
            )
        )
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
