"""E2E fixture and isolated mock environment utilities."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any


def _resolve_path(data: dict[str, Any], key: str) -> tuple[Any, bool]:
    current: Any = data
    for part in key.split("."):
        if not isinstance(current, dict) or part not in current:
            return None, False
        current = current[part]
    return current, True


def _assign_path(data: dict[str, Any], key: str, value: object) -> None:
    parts = key.split(".")
    current: dict[str, Any] = data
    for part in parts[:-1]:
        next_value = current.get(part)
        if not isinstance(next_value, dict):
            next_value = {}
            current[part] = next_value
        current = next_value
    current[parts[-1]] = value


@dataclass(slots=True)
class MockEnvironment:
    """In-memory environment for deterministic E2E execution."""

    state: dict[str, Any] = field(default_factory=dict)
    events: list[dict[str, Any]] = field(default_factory=list)
    enabled_mocks: set[str] = field(default_factory=set)

    def enable_mock(self, name: str) -> None:
        """Enable a named mock subsystem."""
        self.enabled_mocks.add(name)

    def disable_mock(self, name: str) -> None:
        """Disable a named mock subsystem."""
        self.enabled_mocks.discard(name)

    def emit_event(self, event_type: str, payload: dict[str, Any] | None = None) -> None:
        """Record one synthetic event in the environment log."""
        self.events.append(
            {
                "event_type": event_type,
                "payload": payload or {},
                "timestamp": time.time(),
            },
        )

    def set_value(self, key: str, *, value: object) -> None:
        """Set a dotted-path key into environment state."""
        _assign_path(self.state, key, value)

    def get_value(self, key: str) -> tuple[Any, bool]:
        """Read a dotted-path key from environment state."""
        return _resolve_path(self.state, key)

    async def wait_for_condition(self, condition: str, timeout_seconds: int) -> None:
        """Wait until a condition expression becomes true."""
        deadline = time.time() + timeout_seconds
        while time.time() < deadline:
            if self._condition_met(condition):
                return
            await asyncio.sleep(0.05)
        msg = f"Timed out waiting for condition: {condition}"
        raise TimeoutError(msg)

    def _condition_met(self, condition: str) -> bool:
        if condition.startswith("exists:"):
            _, exists = self.get_value(condition.split(":", maxsplit=1)[1].strip())
            return exists

        if condition.startswith("equals:"):
            expression = condition.split(":", maxsplit=1)[1].strip()
            if "=" not in expression:
                return False
            key, expected = expression.split("=", maxsplit=1)
            actual, exists = self.get_value(key.strip())
            return exists and str(actual) == expected.strip()

        value, exists = self.get_value(condition)
        if not exists:
            return False
        return bool(value)


@dataclass(slots=True)
class E2EFixture:
    """Reusable fixture object describing a prepared E2E run."""

    scenario_id: str
    environment: MockEnvironment
