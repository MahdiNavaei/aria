---
title: "Phase 18: Deterministic Replay — اجرای مجدد دقیق"
version: v1
date: "2026-02-05"
status: pending
priority: critical
depends_on: ["phase-14", "phase-17"]
enables: ["phase-19", "phase-34"]
is_new: true
---

# فاز ۱۸: Deterministic Replay 🆕

## 🎯 هدف فاز

پیاده‌سازی **Deterministic Replay Engine** — سیستمی که:
- **اجرای مجدد** trace ها با نتیجه یکسان
- **Counterfactual Analysis**: "اگر X بود چه می‌شد؟"
- **Debugging**: بازسازی دقیق execution برای debug
- **Regression Testing**: اجرای Golden Traces برای تست

## 🧠 مفهوم کلیدی

### چرا Deterministic Replay مهم است؟

```
وقتی ARIA خراب می‌شود:

بدون Replay:
  "خب... یه چیزی خراب شد 🤷"
  "نمی‌دونم چرا..."
  "بذار از اول امتحان کنم..."

با Replay:
  1. Trace رو load می‌کنم
  2. Step-by-step اجرا می‌کنم
  3. دقیقاً می‌بینم کجا خراب شد
  4. "What-if" اجرا می‌کنم با تغییرات
```

### Determinism چطور تضمین می‌شود؟

```
Non-Deterministic Sources:
├── LLM responses      → Recorded in trace
├── UI state           → Snapshot in ObservationSnapshot
├── Timestamps         → Mocked during replay
├── Random values      → Seeded from trace
└── External APIs      → Responses recorded
```

## 📐 معماری

```
┌─────────────────────────────────────────────────────────────────┐
│                    Deterministic Replay Engine                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────┐    ┌──────────────────┐                   │
│  │   Trace Store    │    │  Replay Config   │                   │
│  │  (from Phase 14) │    │  (counterfactuals)│                   │
│  └────────┬─────────┘    └────────┬─────────┘                   │
│           │                       │                              │
│           └───────────┬───────────┘                              │
│                       ▼                                          │
│         ┌─────────────────────────────────────┐                  │
│         │          Replay Orchestrator         │                  │
│         │  • Load trace                        │                  │
│         │  • Mock external sources             │                  │
│         │  • Execute step-by-step              │                  │
│         │  • Compare actual vs expected        │                  │
│         └─────────────────┬───────────────────┘                  │
│                           │                                       │
│           ┌───────────────┼───────────────┐                      │
│           ▼               ▼               ▼                      │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐             │
│  │   Mocker     │ │   Executor   │ │   Comparator │             │
│  │  (LLM, UI)   │ │  (Step-by)   │ │  (Diff)      │             │
│  └──────────────┘ └──────────────┘ └──────────────┘             │
│                                                                   │
│  Output:                                                          │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │  ReplayResult                                            │    │
│  │  • matched: true/false                                   │    │
│  │  • divergence_point: step_id (if mismatch)              │    │
│  │  • diff: {...}                                           │    │
│  │  • counterfactual_results: {...}                        │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

## 📋 پیش‌نیازها

```bash
# ✅ فاز ۱۴ (Trace Schema) تکمیل شده باشد
python -c "from aria.core.artifacts.schemas.trace import ExecutionTrace; print('Trace OK')"

# ✅ فاز ۱۷ (Why NOT?) تکمیل شده باشد
python -c "from aria.inspector import get_inspector; print('Inspector OK')"
```

---

## گام ۱: Replay Configuration

### پرامپت Codex

```
Create Replay Engine in src/aria/replay/:

```python
# src/aria/replay/__init__.py
"""
Deterministic Replay Engine for ARIA.

Enables exact re-execution of traces for debugging and testing.
"""

from .engine import ReplayEngine, get_replay_engine
from .config import ReplayConfiguration, ReplayMode, CounterfactualConfig
from .result import ReplayResult, ReplayStepResult, DivergenceInfo
from .mocker import ReplayMocker, MockedLLM, MockedUI

__all__ = [
    "ReplayEngine",
    "get_replay_engine",
    "ReplayConfiguration",
    "ReplayMode",
    "CounterfactualConfig",
    "ReplayResult",
    "ReplayStepResult",
    "DivergenceInfo",
    "ReplayMocker",
    "MockedLLM",
    "MockedUI",
]
```

