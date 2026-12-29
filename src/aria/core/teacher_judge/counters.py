"""Dashboard-ready counters for teacher/judge pre-E2E hardening."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime
from statistics import fmean
from typing import Any
from uuid import uuid4

from aria.core.teacher_judge.kafka_contracts import KafkaTopicMap, event_key_for
from aria.core.teacher_judge.learning import RunIdentity


@dataclass(slots=True, frozen=True)
class CounterSnapshot:
    """Counter snapshot for one run."""

    teacher_calls_per_run: int
    judge_calls_per_run: int
    judge_accept_rate: float
    average_tokens_per_trigger: float
    rollback_count: int
    eval_pass_rate_trend: float


class TeacherJudgeCounterRegistry:
    """In-memory counter registry with idempotent event recording."""

    def __init__(
        self,
        *,
        producer: Any | None = None,
        schema_version: str = "1.0",
        eval_trend_window: int = 20,
    ) -> None:
        self._producer = producer
        self._schema_version = str(schema_version)
        self._seen_counter_keys: set[str] = set()
        self._teacher_calls_by_run: dict[str, int] = {}
        self._judge_calls_by_run: dict[str, int] = {}
        self._judge_accepts_by_run: dict[str, int] = {}
        self._rollback_count_by_run: dict[str, int] = {}
        self._tokens_by_run: dict[str, list[int]] = {}
        self._eval_trend_by_run: dict[str, deque[int]] = {}
        self._eval_trend_window = max(1, int(eval_trend_window))

    async def record_teacher_call(
        self,
        *,
        identity: RunIdentity,
        trigger_name: str,
        tokens: int | None = None,
    ) -> bool:
        """Record one teacher call if not already counted for same key."""
        return await self._record_counter(
            identity=identity,
            counter_name="teacher_calls_per_run",
            payload={"trigger_name": str(trigger_name), "tokens": int(tokens or 0)},
            mutate=lambda run_id: self._inc(self._teacher_calls_by_run, run_id),
            tokens=tokens,
        )

    async def record_judge_call(
        self,
        *,
        identity: RunIdentity,
        accept: bool,
        tokens: int | None = None,
    ) -> bool:
        """Record one judge call and acceptance ratio inputs."""
        return await self._record_counter(
            identity=identity,
            counter_name="judge_calls_per_run",
            payload={"accept": bool(accept), "tokens": int(tokens or 0)},
            mutate=lambda run_id: self._mutate_judge(run_id, accept=accept),
            tokens=tokens,
        )

    async def record_rollback(
        self,
        *,
        identity: RunIdentity,
        reason: str,
    ) -> bool:
        """Record one rollback event count."""
        return await self._record_counter(
            identity=identity,
            counter_name="rollback_count",
            payload={"reason": str(reason)},
            mutate=lambda run_id: self._inc(self._rollback_count_by_run, run_id),
        )

    async def record_eval_result(
        self,
        *,
        identity: RunIdentity,
        passed: bool,
        eval_case_id: str,
    ) -> bool:
        """Record eval result trend for last-N pass rate."""
        return await self._record_counter(
            identity=identity,
            counter_name="eval_pass_rate_trend",
            payload={"passed": bool(passed), "eval_case_id": str(eval_case_id)},
            mutate=lambda run_id: self._append_eval(run_id, passed=passed),
        )

    def snapshot(self, run_id: str) -> CounterSnapshot:
        """Return dashboard-friendly snapshot for one run."""
        run_key = str(run_id)
        teacher_calls = int(self._teacher_calls_by_run.get(run_key, 0))
        judge_calls = int(self._judge_calls_by_run.get(run_key, 0))
        judge_accepts = int(self._judge_accepts_by_run.get(run_key, 0))
        rollback_count = int(self._rollback_count_by_run.get(run_key, 0))
        tokens = self._tokens_by_run.get(run_key, [])
        eval_trend = self._eval_trend_by_run.get(run_key, deque(maxlen=self._eval_trend_window))

        judge_accept_rate = (
            float(judge_accepts) / float(judge_calls)
            if judge_calls > 0
            else 0.0
        )
        average_tokens_per_trigger = fmean(tokens) if tokens else 0.0
        eval_pass_rate = (
            float(sum(eval_trend)) / float(len(eval_trend))
            if len(eval_trend) > 0
            else 0.0
        )
        return CounterSnapshot(
            teacher_calls_per_run=teacher_calls,
            judge_calls_per_run=judge_calls,
            judge_accept_rate=judge_accept_rate,
            average_tokens_per_trigger=average_tokens_per_trigger,
            rollback_count=rollback_count,
            eval_pass_rate_trend=eval_pass_rate,
        )

    async def _record_counter(
        self,
        *,
        identity: RunIdentity,
        counter_name: str,
        payload: dict[str, Any],
        mutate: Any,
        tokens: int | None = None,
    ) -> bool:
        event_payload = {"counter": counter_name, **payload}
        event_key = event_key_for(
            user_id_hash=identity.user_id_hash,
            run_id=identity.run_id,
            step_id=identity.step_id,
            error_payload=event_payload,
        )
        if event_key in self._seen_counter_keys:
            return False
        self._seen_counter_keys.add(event_key)
        mutate(identity.run_id)
        if tokens is not None:
            self._tokens_by_run.setdefault(identity.run_id, []).append(int(max(0, tokens)))
        await self._emit_counter_event(
            identity=identity,
            event_key=event_key,
            counter_name=counter_name,
            payload=event_payload,
        )
        return True

    async def _emit_counter_event(
        self,
        *,
        identity: RunIdentity,
        event_key: str,
        counter_name: str,
        payload: dict[str, Any],
    ) -> None:
        if self._producer is None:
            return
        message = {
            "schema_version": self._schema_version,
            "event_id": f"evt_{uuid4().hex}",
            "timestamp": datetime.now(UTC).isoformat(),
            "trace_id": identity.trace_id,
            "run_id": identity.run_id,
            "step_id": identity.step_id,
            "agent_id": identity.agent_id,
            "user_id_hash": identity.user_id_hash,
            "event_key": event_key,
            "counter_name": counter_name,
            "payload": payload,
        }
        await self._producer.produce(
            topic=KafkaTopicMap.RUNS_EVENTS,
            message=message,
            error_payload=payload,
        )

    @staticmethod
    def _inc(store: dict[str, int], run_id: str) -> None:
        store[run_id] = int(store.get(run_id, 0)) + 1

    def _mutate_judge(self, run_id: str, *, accept: bool) -> None:
        self._inc(self._judge_calls_by_run, run_id)
        if accept:
            self._inc(self._judge_accepts_by_run, run_id)

    def _append_eval(self, run_id: str, *, passed: bool) -> None:
        trend = self._eval_trend_by_run.setdefault(
            run_id,
            deque(maxlen=self._eval_trend_window),
        )
        trend.append(1 if passed else 0)
