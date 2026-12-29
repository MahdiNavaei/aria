"""Hard role separation interfaces for Teacher-Judge loop."""

from __future__ import annotations

from typing import Any, Protocol


class BrainPlannerInterface(Protocol):
    """Brain/Planner remains the sole decision owner."""

    def decide(
        self,
        *,
        context: dict[str, Any],
        teacher_critiques: list[dict[str, Any]],
        judge_verdicts: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Return final plan/action; only Brain owns this."""


class HandsExecutorInterface(Protocol):
    """Execution-only interface for tools."""

    async def execute_action(self, action: dict[str, Any]) -> dict[str, Any]:
        """Execute one tool action and return result."""


class EyesVisionInterface(Protocol):
    """Perception-only interface."""

    async def observe(self, *, source: str) -> dict[str, Any]:
        """Return OCR/vision/perception payload with confidence."""


class TeacherInterface(Protocol):
    """Read-only critique role."""

    async def critique(self, request: dict[str, Any]) -> dict[str, Any]:
        """Return critique payload. No execution side-effects allowed."""


class JudgeInterface(Protocol):
    """Read-only verdict role."""

    async def verdict(self, request: dict[str, Any]) -> dict[str, Any]:
        """Return verdict payload. No execution side-effects allowed."""


def assert_no_execution_api_access(module: object) -> None:
    """Raise when teacher/judge module exposes execution APIs."""
    forbidden_prefixes = (
        "execute",
        "run_tool",
        "perform_action",
        "dispatch_action",
    )
    for name in dir(module):
        lowered = str(name).strip().lower()
        if any(lowered.startswith(prefix) for prefix in forbidden_prefixes):
            msg = (
                f"Module '{module.__name__}' violates read-only constraint via attribute '{name}'"
            )
            raise RuntimeError(msg)