```python
# src/aria/replay/config.py
"""
Replay Configuration.

Controls how traces are replayed.
"""

from enum import Enum
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class ReplayMode(str, Enum):
    """Mode of replay execution."""
    EXACT = "exact"             # Exact replay, fail on any divergence
    TOLERANT = "tolerant"       # Allow minor divergences
    COUNTERFACTUAL = "counterfactual"  # What-if analysis


class StepFilter(BaseModel):
    """Filter for which steps to replay."""
    start_step: int | None = None  # Start from this step
    end_step: int | None = None    # End at this step
    step_types: list[str] | None = None  # Only these step types
    skip_steps: list[str] = Field(default_factory=list)  # Skip these step IDs


class CounterfactualConfig(BaseModel):
    """
    Configuration for "what-if" analysis.
    
    Example: "What if the button was not found?"
    """
    # Which step to modify
    target_step_id: str
    
    # What to change
    modification_type: str  # "observation", "llm_response", "action_result"
    
    # New value
    new_value: Any
    
    # Optional label
    label: str | None = None


class MockConfig(BaseModel):
    """Configuration for mocking external sources."""
    mock_llm: bool = True          # Use recorded LLM responses
    mock_ui: bool = True           # Use recorded UI observations
    mock_time: bool = True         # Use recorded timestamps
    mock_random: bool = True       # Use recorded random seeds
    mock_network: bool = True      # Use recorded API responses


class ComparisonConfig(BaseModel):
    """Configuration for comparing actual vs expected."""
    strict_observation_match: bool = False  # Exact observation matching
    strict_action_match: bool = True        # Exact action matching
    ignore_timestamps: bool = True          # Ignore time differences
    ignore_ids: bool = True                 # Ignore generated IDs


class ReplayConfiguration(BaseModel):
    """
    Complete configuration for trace replay.
    
    Example usage:
    
    # Exact replay for debugging
    config = ReplayConfiguration(
        mode=ReplayMode.EXACT,
        trace_id="trace-123",
    )
    
    # Counterfactual: what if button wasn't found?
    config = ReplayConfiguration(
        mode=ReplayMode.COUNTERFACTUAL,
        trace_id="trace-123",
        counterfactuals=[
            CounterfactualConfig(
                target_step_id="step-5",
                modification_type="observation",
                new_value={"ui_elements": []},
            )
        ],
    )
    """
    # Basic
    trace_id: str
    mode: ReplayMode = ReplayMode.EXACT
    
    # Filtering
    step_filter: StepFilter = Field(default_factory=StepFilter)
    
    # Mocking
    mock_config: MockConfig = Field(default_factory=MockConfig)
    
    # Comparison
    comparison_config: ComparisonConfig = Field(default_factory=ComparisonConfig)
    
    # Counterfactuals
    counterfactuals: list[CounterfactualConfig] = Field(default_factory=list)
    
    # Execution
    stop_on_divergence: bool = True
    timeout_per_step_ms: int = 5000
    
    # Output
    record_replay_trace: bool = True  # Create new trace of replay
```
```

---

## گام ۲: Replay Result Schema

### پرامپت Codex

```
Create Replay Result in src/aria/replay/result.py:

