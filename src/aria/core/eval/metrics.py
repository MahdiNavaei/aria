"""Structured Agent-OS metrics emission with idempotent keys."""

from __future__ import annotations

from datetime import UTC, datetime
import hashlib
from typing import Any

from pydantic import BaseModel, Field

from aria.core.events.keying import build_event_key, privacy_safe_payload


class AgentOSMetric(str):
    """Supported market-readiness metrics."""

    TASK_SUCCESS_RATE = "task_success_rate"
    TIME_TO_FIRST_SUCCESS = "time_to_first_success"
    INTERVENTION_RATE = "intervention_rate"
    REGRET_RATE = "regret_rate"
    WHY_WHY_NOT_HELPFULNESS = "why_why_not_helpfulness"


class AgentMetricEvent(BaseModel):
    """Kafka-ready metric event schema."""

    schema_version: str = "1.0"
    event_name: str = "agent.os.metric"
    event_key: str
    agent_role: str
    metric_name: str
    metric_value: float
    user_id: str
    run_id: str
    step_id: str
    produced_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    payload: dict[str, Any] = Field(default_factory=dict)


class AgentOSMetricsEmitter:
    """Emit deterministic metric events for Agent-OS evaluations."""

    def __init__(self, *, anonymize_user_id: bool = True) -> None:
        self._anonymize_user_id = anonymize_user_id
        self._seen_keys: set[str] = set()

    def emit_metric(
        self,
        *,
        metric_name: str,
        metric_value: float,
        user_id: str,
        run_id: str,
        step_id: str,
        agent_role: str = "planner",
        payload: dict[str, Any] | None = None,
    ) -> AgentMetricEvent | None:
        """Create one metric event unless an identical key was already emitted."""
        safe_user = self._normalize_user_id(user_id)
        safe_payload = privacy_safe_payload(payload or {})
        key_payload = {
            "metric_name": metric_name,
            "metric_value": float(metric_value),
            "payload": safe_payload,
        }
        event_key = build_event_key(
            user_id=safe_user,
            run_id=run_id,
            step_id=step_id,
            payload=key_payload,
        )
        if event_key in self._seen_keys:
            return None
        self._seen_keys.add(event_key)
        return AgentMetricEvent(
            event_key=event_key,
            agent_role=str(agent_role or "planner"),
            metric_name=str(metric_name),
            metric_value=float(metric_value),
            user_id=safe_user,
            run_id=str(run_id),
            step_id=str(step_id),
            payload=safe_payload,
        )

    def task_success_rate(
        self,
        *,
        user_id: str,
        run_id: str,
        step_id: str,
        success_count: int,
        total_count: int,
        agent_role: str = "planner",
    ) -> AgentMetricEvent | None:
        total = max(1, int(total_count))
        value = max(0.0, min(1.0, float(success_count) / total))
        return self.emit_metric(
            metric_name=AgentOSMetric.TASK_SUCCESS_RATE,
            metric_value=value,
            user_id=user_id,
            run_id=run_id,
            step_id=step_id,
            agent_role=agent_role,
            payload={"success_count": int(success_count), "total_count": int(total_count)},
        )

    def time_to_first_success(
        self,
        *,
        user_id: str,
        run_id: str,
        step_id: str,
        seconds: float,
        agent_role: str = "planner",
    ) -> AgentMetricEvent | None:
        return self.emit_metric(
            metric_name=AgentOSMetric.TIME_TO_FIRST_SUCCESS,
            metric_value=max(0.0, float(seconds)),
            user_id=user_id,
            run_id=run_id,
            step_id=step_id,
            agent_role=agent_role,
            payload={"seconds": max(0.0, float(seconds))},
        )

    def intervention_rate(
        self,
        *,
        user_id: str,
        run_id: str,
        step_id: str,
        intervention_count: int,
        action_count: int,
        agent_role: str = "planner",
    ) -> AgentMetricEvent | None:
        total = max(1, int(action_count))
        value = max(0.0, min(1.0, float(intervention_count) / total))
        return self.emit_metric(
            metric_name=AgentOSMetric.INTERVENTION_RATE,
            metric_value=value,
            user_id=user_id,
            run_id=run_id,
            step_id=step_id,
            agent_role=agent_role,
            payload={"interventions": int(intervention_count), "actions": int(action_count)},
        )

    def regret_rate(
        self,
        *,
        user_id: str,
        run_id: str,
        step_id: str,
        regret_count: int,
        decision_count: int,
        agent_role: str = "judge",
    ) -> AgentMetricEvent | None:
        total = max(1, int(decision_count))
        value = max(0.0, min(1.0, float(regret_count) / total))
        return self.emit_metric(
            metric_name=AgentOSMetric.REGRET_RATE,
            metric_value=value,
            user_id=user_id,
            run_id=run_id,
            step_id=step_id,
            agent_role=agent_role,
            payload={"regret_count": int(regret_count), "decision_count": int(decision_count)},
        )

    def why_why_not_helpfulness(
        self,
        *,
        user_id: str,
        run_id: str,
        step_id: str,
        helpful: bool,
        feedback: str | None = None,
        agent_role: str = "tool",
    ) -> AgentMetricEvent | None:
        value = 1.0 if helpful else 0.0
        return self.emit_metric(
            metric_name=AgentOSMetric.WHY_WHY_NOT_HELPFULNESS,
            metric_value=value,
            user_id=user_id,
            run_id=run_id,
            step_id=step_id,
            agent_role=agent_role,
            payload={"helpful": bool(helpful), "feedback": str(feedback or "")[:240]},
        )

    def _normalize_user_id(self, user_id: str) -> str:
        value = str(user_id or "anonymous")
        if not self._anonymize_user_id:
            return value
        digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]
        return f"user_{digest}"

