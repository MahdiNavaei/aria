"""Watchdog process and heartbeat utilities."""

from __future__ import annotations

import os
import signal
import subprocess
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Iterable

from aria.core.resilience import get_resilience_config
from aria.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class WatchdogConfig:
    heartbeat_interval_seconds: int = 5
    heartbeat_timeout_seconds: int = 30
    missed_threshold: int = 3
    max_restarts_per_hour: int = 5
    restart_delay_seconds: int = 5
    no_progress_timeout_seconds: int = 120


class SharedHeartbeat:
    """Simple file-based heartbeat IPC."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def write(self) -> None:
        self._path.write_text(datetime.now(UTC).isoformat(), encoding="utf-8")

    def read(self) -> datetime | None:
        if not self._path.exists():
            return None
        try:
            return datetime.fromisoformat(self._path.read_text(encoding="utf-8").strip())
        except ValueError:
            return None


class HeartbeatSender:
    """Heartbeat sender for ARIA main process."""

    def __init__(self, heartbeat: SharedHeartbeat, interval_seconds: int = 5) -> None:
        self._heartbeat = heartbeat
        self._interval = interval_seconds
        self._running = False

    def start(self) -> None:
        self._running = True
        while self._running:
            self._heartbeat.write()
            time.sleep(self._interval)

    def stop(self) -> None:
        self._running = False


class HangDetector:
    """Detects lack of progress based on timestamps."""

    def __init__(self, timeout_seconds: int) -> None:
        self._timeout = timeout_seconds
        self._last_progress = time.time()

    def tick(self) -> None:
        self._last_progress = time.time()

    def is_hung(self) -> bool:
        return (time.time() - self._last_progress) > self._timeout


class ProcessSupervisor:
    """Supervisor that restarts the process when needed."""

    def __init__(self, command: Iterable[str], config: WatchdogConfig) -> None:
        self._command = list(command)
        self._config = config
        self._restart_times: list[float] = []

    def can_restart(self) -> bool:
        now = time.time()
        self._restart_times = [t for t in self._restart_times if now - t < 3600]
        return len(self._restart_times) < self._config.max_restarts_per_hour

    def restart(self) -> None:
        if not self.can_restart():
            logger.critical("Restart limit reached")
            return
        time.sleep(self._config.restart_delay_seconds)
        self._restart_times.append(time.time())
        subprocess.Popen(self._command)  # noqa: S603, S607


class WatchdogDaemon:
    """Independent watchdog that monitors heartbeat and restarts on failure."""

    def __init__(self, command: Iterable[str], heartbeat_path: Path) -> None:
        config = get_resilience_config().get("resilience", {}).get("watchdog", {})
        hb_cfg = config.get("heartbeat", {})
        proc_cfg = config.get("process", {})
        hang_cfg = config.get("hang_detection", {})

        self._config = WatchdogConfig(
            heartbeat_interval_seconds=int(hb_cfg.get("interval_seconds", 5)),
            heartbeat_timeout_seconds=int(hb_cfg.get("timeout_seconds", 30)),
            missed_threshold=int(hb_cfg.get("missed_threshold", 3)),
            max_restarts_per_hour=int(proc_cfg.get("max_restarts_per_hour", 5)),
            restart_delay_seconds=int(proc_cfg.get("restart_delay_seconds", 5)),
            no_progress_timeout_seconds=int(
                hang_cfg.get("no_progress_timeout_seconds", 120),
            ),
        )
        self._heartbeat = SharedHeartbeat(heartbeat_path)
        self._supervisor = ProcessSupervisor(command, self._config)
        self._hang_detector = HangDetector(self._config.no_progress_timeout_seconds)

    def monitor(self) -> None:
        missed = 0
        while True:
            last = self._heartbeat.read()
            if last is None:
                missed += 1
            else:
                delta = (datetime.now(UTC) - last).total_seconds()
                if delta > self._config.heartbeat_timeout_seconds:
                    missed += 1
                else:
                    missed = 0

            if self._hang_detector.is_hung():
                logger.warning("Process hang detected; restarting")
                self._supervisor.restart()
                missed = 0
                self._hang_detector.tick()

            if missed >= self._config.missed_threshold:
                logger.warning("Heartbeat missed; restarting process")
                self._supervisor.restart()
                missed = 0

            time.sleep(self._config.heartbeat_interval_seconds)


def send_heartbeat_signal(pid: int) -> None:
    """Send a POSIX heartbeat signal (if supported)."""
    try:
        os.kill(pid, signal.SIGUSR1)
    except Exception:  # noqa: BLE001
        return
