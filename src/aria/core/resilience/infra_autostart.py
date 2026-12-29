"""Best-effort Docker infrastructure auto-start for local development runtime."""

from __future__ import annotations

import asyncio
import os
import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

from aria.utils.logging import get_logger

logger = get_logger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parents[4]
_SERVICE_ALIASES = {
    "kafka": "redpanda",
}
_SERVICE_PORTS = {
    "redis": 6379,
    "redpanda": 9092,
    "qdrant": 6333,
}
_START_LOCK = threading.Lock()
_last_attempt_at: dict[str, float] = {}


def _is_enabled() -> bool:
    raw = str(os.getenv("ARIA_AUTO_DOCKER", "1")).strip().lower()
    return raw not in {"0", "false", "no", "off"}


def _cooldown_seconds() -> float:
    raw = str(os.getenv("ARIA_AUTO_DOCKER_COOLDOWN_SECONDS", "8")).strip()
    try:
        value = float(raw)
    except ValueError:
        return 8.0
    return max(0.0, value)


def _normalize_services(services: list[str]) -> list[str]:
    resolved: list[str] = []
    seen: set[str] = set()
    for item in services:
        name = str(item or "").strip().lower()
        if not name:
            continue
        mapped = _SERVICE_ALIASES.get(name, name)
        if mapped in seen:
            continue
        seen.add(mapped)
        resolved.append(mapped)
    return resolved


def _wait_for_port(port: int, timeout_seconds: int) -> bool:
    deadline = time.monotonic() + max(1, int(timeout_seconds))
    while time.monotonic() < deadline:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.settimeout(0.4)
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                return True
        finally:
            sock.close()
        time.sleep(0.25)
    return False


def _run_command(command: list[str], *, timeout_seconds: int) -> tuple[bool, str]:
    try:
        result = subprocess.run(  # noqa: S603
            command,
            cwd=_PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=timeout_seconds,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)

    if result.returncode != 0:
        stderr = (result.stderr or "").strip()
        return False, stderr[:600] if stderr else f"exit_code={result.returncode}"
    return True, ""


def _ensure_infra_services_sync(  # noqa: C901, PLR0911
    services: list[str],
    *,
    wait_timeout_seconds: int,
) -> bool:
    global _last_attempt_at  # noqa: PLW0603
    if not _is_enabled():
        return False

    resolved_services = _normalize_services(services)
    if not resolved_services:
        return False

    with _START_LOCK:
        key = ",".join(resolved_services)
        now = time.monotonic()
        last_attempt = _last_attempt_at.get(key, 0.0)
        if (now - last_attempt) < _cooldown_seconds():
            return False
        _last_attempt_at[key] = now

        if shutil.which("docker") is None:
            logger.debug("Docker CLI not found; skipping infrastructure auto-start")
            return False

        ok, error = _run_command(["docker", "info"], timeout_seconds=12)
        if not ok:
            logger.warning(
                "Docker daemon unavailable; skipping infrastructure auto-start",
                error=error,
            )
            return False

        ok, error = _run_command(["docker", "compose", "version"], timeout_seconds=12)
        if not ok:
            logger.warning(
                "docker compose unavailable; skipping infrastructure auto-start",
                error=error,
            )
            return False

        command = ["docker", "compose", "up", "-d", *resolved_services]
        ok, error = _run_command(command, timeout_seconds=90)
        if not ok:
            logger.warning(
                "Failed to auto-start infrastructure via docker compose",
                services=resolved_services,
                error=error,
            )
            return False

        for service in resolved_services:
            port = _SERVICE_PORTS.get(service)
            if port is None:
                continue
            if not _wait_for_port(port, wait_timeout_seconds):
                logger.warning(
                    "Auto-started service did not become reachable in time",
                    service=service,
                    port=port,
                    timeout_seconds=wait_timeout_seconds,
                )
                return False

        logger.info("Infrastructure auto-start completed", services=resolved_services)
        return True


async def ensure_infra_services(services: list[str], *, wait_timeout_seconds: int = 40) -> bool:
    """Best-effort auto-start for required infra services via Docker Compose."""
    return await asyncio.to_thread(
        _ensure_infra_services_sync,
        services,
        wait_timeout_seconds=wait_timeout_seconds,
    )
