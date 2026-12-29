"""Replay mocker — substitutes external sources with recorded data."""

from __future__ import annotations

import random as _random_mod
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any, AsyncIterator

from aria.core.artifacts.schemas.trace import ExecutionTrace, ObservationSnapshot, StepRecord
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class MockedLLM:
    """Returns recorded LLM responses in call order."""

    def __init__(self, trace: ExecutionTrace) -> None:
        self._responses: list[dict[str, Any]] = []
        self._idx = 0
        for step in trace.steps:
            if step.output.result_data:
                self._responses.append(step.output.result_data)

    async def complete(self, prompt: str, **kwargs: Any) -> dict[str, Any]:
        if self._idx < len(self._responses):
            resp = self._responses[self._idx]
            self._idx += 1
            return resp
        raise ValueError(f"No recorded LLM response for call #{self._idx}")


class MockedUI:
    """Returns recorded observations per step."""

    def __init__(self, trace: ExecutionTrace) -> None:
        self._observations: dict[str, ObservationSnapshot] = {}
        for step in trace.steps:
            if step.input.observation:
                self._observations[step.step_id] = step.input.observation

    def get_observation(self, step_id: str) -> ObservationSnapshot | None:
        return self._observations.get(step_id)


class MockedClock:
    """Deterministic clock based on recorded step times."""

    def __init__(self, trace: ExecutionTrace) -> None:
        self._times = [step.output.started_at for step in trace.steps]
        self._idx = 0

    def now(self) -> datetime:
        if self._idx < len(self._times):
            return self._times[self._idx]
        return datetime.now(UTC)

    def advance(self) -> None:
        self._idx += 1


class MockedRandom:
    """Seeded random for determinism."""

    def __init__(self, seed: int = 42) -> None:
        self._rng = _random_mod.Random(seed)

    def random(self) -> float:
        return self._rng.random()

    def randint(self, a: int, b: int) -> int:
        return self._rng.randint(a, b)

    def choice(self, seq: list) -> Any:
        """Deterministic choice from a sequence."""
        return self._rng.choice(seq) if seq else None


class ReplayMocker:
    """Coordinates all mocks for a replay session."""

    def __init__(
        self,
        trace: ExecutionTrace,
        mock_llm: bool = True,
        mock_ui: bool = True,
        mock_time: bool = True,
        mock_random: bool = True,
    ) -> None:
        self.llm = MockedLLM(trace) if mock_llm else None
        self.ui = MockedUI(trace) if mock_ui else None
        self.clock = MockedClock(trace) if mock_time else None
        self.rng = MockedRandom() if mock_random else None

    @asynccontextmanager
    async def mock_all(self) -> AsyncIterator[ReplayMocker]:
        logger.info("Replay mocks applied")
        try:
            yield self
        finally:
            logger.info("Replay mocks removed")

    def get_observation(self, step_id: str) -> ObservationSnapshot | None:
        return self.ui.get_observation(step_id) if self.ui else None

    def advance_step(self) -> None:
        if self.clock:
            self.clock.advance()