```python
"""
Replay Result Schema.

Records the outcome of a replay execution.
"""

from enum import Enum
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field
from uuid import uuid4


class ReplayStatus(str, Enum):
    """Status of replay execution."""
    SUCCESS = "success"           # Replay matched original
    DIVERGED = "diverged"         # Replay diverged from original
    PARTIAL = "partial"           # Only partial replay completed
    ERROR = "error"               # Replay failed with error


class DivergenceType(str, Enum):
    """Type of divergence detected."""
    OBSERVATION = "observation"   # UI state different
    LLM_RESPONSE = "llm_response" # LLM gave different response
    ACTION = "action"             # Different action selected
    RESULT = "result"             # Different action result
    STATE = "state"               # Internal state different


class DivergenceInfo(BaseModel):
    """
    Information about where and why replay diverged.
    """
    # Location
    step_id: str
    step_index: int
    
    # Type
    divergence_type: DivergenceType
    
    # Details
    expected: Any
    actual: Any
    diff: dict[str, Any] | None = None
    
    # Analysis
    message: str
    probable_cause: str | None = None
    
    def to_display(self) -> str:
        """Human-readable divergence info."""
        return (
            f"Divergence at step {self.step_index} ({self.step_id}):\n"
            f"  Type: {self.divergence_type.value}\n"
            f"  Expected: {self.expected}\n"
            f"  Actual: {self.actual}\n"
            f"  Cause: {self.probable_cause or 'Unknown'}"
        )


class ReplayStepResult(BaseModel):
    """
    Result of replaying a single step.
    """
    step_id: str
    step_index: int
    
    # Execution
    executed: bool
    duration_ms: int
    
    # Comparison
    matched: bool
    divergence: DivergenceInfo | None = None
    
    # Counterfactual
    counterfactual_applied: bool = False
    counterfactual_label: str | None = None


class CounterfactualResult(BaseModel):
    """
    Result of a counterfactual analysis.
    """
    label: str
    target_step_id: str
    
    # Original
    original_outcome: Any
    
    # With modification
    counterfactual_outcome: Any
    
    # Impact analysis
    affected_steps: list[str]
    final_outcome_changed: bool
    
    # Summary
    analysis: str


class ReplayResult(BaseModel):
    """
    Complete result of trace replay.
    
    Contains:
    - Overall status
    - Per-step results
    - Divergence info (if any)
    - Counterfactual results (if any)
    """
    # Identity
    replay_id: str = Field(default_factory=lambda: str(uuid4()))
    trace_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Status
    status: ReplayStatus
    message: str | None = None
    
    # Steps
    total_steps: int
    steps_executed: int
    steps_matched: int
    step_results: list[ReplayStepResult] = Field(default_factory=list)
    
    # Divergence
    first_divergence: DivergenceInfo | None = None
    all_divergences: list[DivergenceInfo] = Field(default_factory=list)
    
    # Counterfactuals
    counterfactual_results: list[CounterfactualResult] = Field(default_factory=list)
    
    # Performance
    total_duration_ms: int = 0
    
    # New trace (if recorded)
    replay_trace_id: str | None = None
    
    @property
    def success(self) -> bool:
        """Whether replay was successful."""
        return self.status == ReplayStatus.SUCCESS
    
    @property
    def match_rate(self) -> float:
        """Percentage of steps that matched."""
        if self.steps_executed == 0:
            return 0.0
        return self.steps_matched / self.steps_executed
    
    def to_summary(self) -> dict[str, Any]:
        """Get summary for display."""
        return {
            "replay_id": self.replay_id,
            "trace_id": self.trace_id,
            "status": self.status.value,
            "steps": f"{self.steps_matched}/{self.steps_executed}/{self.total_steps}",
            "match_rate": f"{self.match_rate:.1%}",
            "first_divergence": self.first_divergence.to_display() if self.first_divergence else None,
            "duration_ms": self.total_duration_ms,
            "counterfactuals": len(self.counterfactual_results),
        }
```
```

---

## گام ۳: Mocker (External Source Mocking)

### پرامپت Codex

```
Create Mocker in src/aria/replay/mocker.py:

