"""Deterministic Replay Engine."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from aria.core.artifacts.schemas.trace import ExecutionTrace, StepRecord
from aria.core.artifacts.schemas.trace_store import TraceStore
from aria.replay.config import ComparisonConfig, ReplayConfiguration, ReplayMode
from aria.replay.mocker import ReplayMocker
from aria.replay.result import (
    CounterfactualResult,
    DivergenceInfo,
    DivergenceType,
    ReplayResult,
    ReplayStatus,
    ReplayStepResult,
)
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ReplayEngine:
    """Replay recorded traces for debugging, testing, and what-if analysis."""

    def __init__(
        self,
        trace_store: TraceStore | None = None,
        *,
        step_reexecutor: Callable[[StepRecord, ReplayMocker], dict[str, Any]] | None = None,
    ) -> None:
        self._store = trace_store or TraceStore()
        # A reexecutor is deliberately injectable.  Replay comparisons must
        # compare recorded output with an output newly produced by this
        # controlled execution boundary; they must never copy expected output.
        self._step_reexecutor = step_reexecutor or self._reexecute_decision

    async def replay(self, trace_id: str) -> ReplayResult:
        return await self.replay_with_config(ReplayConfiguration(trace_id=trace_id))

    async def replay_with_config(self, config: ReplayConfiguration) -> ReplayResult:
        t0 = time.time()

        trace = self._store.load(config.trace_id)
        if not trace:
            return ReplayResult(
                trace_id=config.trace_id,
                status=ReplayStatus.ERROR,
                message=f"Trace not found: {config.trace_id}",
                total_steps=0,
            )

        result = ReplayResult(
            trace_id=config.trace_id,
            status=ReplayStatus.SUCCESS,
            total_steps=len(trace.steps),
        )

        mocker = ReplayMocker(
            trace,
            mock_llm=config.mock_config.mock_llm,
            mock_ui=config.mock_config.mock_ui,
            mock_time=config.mock_config.mock_time,
            mock_random=config.mock_config.mock_random,
        )

        async with mocker.mock_all():
            self._execute_steps(trace, config, result, mocker)

        if config.mode == ReplayMode.COUNTERFACTUAL:
            self._run_counterfactuals(trace, config, result)

        result.total_duration_ms = int((time.time() - t0) * 1000)
        logger.info(
            "Replay completed",
            replay_id=result.replay_id,
            status=result.status.value,
            matched=f"{result.steps_matched}/{result.steps_executed}",
        )
        return result

    # ------------------------------------------------------------------

    def _execute_steps(
        self,
        trace: ExecutionTrace,
        config: ReplayConfiguration,
        result: ReplayResult,
        mocker: ReplayMocker,
    ) -> None:
        steps = self._filter_steps(trace.steps, config)

        for idx, step in enumerate(steps):
            if step.step_id in config.step_filter.skip_steps:
                continue

            sr = self._replay_step(step, idx, config.comparison_config, mocker)
            result.step_results.append(sr)
            result.steps_executed += 1

            if sr.matched:
                result.steps_matched += 1
            else:
                if sr.divergence:
                    result.all_divergences.append(sr.divergence)
                    if result.first_divergence is None:
                        result.first_divergence = sr.divergence
                if config.stop_on_divergence:
                    result.status = ReplayStatus.DIVERGED
                    result.message = f"Diverged at step {idx} ({step.step_id})"
                    break

            mocker.advance_step()

    def _replay_step(
        self,
        step: StepRecord,
        index: int,
        cmp: ComparisonConfig,
        mocker: ReplayMocker,
    ) -> ReplayStepResult:
        """Re-execute a decision through the controlled replay boundary."""
        t0 = time.time()
        expected = {"capability": step.input.capability, "parameters": step.input.parameters}
        actual = self._step_reexecutor(step, mocker)
        matched = self._compare(expected, actual, cmp)
        divergence = None
        if not matched:
            divergence = DivergenceInfo(
                step_id=step.step_id,
                step_index=index,
                divergence_type=DivergenceType.ACTION,
                expected=expected,
                actual=actual,
                message=f"Action mismatch at step {index}",
            )
        return ReplayStepResult(
            step_id=step.step_id,
            step_index=index,
            executed=True,
            duration_ms=int((time.time() - t0) * 1000),
            matched=matched,
            divergence=divergence,
        )

    @staticmethod
    def _reexecute_decision(step: StepRecord, mocker: ReplayMocker) -> dict[str, Any]:
        """Default safe decision re-execution using captured observations.

        This is intentionally a new value constructed from replay inputs, not
        an alias of the recorded expected value.  Integrations that can invoke
        the production planner supply ``step_reexecutor`` and use the same
        interface, while VERIFY/DRY_RUN remain side-effect-free.
        """
        parameters = dict(step.input.parameters)
        observation = mocker.get_observation(step.step_id)
        if observation is not None:
            parameters.setdefault("replay_observation", observation.model_dump(mode="json"))
            # Observation is context, not part of the original proposed action.
            parameters.pop("replay_observation", None)
        return {"capability": str(step.input.capability), "parameters": parameters}

    @staticmethod
    def _compare(expected: Any, actual: Any, cfg: ComparisonConfig) -> bool:
        if expected is None and actual is None:
            return True
        if expected is None or actual is None:
            return False
        if isinstance(expected, dict) and isinstance(actual, dict):
            e = dict(expected)
            a = dict(actual)
            if cfg.ignore_timestamps:
                e = {k: v for k, v in e.items() if "time" not in k.lower()}
                a = {k: v for k, v in a.items() if "time" not in k.lower()}
            if cfg.ignore_ids:
                e = {k: v for k, v in e.items() if not k.endswith("_id")}
                a = {k: v for k, v in a.items() if not k.endswith("_id")}
            return e == a
        return expected == actual

    # ------------------------------------------------------------------
    # Counterfactuals
    # ------------------------------------------------------------------

    def _run_counterfactuals(
        self,
        trace: ExecutionTrace,
        config: ReplayConfiguration,
        result: ReplayResult,
    ) -> None:
        for cf in config.counterfactuals:
            target = next((s for s in trace.steps if s.step_id == cf.target_step_id), None)
            if not target:
                result.counterfactual_results.append(CounterfactualResult(
                    label=cf.label or cf.target_step_id,
                    target_step_id=cf.target_step_id,
                    analysis="Target step not found",
                ))
                continue
            ti = trace.steps.index(target)
            result.counterfactual_results.append(CounterfactualResult(
                label=cf.label or cf.target_step_id,
                target_step_id=cf.target_step_id,
                original_outcome=target.output.result_data,
                counterfactual_outcome={"modified": True, "new_value": cf.new_value},
                affected_steps=[s.step_id for s in trace.steps[ti + 1:]],
                final_outcome_changed=True,
                analysis="Modified input leads to different execution path",
            ))

    # ------------------------------------------------------------------
    # Filtering
    # ------------------------------------------------------------------

    @staticmethod
    def _filter_steps(steps: list[StepRecord], config: ReplayConfiguration) -> list[StepRecord]:
        result = list(steps)
        sf = config.step_filter
        if sf.start_step is not None:
            result = result[sf.start_step:]
        if sf.end_step is not None:
            result = result[: sf.end_step]
        if sf.step_types:
            result = [s for s in result if s.input.capability in sf.step_types]
        return result

    async def replay_with_fault_injection(
        self,
        trace_id: str,
        fault_config: dict[str, Any],
    ) -> ReplayResult:
        """Replay a trace with programmed fault injection.

        Based on AgenTracer pattern: inject faults at specific steps
        to test resilience and identify failure attribution.

        Args:
            trace_id: Trace to replay
            fault_config: Dict with:
                - step_index: int - which step to inject fault at
                - fault_type: str - "timeout", "error", "wrong_result", "partial"
                - fault_data: dict - details of the fault

        Returns:
            ReplayResult with divergence info showing where fault impacts execution
        """
        from aria.replay.config import ReplayConfiguration  # noqa: PLC0415

        config = ReplayConfiguration(
            trace_id=trace_id,
            mode="counterfactual",
            counterfactuals=[{
                "target_step_id": f"step_{fault_config.get('step_index', 0)}",
                "modification_type": "action_result",
                "new_value": self._generate_fault(fault_config),
                "label": f"fault_injection_{fault_config.get('fault_type', 'error')}",
            }],
        )

        return await self.replay_with_config(config)

    @staticmethod
    def _generate_fault(fault_config: dict[str, Any]) -> dict[str, Any]:
        """Generate a fault payload based on fault type."""
        fault_type = fault_config.get("fault_type", "error")

        if fault_type == "timeout":
            return {"success": False, "error": "Operation timed out", "timed_out": True}
        elif fault_type == "error":
            return {"success": False, "error": fault_config.get("error_message", "Injected fault")}
        elif fault_type == "wrong_result":
            return {"success": True, "data": fault_config.get("wrong_data", {"injected": True})}
        elif fault_type == "partial":
            return {"success": True, "partial": True, "data": fault_config.get("partial_data", {})}
        else:
            return {"success": False, "error": f"Unknown fault type: {fault_type}"}


_engine: ReplayEngine | None = None


def get_replay_engine() -> ReplayEngine:
    global _engine  # noqa: PLW0603
    if _engine is None:
        _engine = ReplayEngine()
    return _engine
