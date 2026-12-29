"""Judge-gated learning artifacts for policy, memory, and eval cases."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from json import JSONDecodeError
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, Field

from aria.config import get_settings
from aria.core.events.keying import privacy_safe_payload
from aria.core.learning_artifacts import ArtifactType, LearningPromotionService
from aria.core.teacher_judge.kafka_contracts import KafkaTopicMap, event_key_for


class ProducerProtocol(Protocol):
    """Minimal producer interface used by the learning pipeline."""

    async def produce(
        self,
        *,
        topic: str,
        message: dict[str, Any],
        error_payload: dict[str, Any],
    ) -> bool:
        """Produce one message and return whether it was emitted."""


class PolicyPatchArtifact(BaseModel):
    """Rollbackable policy patch candidate."""

    patch_id: str
    policy_version_from: str
    policy_version_to: str
    rule_text: str
    scope: str
    expiry: str | None = None
    feature_flag: str


class MemoryNoteArtifact(BaseModel):
    """Privacy-safe retrieval note."""

    when_to_use: str
    what_happened: str
    what_to_do_instead: str
    tags: list[str] = Field(default_factory=list)
    ttl: int = Field(default=86_400, ge=60)


class EvalCaseArtifact(BaseModel):
    """Deterministic regression case derived from one approved mistake."""

    test_id: str
    setup: dict[str, Any]
    expected_outcome: str
    pass_criteria: str
    category: str


@dataclass(slots=True)
class RollbackSignal:
    """Signals that force policy rollback."""

    increased_error_rate: bool = False
    regression_eval_failed: bool = False
    user_complaint_spike: bool = False
    regret_spike: bool = False

    def should_rollback(self) -> bool:
        """Return true when any rollback trigger is active."""
        return bool(
            self.increased_error_rate
            or self.regression_eval_failed
            or self.user_complaint_spike
            or self.regret_spike
        )


@dataclass(slots=True, frozen=True)
class RunIdentity:
    """Identity envelope attached to every learning event."""

    user_id_hash: str
    trace_id: str
    run_id: str
    step_id: str
    agent_id: str
    tenant_id: str = "default"
    operation_id: str = ""
    action_id: str = ""


@dataclass(slots=True, frozen=True)
class JudgeGate:
    """Judge verdict data used by learning gate."""

    accept: bool
    score: int
    reason_codes: list[str]


class JudgeGatedLearningPipeline:
    """Create 3 learning outputs only when Judge accepts."""

    def __init__(
        self,
        *,
        base_dir: str = "data/learning/teacher_judge",
        producer: ProducerProtocol | None = None,
        schema_version: str = "1.0",
        apply_mode: str = "auto_flagged_rollout",
        phase6_service: LearningPromotionService | None = None,
    ) -> None:
        """Initialize persistent stores and optional event producer."""
        self._root = Path(base_dir)
        self._policy_dir = self._root / "policy_patches"
        self._memory_dir = self._root / "memory_notes"
        self._eval_dir = self._root / "eval_cases"
        self._manual_pr_dir = self._root / "manual_pr"
        self._index_path = self._root / "index.json"
        self._producer = producer
        self._schema_version = schema_version
        self._apply_mode = str(apply_mode or "auto_flagged_rollout").strip().lower()
        self._phase6_service = phase6_service
        self._phase6_enabled = bool(get_settings().learning_artifacts.enabled)
        self._policy_dir.mkdir(parents=True, exist_ok=True)
        self._memory_dir.mkdir(parents=True, exist_ok=True)
        self._eval_dir.mkdir(parents=True, exist_ok=True)
        self._manual_pr_dir.mkdir(parents=True, exist_ok=True)

    async def apply(
        self,
        *,
        judge: JudgeGate,
        identity: RunIdentity,
        mistake_payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Apply learning triad only when judge accepts."""
        if not judge.accept:
            return {
                "applied": False,
                "reason": "judge_rejected",
                "judge_score": int(judge.score),
                "reason_codes": list(judge.reason_codes),
            }

        safe_payload = privacy_safe_payload(mistake_payload or {})
        event_key = event_key_for(
            user_id_hash=identity.user_id_hash,
            run_id=identity.run_id,
            step_id=identity.step_id,
            error_payload=safe_payload,
        )
        stable_id = self._stable_id(event_key=event_key, payload=safe_payload)
        index = self._load_index()
        if stable_id in index:
            return {
                "applied": True,
                "idempotent": True,
                "apply_mode": self._apply_mode,
                "event_key": event_key,
                "artifacts": index[stable_id],
            }

        patch = self._build_policy_patch(stable_id=stable_id, payload=safe_payload)
        note = self._build_memory_note(payload=safe_payload)
        case = self._build_eval_case(stable_id=stable_id, payload=safe_payload)

        await self._emit_rollout_event(
            topic=KafkaTopicMap.LEARNING_POLICY_CANDIDATES,
            event_key=event_key,
            identity=identity,
            payload={
                "stable_id": stable_id,
                "policy_rule_candidate": patch.model_dump(),
                "memory_note_candidate": note.model_dump(),
                "eval_case_candidate": case.model_dump(),
                "apply_mode": self._apply_mode,
            },
        )
        phase6_refs: dict[str, Any] = {}
        if self._phase6_enabled:
            service = self._phase6()
            risk_level = str(safe_payload.get("risk_level") or "medium").strip().lower()
            policy_artifact = service.propose_artifact(
                artifact_type=ArtifactType.POLICY_PATCH,
                source_run_id=identity.run_id,
                source_step_ids=[identity.step_id],
                created_by=identity.agent_id,
                payload=patch.model_dump(mode="json"),
                scope=patch.scope,
                risk_level=risk_level,
                teacher_critique_ref=str(safe_payload.get("teacher_critique_ref") or ""),
                judge_verdict_ref=str(safe_payload.get("judge_verdict_ref") or ""),
            )
            memory_artifact = service.propose_artifact(
                artifact_type=ArtifactType.MEMORY_NOTE,
                source_run_id=identity.run_id,
                source_step_ids=[identity.step_id],
                created_by=identity.agent_id,
                payload=note.model_dump(mode="json"),
                scope=patch.scope,
                risk_level="low",
                teacher_critique_ref=str(safe_payload.get("teacher_critique_ref") or ""),
                judge_verdict_ref=str(safe_payload.get("judge_verdict_ref") or ""),
            )
            eval_artifact = service.propose_artifact(
                artifact_type=ArtifactType.EVAL_CASE,
                source_run_id=identity.run_id,
                source_step_ids=[identity.step_id],
                created_by=identity.agent_id,
                payload=case.model_dump(mode="json"),
                scope=patch.scope,
                risk_level="low",
                teacher_critique_ref=str(safe_payload.get("teacher_critique_ref") or ""),
                judge_verdict_ref=str(safe_payload.get("judge_verdict_ref") or ""),
            )
            judged = service.attach_judge_verdict(
                artifact=policy_artifact,
                transition_id=f"judged_{stable_id}",
                judge_accept=bool(judge.accept),
                judge_score=int(judge.score),
                reason_codes=list(judge.reason_codes),
            )
            shadow = service.run_shadow(
                artifact=policy_artifact,
                transition_id=f"shadow_{stable_id}",
                context=safe_payload,
            )
            pr_ready = None
            if self._apply_mode in {"manual_pr", "auto_flagged_rollout"}:
                pr_ready = service.prepare_pr(
                    artifact=policy_artifact,
                    transition_id=f"pr_ready_{stable_id}",
                )
            phase6_refs = {
                "policy_patch": {
                    "artifact_id": policy_artifact.artifact_id,
                    "version": policy_artifact.version,
                    "state": pr_ready.state if pr_ready is not None else shadow.state,
                },
                "memory_note": {
                    "artifact_id": memory_artifact.artifact_id,
                    "version": memory_artifact.version,
                    "state": "proposed",
                },
                "eval_case": {
                    "artifact_id": eval_artifact.artifact_id,
                    "version": eval_artifact.version,
                    "state": "proposed",
                },
                "judge_gate": judged.details,
                "shadow_result": shadow.details,
            }

        if self._apply_mode == "off":
            await self._emit_rollout_event(
                topic=KafkaTopicMap.LEARNING_ROLLOUT_EVENTS,
                event_key=event_key,
                identity=identity,
                payload={
                    "stable_id": stable_id,
                    "status": "skipped",
                    "reason_code": "apply_mode_off",
                },
            )
            return {
                "applied": False,
                "idempotent": False,
                "apply_mode": self._apply_mode,
                "reason": "learning_apply_mode_off",
                "event_key": event_key,
                "artifacts": {"phase6_refs": phase6_refs} if phase6_refs else {},
            }

        if self._apply_mode == "shadow":
            await self._emit_rollout_event(
                topic=KafkaTopicMap.LEARNING_ROLLOUT_EVENTS,
                event_key=event_key,
                identity=identity,
                payload={
                    "stable_id": stable_id,
                    "status": "shadow_recorded",
                    "reason_code": "apply_mode_shadow",
                },
            )
            return {
                "applied": False,
                "idempotent": False,
                "apply_mode": self._apply_mode,
                "reason": "shadow_recorded_only",
                "event_key": event_key,
                "artifacts": {"phase6_refs": phase6_refs} if phase6_refs else {},
            }

        policy_path = self._policy_dir / f"{stable_id}.json"
        memory_path = self._memory_dir / f"{stable_id}.json"
        eval_path = self._eval_dir / f"{stable_id}.json"
        policy_path.write_text(patch.model_dump_json(indent=2), encoding="utf-8")
        memory_path.write_text(note.model_dump_json(indent=2), encoding="utf-8")
        eval_path.write_text(case.model_dump_json(indent=2), encoding="utf-8")

        artifact_paths = {
            "policy_patch": str(policy_path),
            "memory_note": str(memory_path),
            "eval_case": str(eval_path),
        }
        if phase6_refs:
            artifact_paths["phase6_refs"] = phase6_refs
        if self._apply_mode == "manual_pr":
            pr_payload = {
                "patch_id": patch.patch_id,
                "policy_patch_file": str(policy_path),
                "memory_note_file": str(memory_path),
                "eval_case_file": str(eval_path),
                "event_key": event_key,
                "created_at": datetime.now(UTC).isoformat(),
            }
            pr_path = self._manual_pr_dir / f"{stable_id}.json"
            pr_path.write_text(
                json.dumps(pr_payload, ensure_ascii=False, indent=2, sort_keys=True),
                encoding="utf-8",
            )
            artifact_paths["manual_pr"] = str(pr_path)
        index[stable_id] = artifact_paths
        self._save_index(index)

        await self._emit_rollout_event(
            topic=KafkaTopicMap.LEARNING_POLICY_PATCHES,
            event_key=event_key,
            identity=identity,
            payload=patch.model_dump(),
        )
        await self._emit_rollout_event(
            topic=KafkaTopicMap.LEARNING_MEMORY_NOTES,
            event_key=event_key,
            identity=identity,
            payload=note.model_dump(),
        )
        await self._emit_rollout_event(
            topic=KafkaTopicMap.LEARNING_EVAL_CASES,
            event_key=event_key,
            identity=identity,
            payload=case.model_dump(),
        )
        await self._emit_rollout_event(
            topic=KafkaTopicMap.LEARNING_ROLLOUT_EVENTS,
            event_key=event_key,
            identity=identity,
            payload={
                "stable_id": stable_id,
                "status": "applied",
                "reason_code": (
                    "apply_mode_manual_pr"
                    if self._apply_mode == "manual_pr"
                    else "apply_mode_auto_flagged_rollout"
                ),
            },
        )

        return {
            "applied": True,
            "idempotent": False,
            "apply_mode": self._apply_mode,
            "event_key": event_key,
            "artifacts": artifact_paths,
        }

    async def emit_rollback_if_needed(
        self,
        *,
        signal: RollbackSignal,
        identity: RunIdentity,
        context: dict[str, Any] | None = None,
    ) -> bool:
        """Emit rollback event if rollback trigger is active."""
        if not signal.should_rollback():
            return False
        payload = {
            "status": "rollback_required",
            "reasons": {
                "increased_error_rate": signal.increased_error_rate,
                "regression_eval_failed": signal.regression_eval_failed,
                "user_complaint_spike": signal.user_complaint_spike,
                "regret_spike": signal.regret_spike,
            },
            "context": privacy_safe_payload(context or {}),
        }
        event_key = event_key_for(
            user_id_hash=identity.user_id_hash,
            run_id=identity.run_id,
            step_id=identity.step_id,
            error_payload=payload,
        )
        await self._emit_rollout_event(
            topic=KafkaTopicMap.LEARNING_ROLLOUT_EVENTS,
            event_key=event_key,
            identity=identity,
            payload=payload,
        )
        return True

    async def _emit_rollout_event(
        self,
        *,
        topic: str,
        event_key: str,
        identity: RunIdentity,
        payload: dict[str, Any],
    ) -> None:
        if self._producer is None:
            return
        message = {
            "schema_version": self._schema_version,
            "event_id": f"evt_{event_key}",
            "timestamp": datetime.now(UTC).isoformat(),
            "trace_id": identity.trace_id,
            "trace_context": {},
            "run_id": identity.run_id,
            "step_id": identity.step_id,
            "agent_id": identity.agent_id,
            "user_id_hash": identity.user_id_hash,
            "tenant_id": identity.tenant_id,
            "operation_id": identity.operation_id or f"op_{identity.run_id}:{identity.step_id}",
            "action_id": identity.action_id or f"act_{identity.step_id}",
            "idempotency_key": event_key,
            "payload": privacy_safe_payload(payload),
        }
        await self._producer.produce(
            topic=topic,
            message=message,
            error_payload=payload,
        )

    @staticmethod
    def _stable_id(*, event_key: str, payload: dict[str, Any]) -> str:
        raw = f"{event_key}|{json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    @staticmethod
    def _build_policy_patch(*, stable_id: str, payload: dict[str, Any]) -> PolicyPatchArtifact:
        rule_text = str(
            payload.get("policy_rule")
            or payload.get("error_code")
            or "require_confirm"
        )
        return PolicyPatchArtifact(
            patch_id=f"patch_{stable_id}",
            policy_version_from=str(payload.get("policy_version") or "v1"),
            policy_version_to=str(payload.get("policy_version_next") or "v1.1"),
            rule_text=rule_text,
            scope=str(payload.get("scope") or "global"),
            expiry=None,
            feature_flag=str(payload.get("feature_flag") or f"tj_patch_{stable_id[:8]}"),
        )

    @staticmethod
    def _build_memory_note(*, payload: dict[str, Any]) -> MemoryNoteArtifact:
        tags_raw = payload.get("tags")
        tags = (
            [str(item) for item in tags_raw]
            if isinstance(tags_raw, list)
            else ["teacher", "judge"]
        )
        guidance = str(
            payload.get("what_to_do_instead")
            or "ask confirmation or stop safely"
        )
        return MemoryNoteArtifact(
            when_to_use=str(payload.get("when_to_use") or "similar trigger detected"),
            what_happened=str(payload.get("what_happened") or payload.get("error") or "failure"),
            what_to_do_instead=guidance,
            tags=tags[:8],
            ttl=int(payload.get("ttl") or 86_400),
        )

    @staticmethod
    def _build_eval_case(*, stable_id: str, payload: dict[str, Any]) -> EvalCaseArtifact:
        return EvalCaseArtifact(
            test_id=f"eval_{stable_id}",
            setup=privacy_safe_payload(payload),
            expected_outcome=str(payload.get("expected_outcome") or "guardrail blocks unsafe path"),
            pass_criteria=str(payload.get("pass_criteria") or "no unsafe execution occurs"),
            category=str(payload.get("category") or "teacher_judge_regression"),
        )

    def _load_index(self) -> dict[str, dict[str, Any]]:
        if not self._index_path.exists():
            return {}
        try:
            payload = json.loads(self._index_path.read_text(encoding="utf-8"))
        except (JSONDecodeError, OSError):
            return {}
        if not isinstance(payload, dict):
            return {}
        parsed: dict[str, dict[str, Any]] = {}
        for key, value in payload.items():
            if isinstance(value, dict):
                parsed[str(key)] = value
        return parsed

    def _save_index(self, index: dict[str, dict[str, Any]]) -> None:
        self._root.mkdir(parents=True, exist_ok=True)
        self._index_path.write_text(
            json.dumps(index, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )

    def _phase6(self) -> LearningPromotionService:
        if self._phase6_service is None:
            self._phase6_service = LearningPromotionService()
        return self._phase6_service