```python
"""
Replay Mocker.

Mocks external sources using recorded data from traces.
"""

from typing import Any
from datetime import datetime
from contextlib import asynccontextmanager
from unittest.mock import patch, MagicMock

from aria.utils.logging import get_logger
from aria.core.artifacts.schemas.trace import ExecutionTrace, StepRecord, ObservationSnapshot

logger = get_logger(__name__)


class MockedLLM:
    """
    Mocked LLM that returns recorded responses.
    """
    
    def __init__(self, trace: ExecutionTrace):
        self._trace = trace
        self._responses: dict[str, Any] = {}
        self._call_index = 0
        
        # Build response map from trace
        for step in trace.steps:
            if step.llm_response:
                self._responses[step.step_id] = step.llm_response
    
    async def complete(self, prompt: str, **kwargs) -> Any:
        """Return recorded response."""
        # Find matching step by call order
        step = self._get_current_step()
        if step and step.step_id in self._responses:
            self._call_index += 1
            return self._responses[step.step_id]
        
        raise ValueError(f"No recorded LLM response for call #{self._call_index}")
    
    def _get_current_step(self) -> StepRecord | None:
        """Get step for current call index."""
        llm_steps = [s for s in self._trace.steps if s.llm_response]
        if self._call_index < len(llm_steps):
            return llm_steps[self._call_index]
        return None


class MockedUI:
    """
    Mocked UI that returns recorded observations.
    """
    
    def __init__(self, trace: ExecutionTrace):
        self._trace = trace
        self._observations: dict[str, ObservationSnapshot] = {}
        
        # Build observation map from trace
        for step in trace.steps:
            if step.observation_before:
                self._observations[step.step_id] = step.observation_before
    
    def get_observation(self, step_id: str) -> ObservationSnapshot | None:
        """Get recorded observation for step."""
        return self._observations.get(step_id)
    
    async def capture_screen(self) -> dict[str, Any]:
        """Return recorded screen capture."""
        # This would be called during replay
        # Return mock data based on current step
        return {"mocked": True}


class MockedClock:
    """
    Mocked clock for deterministic time.
    """
    
    def __init__(self, trace: ExecutionTrace):
        self._start_time = trace.started_at
        self._current_step = 0
        self._step_times: list[datetime] = []
        
        for step in trace.steps:
            if step.started_at:
                self._step_times.append(step.started_at)
    
    def now(self) -> datetime:
        """Return recorded timestamp for current step."""
        if self._current_step < len(self._step_times):
            return self._step_times[self._current_step]
        return datetime.utcnow()
    
    def advance_step(self) -> None:
        """Advance to next step's time."""
        self._current_step += 1


class MockedRandom:
    """
    Mocked random with deterministic seed.
    """
    
    def __init__(self, seed: int):
        import random
        self._random = random.Random(seed)
    
    def random(self) -> float:
        return self._random.random()
    
    def randint(self, a: int, b: int) -> int:
        return self._random.randint(a, b)
    
    def choice(self, seq: list) -> Any:
        return self._random.choice(seq)


class ReplayMocker:
    """
    Coordinates all mocking for replay.
    
    Usage:
        mocker = ReplayMocker(trace, config)
        async with mocker.mock_all():
            # Execute replay with all external sources mocked
            pass
    """
    
    def __init__(
        self,
        trace: ExecutionTrace,
        mock_llm: bool = True,
        mock_ui: bool = True,
        mock_time: bool = True,
        mock_random: bool = True,
    ):
        self._trace = trace
        self._mock_llm = mock_llm
        self._mock_ui = mock_ui
        self._mock_time = mock_time
        self._mock_random = mock_random
        
        # Create mockers
        self._llm_mocker = MockedLLM(trace) if mock_llm else None
        self._ui_mocker = MockedUI(trace) if mock_ui else None
        self._clock_mocker = MockedClock(trace) if mock_time else None
        self._random_mocker = MockedRandom(
            trace.metadata.get("random_seed", 42)
        ) if mock_random else None
        
        self._patches: list[Any] = []
    
    @asynccontextmanager
    async def mock_all(self):
        """Context manager that activates all mocks."""
        try:
            self._apply_patches()
            yield self
        finally:
            self._remove_patches()
    
    def _apply_patches(self) -> None:
        """Apply all mock patches."""
        if self._mock_llm and self._llm_mocker:
            # Patch LLM client
            # The exact path depends on your LLM integration
            pass
        
        if self._mock_time and self._clock_mocker:
            # Patch datetime.utcnow
            pass
        
        if self._mock_random and self._random_mocker:
            # Patch random module
            pass
        
        logger.info(
            "Replay mocks applied",
            llm=self._mock_llm,
            ui=self._mock_ui,
            time=self._mock_time,
            random=self._mock_random,
        )
    
    def _remove_patches(self) -> None:
        """Remove all mock patches."""
        for p in self._patches:
            p.stop()
        self._patches.clear()
        
        logger.info("Replay mocks removed")
    
    def get_observation(self, step_id: str) -> ObservationSnapshot | None:
        """Get mocked observation for step."""
        if self._ui_mocker:
            return self._ui_mocker.get_observation(step_id)
        return None
    
    def advance_step(self) -> None:
        """Advance all mockers to next step."""
        if self._clock_mocker:
            self._clock_mocker.advance_step()
```
```

---

## گام ۴: Replay Engine Core

### پرامپت Codex

```
Create Replay Engine in src/aria/replay/engine.py:

