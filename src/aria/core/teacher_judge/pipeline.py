"""Mini teacher->judge->learning pipeline for non-UI integration testing."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import os
import time
from typing import Any, Protocol

from aria.config import get_settings
from aria.core.config import is_feature_enabled
from aria.core.reliability.metrics import record_genai_operation, record_teacher_judge_call
from aria.core.teacher_judge.adapters import (
    AdapterError,
    StubTeacherAdapter,
    StubJudgeAdapter,
    TogetherJudgeAdapter,
    build_judge_request,
    build_teacher_request,
)
from aria.core.teacher_judge.counters import TeacherJudgeCounterRegistry
from aria.core.teacher_judge.kafka_contracts import KafkaTopicMap
from aria.core.teacher_judge.learning import JudgeGate, JudgeGatedLearningPipeline, RunIdentity
from aria.core.teacher_judge.message_models import (
    RequestedDecision,
    Severity,
    TeacherCritiqueMessage,
)
from aria.core.teacher_judge.policy_flags import (
    PatchScopeType,
    PolicyPatchFeatureFlag,
    PolicyPatchFlagRegistry,
)
from aria.core.teacher_judge.redaction import OutboundRedactor
from aria.core.teacher_judge.triggers import TriggerEngine, TriggerName, TriggerSnapshot


class TeacherAdapterProtocol(Protocol):
    """Protocol for teacher adapters used by the mini pipeline."""

    async def critique(self, request: Any) -> TeacherCritiqueMessage:
        """Return one structured teacher critique."""


class JudgeAdapterProtocol(Protocol):
    """Protocol for judge adapters used by the mini pipeline."""

    async def verdict_safe(self, request: Any) -> tuple[Any, Exception | None]:
        """Return safe verdict and optional adapter error."""


@dataclass(slots=True)
class MiniPipelineResult:
    """Result snapshot for the mini pipeline run."""

    trigger_name: str
    teacher_request: dict[str, Any]
    teacher_critique: dict[str, Any]
    judge_request: dict[str, Any]
    judge_verdict: dict[str, Any]
    judge_error: str | None
    learning_result: dict[str, Any]
    feature_flag: dict[str, Any] | None


class TeacherJudgeMiniPipeline:
    """Synthetic run harness for pre-E2E contract validation."""

    def __init__(
        self,
        *,
        producer: Any,
        learning_pipeline: JudgeGatedLearningPipeline,
        flag_registry: PolicyPatchFlagRegistry,
        metrics: TeacherJudgeCounterRegistry,
        teacher_adapter: TeacherAdapterProtocol | None = None,
        judge_adapter: JudgeAdapterProtocol | None = None,
        redactor: OutboundRedactor | None = None,
    ) -> None:
        settings = get_settings().teacher_judge
        self._settings = settings
        self._producer = producer
        self._learning_pipeline = learning_pipeline
        self._flag_registry = flag_registry
        self._metrics = metrics
        self._teacher_adapter = teacher_adapter or StubTeacherAdapter()
        if judge_adapter is not None:
            self._judge_adapter = judge_adapter
        elif str(os.getenv("ARIA_TJ_REAL_CONNECTOR", "0")).strip() == "1":
            self._judge_adapter = TogetherJudgeAdapter(redactor=redactor)
        else:
            self._judge_adapter = StubJudgeAdapter()
        self._redactor = redactor or OutboundRedactor()
        self._trigger_engine = TriggerEngine()

    async def run_high_impact(
        self,
        *,
        identity: RunIdentity,
        task_summary: str,
        current_plan: str,
        recent_steps: list[dict[str, Any]],
        decision_context_digest: str,
        mistake_payload: dict[str, Any],
    ) -> MiniPipelineResult:
        """Execute synthetic high-impact teacher->judge->learning path."""
        trigger = self._resolve_high_impact_trigger(identity)
        if is_feature_enabled(
            "PHASE9_KILL_SWITCH_DISABLE_TEACHER_JUDGE",
            subject_id=str(identity.run_id or ""),
        ):
            return MiniPipelineResult(
                trigger_name=str(trigger.trigger_name),
                teacher_request={},
                teacher_critique={},
                judge_request={},
                judge_verdict={},
                judge_error="phase9_kill_switch_disable_teacher_judge",
                learning_result={
                    "applied": False,
                    "reason": "phase9_kill_switch_disable_teacher_judge",
                },
                feature_flag=None,
            )
        try:
            teacher_request = build_teacher_request(
                identity=identity,
                trigger=trigger.trigger_name,
                severity=Severity.HIGH,
                task_summary=task_summary,
                current_plan=current_plan,
                available_tools=["web.navigate", "web.submit", "fs.write"],
                permissions={"mode": "safe", "high_impact_requires_confirm": True},
                mcp_list=["browser", "filesystem"],
                trust_scores={"browser:web.submit": "low"},
                recent_steps=recent_steps,
                constraints={
                    "max_steps": 10,
                    "max_time_seconds": 180,
                    "allowed_domains": ["example.com"],
                    "confirmation_mode": "explicit",
                    "budget": {
                        "max_teacher_calls": int(self._settings.teacher.max_calls_per_run),
                        "max_judge_calls": int(self._settings.judge.max_calls_per_run),
                    },
                },
                redactor=self._redactor,
            )
        except AdapterError as exc:
            return MiniPipelineResult(
                trigger_name=str(trigger.trigger_name),
                teacher_request={},
                teacher_critique={},
                judge_request={},
                judge_verdict={},
                judge_error=str(exc),
                learning_result={
                    "applied": False,
                    "reason": "ask_user_redaction_validation_failed",
                },
                feature_flag=None,
            )
        await self._emit_message(
            topic=KafkaTopicMap.TEACHER_REQUESTS,
            message=teacher_request.model_dump(mode="json"),
            error_payload={"trigger_name": trigger.trigger_name},
        )
        await self._metrics.record_teacher_call(
            identity=identity,
            trigger_name=trigger.trigger_name,
            tokens=120,
        )

        teacher_started = time.monotonic()
        teacher_critique = await self._teacher_adapter.critique(teacher_request)
        teacher_duration = max(0.0, time.monotonic() - teacher_started)
        teacher_cost = float(teacher_critique.cost_estimate.get("usd", 0.0)) if isinstance(teacher_critique.cost_estimate, dict) else 0.0
        teacher_tokens = int(teacher_critique.cost_estimate.get("tokens", 0) or 0) if isinstance(teacher_critique.cost_estimate, dict) else 0
        record_teacher_judge_call(role="teacher", accepted=None, mode=str(self._settings.teacher.mode))
        record_genai_operation(
            provider="stub" if isinstance(self._teacher_adapter, StubTeacherAdapter) else "external",
            model=type(self._teacher_adapter).__name__,
            operation="teacher.critique",
            component="teacher_judge",
            duration_seconds=teacher_duration,
            prompt_tokens=120,
            completion_tokens=max(0, teacher_tokens),
            cost_usd=max(0.0, teacher_cost),
            role="teacher",
        )
        await self._emit_message(
            topic=KafkaTopicMap.TEACHER_CRITIQUES,
            message=teacher_critique.model_dump(mode="json"),
            error_payload={"verdict": teacher_critique.verdict},
        )

        try:
            judge_request = build_judge_request(
                identity=identity,
                critique_ref=str(teacher_critique.event_id),
                decision_context_digest=decision_context_digest,
                requested_decision=RequestedDecision.APPROVE_PATCH,
                redactor=self._redactor,
            )
        except AdapterError as exc:
            return MiniPipelineResult(
                trigger_name=str(trigger.trigger_name),
                teacher_request=teacher_request.model_dump(mode="json"),
                teacher_critique=teacher_critique.model_dump(mode="json"),
                judge_request={},
                judge_verdict={},
                judge_error=str(exc),
                learning_result={
                    "applied": False,
                    "reason": "ask_user_redaction_validation_failed",
                },
                feature_flag=None,
            )
        await self._emit_message(
            topic=KafkaTopicMap.JUDGE_REQUESTS,
            message=judge_request.model_dump(mode="json"),
            error_payload={"requested_decision": judge_request.requested_decision},
        )

        judge_started = time.monotonic()
        judge_verdict, judge_error = await self._judge_adapter.verdict_safe(judge_request)
        judge_duration = max(0.0, time.monotonic() - judge_started)
        await self._emit_message(
            topic=KafkaTopicMap.JUDGE_VERDICTS,
            message=judge_verdict.model_dump(mode="json"),
            error_payload={
                "accept": judge_verdict.accept,
                "reason_codes": judge_verdict.reason_codes,
            },
        )
        await self._metrics.record_judge_call(
            identity=identity,
            accept=bool(judge_verdict.accept),
            tokens=80,
        )
        record_teacher_judge_call(
            role="judge",
            accepted=bool(judge_verdict.accept),
            mode=str(self._settings.judge.mode),
        )
        record_genai_operation(
            provider="stub" if isinstance(self._judge_adapter, StubJudgeAdapter) else "external",
            model=type(self._judge_adapter).__name__,
            operation="judge.verdict",
            component="teacher_judge",
            duration_seconds=judge_duration,
            prompt_tokens=80,
            completion_tokens=40,
            cost_usd=0.0,
            role="judge",
        )

        feature_flag: PolicyPatchFeatureFlag | None = None
        learning_result: dict[str, Any]
        if judge_verdict.accept:
            patch_id = str(
                teacher_critique.policy_rule_candidate.get("rule_id")
                or f"patch_{identity.step_id}"
            )
            feature_flag = await self._flag_registry.create_flag(
                patch_id=patch_id,
                rollout_percent=25,
                enabled=True,
                scope=PatchScopeType.USER,
                scope_value=identity.user_id_hash,
                metadata={"source": "mini_pipeline"},
                identity=identity,
            )
            gated_payload = dict(mistake_payload)
            gated_payload["feature_flag"] = feature_flag.feature_flag_id
            gated_payload.setdefault(
                "policy_rule",
                str(teacher_critique.policy_rule_candidate.get("trigger_pattern") or "HIGH_IMPACT"),
            )
            learning_result = await self._learning_pipeline.apply(
                judge=JudgeGate(
                    accept=True,
                    score=int(judge_verdict.score),
                    reason_codes=list(judge_verdict.reason_codes),
                ),
                identity=identity,
                mistake_payload=gated_payload,
            )
        else:
            learning_result = {
                "applied": False,
                "reason": "judge_rejected",
                "judge_score": int(judge_verdict.score),
                "reason_codes": list(judge_verdict.reason_codes),
            }

        return MiniPipelineResult(
            trigger_name=str(trigger.trigger_name),
            teacher_request=teacher_request.model_dump(mode="json"),
            teacher_critique=teacher_critique.model_dump(mode="json"),
            judge_request=judge_request.model_dump(mode="json"),
            judge_verdict=judge_verdict.model_dump(mode="json"),
            judge_error=str(judge_error) if judge_error is not None else None,
            learning_result=learning_result,
            feature_flag=(
                asdict(feature_flag)
                if feature_flag is not None
                else None
            ),
        )

    async def _emit_message(
        self,
        *,
        topic: str,
        message: dict[str, Any],
        error_payload: dict[str, Any],
    ) -> None:
        await self._producer.produce(
            topic=topic,
            message=message,
            error_payload=error_payload,
        )

    def _resolve_high_impact_trigger(self, identity: RunIdentity) -> Any:
        events = self._trigger_engine.evaluate(
            TriggerSnapshot(
                high_impact=True,
                step_ids=[identity.step_id],
                metrics_refs={"path": "mini_pipeline"},
            ),
        )
        for event in events:
            if str(event.trigger_name) == TriggerName.HIGH_IMPACT:
                return event
        msg = "high_impact_trigger_not_emitted"
        raise RuntimeError(msg)