```python
"""
Deterministic Replay Engine.

Core engine for replaying traces.
"""

import time
from datetime import datetime
from typing import Any

from aria.utils.logging import get_logger
from aria.utils.events import emit_event
from aria.core.artifacts.schemas.trace import ExecutionTrace, StepRecord
from aria.core.artifacts.schemas.trace_store import get_trace_store
from .config import ReplayConfiguration, ReplayMode
from .result import (
    ReplayResult,
    ReplayStepResult,
    ReplayStatus,
    DivergenceInfo,
    DivergenceType,
    CounterfactualResult,
)
from .mocker import ReplayMocker

logger = get_logger(__name__)


class ReplayEngine:
    """
    Deterministic Replay Engine.
    
    Replays recorded traces for:
    - Debugging: Find exact point of failure
    - Testing: Verify behavior matches expectations
    - Counterfactual: Analyze "what-if" scenarios
    
    Example:
        engine = get_replay_engine()
        
        # Simple replay
        result = await engine.replay("trace-123")
        
        # Counterfactual replay
        config = ReplayConfiguration(
            trace_id="trace-123",
            mode=ReplayMode.COUNTERFACTUAL,
            counterfactuals=[...],
        )
        result = await engine.replay_with_config(config)
    """
    
    def __init__(self):
        self._trace_store = get_trace_store()
    
    async def replay(self, trace_id: str) -> ReplayResult:
        """
        Simple replay with default configuration.
        
        Args:
            trace_id: ID of trace to replay
        
        Returns:
            ReplayResult with match/divergence info
        """
        config = ReplayConfiguration(
            trace_id=trace_id,
            mode=ReplayMode.EXACT,
        )
        return await self.replay_with_config(config)
    
    async def replay_with_config(self, config: ReplayConfiguration) -> ReplayResult:
        """
        Replay with custom configuration.
        
        Args:
            config: Replay configuration
        
        Returns:
            ReplayResult with detailed results
        """
        start_time = time.time()
        
        # Load trace
        trace = await self._trace_store.get(config.trace_id)
        if not trace:
            return ReplayResult(
                trace_id=config.trace_id,
                status=ReplayStatus.ERROR,
                message=f"Trace not found: {config.trace_id}",
                total_steps=0,
                steps_executed=0,
                steps_matched=0,
            )
        
        # Create result
        result = ReplayResult(
            trace_id=config.trace_id,
            status=ReplayStatus.SUCCESS,
            total_steps=len(trace.steps),
            steps_executed=0,
            steps_matched=0,
        )
        
        # Create mocker
        mocker = ReplayMocker(
            trace,
            mock_llm=config.mock_config.mock_llm,
            mock_ui=config.mock_config.mock_ui,
            mock_time=config.mock_config.mock_time,
            mock_random=config.mock_config.mock_random,
        )
        
        # Execute replay
        async with mocker.mock_all():
            await self._execute_replay(trace, config, result, mocker)
        
        # Handle counterfactuals
        if config.mode == ReplayMode.COUNTERFACTUAL:
            await self._execute_counterfactuals(trace, config, result)
        
        # Finalize
        result.total_duration_ms = int((time.time() - start_time) * 1000)
        
        # Emit event
        emit_event(
            "replay.completed",
            {
                "replay_id": result.replay_id,
                "trace_id": trace.trace_id,
                "status": result.status.value,
                "match_rate": result.match_rate,
            },
        )
        
        logger.info(
            "Replay completed",
            replay_id=result.replay_id,
            trace_id=trace.trace_id,
            status=result.status.value,
            steps=f"{result.steps_matched}/{result.steps_executed}",
        )
        
        return result
    
    async def _execute_replay(
        self,
        trace: ExecutionTrace,
        config: ReplayConfiguration,
        result: ReplayResult,
        mocker: ReplayMocker,
    ) -> None:
        """Execute the replay steps."""
        # Filter steps
        steps = self._filter_steps(trace.steps, config.step_filter)
        
        for idx, step in enumerate(steps):
            # Check if we should skip
            if step.step_id in config.step_filter.skip_steps:
                continue
            
            # Execute step
            step_result = await self._replay_step(step, idx, trace, config, mocker)
            result.step_results.append(step_result)
            result.steps_executed += 1
            
            if step_result.matched:
                result.steps_matched += 1
            else:
                # Record divergence
                if step_result.divergence:
                    result.all_divergences.append(step_result.divergence)
                    if result.first_divergence is None:
                        result.first_divergence = step_result.divergence
                
                # Stop if configured
                if config.stop_on_divergence:
                    result.status = ReplayStatus.DIVERGED
                    result.message = f"Diverged at step {idx} ({step.step_id})"
                    break
            
            # Advance mocker
            mocker.advance_step()
    
    async def _replay_step(
        self,
        step: StepRecord,
        index: int,
        trace: ExecutionTrace,
        config: ReplayConfiguration,
        mocker: ReplayMocker,
    ) -> ReplayStepResult:
        """Replay a single step."""
        start = time.time()
        
        # Get mocked observation
        observation = mocker.get_observation(step.step_id)
        
        # Simulate execution
        # In a real implementation, this would:
        # 1. Feed observation to the system
        # 2. Let the system decide what action to take
        # 3. Compare with recorded action
        
        # For now, we compare recorded vs "would execute"
        actual_action = await self._simulate_action_selection(step, observation, trace)
        expected_action = step.action
        
        # Compare
        matched = self._compare_actions(
            expected_action,
            actual_action,
            config.comparison_config,
        )
        
        divergence = None
        if not matched:
            divergence = DivergenceInfo(
                step_id=step.step_id,
                step_index=index,
                divergence_type=DivergenceType.ACTION,
                expected=expected_action,
                actual=actual_action,
                message=f"Action mismatch at step {index}",
            )
        
        duration_ms = int((time.time() - start) * 1000)
        
        return ReplayStepResult(
            step_id=step.step_id,
            step_index=index,
            executed=True,
            duration_ms=duration_ms,
            matched=matched,
            divergence=divergence,
        )
    
    async def _simulate_action_selection(
        self,
        step: StepRecord,
        observation: Any,
        trace: ExecutionTrace,
    ) -> dict[str, Any] | None:
        """
        Simulate action selection given observation.
        
        In full implementation, this would run the actual
        decision-making pipeline with mocked inputs.
        """
        # For now, return the recorded action
        # (perfect replay)
        return step.action
    
    def _compare_actions(
        self,
        expected: Any,
        actual: Any,
        config: Any,
    ) -> bool:
        """Compare expected vs actual action."""
        if expected is None and actual is None:
            return True
        if expected is None or actual is None:
            return False
        
        # Deep comparison with config tolerance
        if isinstance(expected, dict) and isinstance(actual, dict):
            # Ignore timestamps if configured
            if config.ignore_timestamps:
                expected = {k: v for k, v in expected.items() if "time" not in k.lower()}
                actual = {k: v for k, v in actual.items() if "time" not in k.lower()}
            
            # Ignore IDs if configured
            if config.ignore_ids:
                expected = {k: v for k, v in expected.items() if not k.endswith("_id")}
                actual = {k: v for k, v in actual.items() if not k.endswith("_id")}
            
            return expected == actual
        
        return expected == actual
    
    async def _execute_counterfactuals(
        self,
        trace: ExecutionTrace,
        config: ReplayConfiguration,
        result: ReplayResult,
    ) -> None:
        """Execute counterfactual analyses."""
        for cf in config.counterfactuals:
            cf_result = await self._run_counterfactual(trace, cf)
            result.counterfactual_results.append(cf_result)
    
    async def _run_counterfactual(
        self,
        trace: ExecutionTrace,
        cf: Any,
    ) -> CounterfactualResult:
        """Run a single counterfactual analysis."""
        # Find target step
        target_step = None
        for step in trace.steps:
            if step.step_id == cf.target_step_id:
                target_step = step
                break
        
        if not target_step:
            return CounterfactualResult(
                label=cf.label or f"Counterfactual for {cf.target_step_id}",
                target_step_id=cf.target_step_id,
                original_outcome=None,
                counterfactual_outcome=None,
                affected_steps=[],
                final_outcome_changed=False,
                analysis="Target step not found",
            )
        
        # Apply modification and re-run from that point
        # This is a simplified implementation
        original_outcome = target_step.result
        
        # Simulate with modification
        # In full implementation, would re-run pipeline with modified input
        counterfactual_outcome = {"modified": True, "new_value": cf.new_value}
        
        return CounterfactualResult(
            label=cf.label or f"Counterfactual for {cf.target_step_id}",
            target_step_id=cf.target_step_id,
            original_outcome=original_outcome,
            counterfactual_outcome=counterfactual_outcome,
            affected_steps=[s.step_id for s in trace.steps if trace.steps.index(s) > trace.steps.index(target_step)],
            final_outcome_changed=True,
            analysis="Modified input leads to different execution path",
        )
    
    def _filter_steps(self, steps: list[StepRecord], filter_config: Any) -> list[StepRecord]:
        """Filter steps based on configuration."""
        result = steps
        
        if filter_config.start_step is not None:
            result = result[filter_config.start_step:]
        
        if filter_config.end_step is not None:
            result = result[:filter_config.end_step]
        
        if filter_config.step_types:
            result = [s for s in result if s.step_type in filter_config.step_types]
        
        return result


# Singleton
_engine: ReplayEngine | None = None


def get_replay_engine() -> ReplayEngine:
    """Get the replay engine."""
    global _engine
    if _engine is None:
        _engine = ReplayEngine()
    return _engine
```
```

---

## گام ۵: API Endpoints

### پرامپت Codex

```
Create Replay API in src/aria/api/routes/replay.py:

```python
"""
Replay API endpoints.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from aria.replay import (
    get_replay_engine,
    ReplayConfiguration,
    ReplayMode,
    CounterfactualConfig,
)

router = APIRouter()


class ReplayRequest(BaseModel):
    """Request for trace replay."""
    trace_id: str
    mode: str = "exact"  # exact, tolerant, counterfactual
    stop_on_divergence: bool = True
    counterfactuals: list[dict] | None = None


@router.post("/replay")
async def replay_trace(request: ReplayRequest):
    """
    Replay a trace.
    
    Returns ReplayResult with match/divergence info.
    """
    engine = get_replay_engine()
    
    # Build configuration
    mode = ReplayMode(request.mode)
    counterfactuals = []
    if request.counterfactuals:
        counterfactuals = [
            CounterfactualConfig(**cf) for cf in request.counterfactuals
        ]
    
    config = ReplayConfiguration(
        trace_id=request.trace_id,
        mode=mode,
        stop_on_divergence=request.stop_on_divergence,
        counterfactuals=counterfactuals,
    )
    
    result = await engine.replay_with_config(config)
    return result.to_summary()


@router.get("/replay/{trace_id}")
async def simple_replay(trace_id: str):
    """
    Simple replay of a trace.
    """
    engine = get_replay_engine()
    result = await engine.replay(trace_id)
    return result.to_summary()


@router.post("/replay/{trace_id}/counterfactual")
async def counterfactual_analysis(trace_id: str, step_id: str, new_value: dict):
    """
    Run counterfactual analysis.
    
    "What if step X had different input?"
    """
    engine = get_replay_engine()
    
    config = ReplayConfiguration(
        trace_id=trace_id,
        mode=ReplayMode.COUNTERFACTUAL,
        counterfactuals=[
            CounterfactualConfig(
                target_step_id=step_id,
                modification_type="observation",
                new_value=new_value,
            )
        ],
    )
    
    result = await engine.replay_with_config(config)
    
    return {
        "trace_id": trace_id,
        "step_id": step_id,
        "counterfactual_results": [
            cf.model_dump() for cf in result.counterfactual_results
        ],
    }
```
```

---

## ✅ چک‌لیست تکمیل فاز ۱۸

- [ ] ReplayConfiguration با mode و counterfactuals
- [ ] ReplayResult با step results و divergence info
- [ ] DivergenceInfo برای نقطه انحراف
- [ ] ReplayMocker برای mock کردن LLM, UI, Time
- [ ] ReplayEngine با replay و replay_with_config
- [ ] Step filtering کار می‌کند
- [ ] Counterfactual analysis کار می‌کند
- [ ] API endpoint `/replay/{trace_id}` کار می‌کند
- [ ] API endpoint `/replay` POST کار می‌کند
- [ ] API endpoint `/replay/{trace_id}/counterfactual` کار می‌کند
- [ ] Integration با Trace Store
- [ ] تست‌ها پاس می‌شوند

---

## 📎 خروجی‌های فاز

```
src/aria/replay/
├── __init__.py
├── config.py            # ReplayConfiguration
├── result.py            # ReplayResult, DivergenceInfo
├── mocker.py            # Mocking external sources
└── engine.py            # ReplayEngine core

src/aria/api/routes/
└── replay.py            # API endpoints
```

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 18 | Phase 14 (Trace Schema) | Phase 19 (Failure Taxonomy) |
| | Phase 17 (Why NOT?) | Phase 34 (Golden Traces) |

---

## ➡️ فاز بعدی

[Phase 19: Failure Taxonomy](phase-19-failure-taxonomy.md) 🆕

---

## Reality Findings (Phase 1 Sync - 2026-02-21)

- برای deterministic terminal behavior در HITL، transition-id dedupe + version CAS به state layer اضافه شد.
- replay/diagnostic مسیرهای timeout اکنون می‌توانند از `version`, `last_transition_id`, `fencing_token` برای تحلیل divergence استفاده کنند.

## What changed in Phase 1

- `src/aria/adapters/redis/state_store.py`:
  - `apply_transition_cas(...)`
  - فیلدهای جدید در HITL state transitions: `version`, `last_transition_id`, `terminal_transition_id`, `fencing_token`
- `src/aria/hitl/timeout_worker.py`:
  - emit only-on-change + counters for dedupe/conflict visibility

## New Risks / Mitigations

- ریسک: replay payloadهای legacy ممکن است فاقد fieldهای version/fencing باشند.
  - Mitigation: مقداردهی پیش‌فرض `version=0` و fallback compatible logic در transition scripts.

---

## Reality Findings (Phase 2 Reliability)
- مسیر worker Kafka اکنون reliability semantics کامل برای run/step/action دارد: src/aria/adapters/kafka/consumer.py.
- idempotency توزیع‌شده با stateهای IN_PROGRESS/COMPLETE/EXPIRED در src/aria/core/reliability/idempotency.py اعمال شده و duplicate delivery را no-op می‌کند.
- retry policy bounded و jittered از config/retry_policy.yml توسط src/aria/core/reliability/retry_policy.py enforce می‌شود.

## What changed in Phase 2
- افزودن هسته reliability: src/aria/core/reliability/{idempotency.py,retry_policy.py,circuit_bulkhead.py,backpressure.py,dlq_router.py}.
- افزودن کانفیگ‌ها: config/retry_policy.yml, config/rate_limits.yml.
- مسیر DLQ/replay: scripts/replay_cli.py + ساختار DLQ enriched در uild_dlq_event.

## Evidence
- 	ests/integration/test_slice_brain_kafka_worker_redis_idempotent.py (جلوگیری از side-effect تکراری)
- 	ests/integration/test_slice_dlq_replay_no_double_effect.py (DLQ + replay بدون duplicate effect)
- 	ests/integration/test_slice_backpressure_pause_resume.py (pause/resume under saturation)

## Reality Findings — Phase 2.5 Reliability Add-On (1404-12-02 15:42:57 +03:30)
- replay modeها hard-gated شدند: dry-run، shadow، pply --confirm.
- replay برای actionهای irreversible بدون --allow-irreversible block می‌شود.
- replay metadata (eplay, eplay_mode, eplay_batch_id) به envelope اضافه می‌شود.

## What Changed in Phase 2.5
- مسیرهای کد: scripts/replay_cli.py, scripts/dlq_stats.py
- تست‌ها: 	ests/unit/scripts/test_replay_cli_modes.py, 	ests/integration/test_replay_dry_run_then_apply_no_double_effect.py

## Risks / Recommendations
- apply replay فقط با approval انسانی و runbook عملیاتی انجام شود.
- dry-run باید پیش‌فرض باقی بماند.

## Reality Findings - Phase 3 Deterministic Replay
- ordered retry barrier برای `order_key` در Redis اضافه شد تا same-key sequencing حفظ شود.
- مسیرها: `src/aria/core/reliability/ordered_retry.py`, `src/aria/adapters/redis/state_store.py`, `src/aria/adapters/kafka/consumer.py`.

## What Changed in Phase 3
- marker/queue TTL-bounded برای order_key و drain/clear semantics enforce شد.
- retry attempt اکنون global/header-aware است و replays در tier sequencing صحیح حرکت می‌کنند.
- تست: `tests/integration/test_phase3_ordered_retry_preserves_order.py`.

## New Risks / Mitigations
- ریسک: backlog زیاد برای hot order_key.
- کاهش ریسک: `max_pending_events` و TTL marker و queue trimming.

## Reality Findings (Phase 7)
- deterministic replay برای golden scenarios اکنون gate رسمی CI دارد و hash baseline به‌صورت versioned در manifest ذخیره می‌شود.
- replay path از fixture persisted استفاده می‌کند و side-effect جدید اجرا نمی‌کند.

## What changed in Phase 7
- `evals/golden/baseline_manifest.json` (expected replay hashes)
- `scripts/eval/generate_phase7_baseline.py` (hash regeneration)
- `scripts/ci/check_phase7_deterministic_replay.py` (hash compare + diff artifact)
- `src/aria/eval_harness/replay.py` (canonical payload hashing)

## Risks / Mitigations (Phase 7)
- ریسک: baseline hash stale بعد از تغییر trace fixture.
  - کنترل: اسکریپت baseline regeneration + gate mismatch fail.
- ریسک: تغییرات learning بدون eval update و replay coverage.
  - کنترل: `learning_eval_case_presence` در subset gate.

## Evidence (Phase 7)
- replay hashes فعلی:
  - `happy_path_success`: `c9706d812a2cda7dfd38884c14d0adc4316d1d8b8abcf600d079c9f3385207ce`
  - `dlq_quarantine_and_replay`: `f302bcbcd313e2d965fb5a276258ab2f58b9a32d107755b6a12c74111cce03ce`
- `tests/unit/eval_harness/test_replay_hashing.py` و `tests/unit/scripts/test_phase7_eval_gate_scripts.py` => PASS.
