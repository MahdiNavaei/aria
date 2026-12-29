"""Learning-aware dataset builder for QLoRA runs.

Builds SFT-style JSONL examples from:
- runtime lesson files
- learning event logs
- Redis runtime lesson cache (best-effort)
- Kafka learning artifacts (best-effort, bounded timeout)
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import random
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from aria.adapters.kafka.topics import LEARNING_ARTIFACT_TOPIC
from aria.adapters.redis.state_store import StateStore, get_state_store
from aria.config import get_settings
from aria.models.events import EventEnvelope
from aria.utils.logging import get_logger

logger = get_logger(__name__)

_PERSIAN_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")
_WORD_RE = re.compile(r"[A-Za-z0-9_\u0600-\u06FF]+")
_SKILL_APPROVED_STATUSES = {"approved", "active", "learned"}
_POLARITY_FAILURE = "failure"
_POLARITY_SUCCESS = "success"
_POLARITY_NEUTRAL = "neutral"


@dataclass(slots=True)
class QLoRADatasetBuildResult:
    """Result metadata for one dataset materialization run."""

    dataset_path: str
    sample_count: int
    source_counts: dict[str, int]


class QLoRALearningDatasetBuilder:
    """Build compact SFT datasets from ARIA learning traces."""

    def __init__(
        self,
        *,
        output_root: str = "data/qlora/datasets",
        runtime_lessons_path: str = "data/llm/feedback/web_agent_runtime_lessons.jsonl",
        negative_failures_path: str = "data/llm/feedback/negative_failure_memory.jsonl",
        learning_events_globs: tuple[str, ...] = (
            "reports/agent_learning_events.jsonl",
            "reports/**/agent_learning_events.jsonl",
        ),
        teacher_feedback_globs: tuple[str, ...] = (
            "data/teacher/feedback.jsonl",
            "data/teacher/**/feedback*.jsonl",
        ),
        vision_label_globs: tuple[str, ...] = (
            "data/teacher/vision_labels.jsonl",
            "data/teacher/**/vision_labels*.jsonl",
        ),
        skill_globs: tuple[str, ...] = (
            "artifacts/skills/*.json",
            "artifacts/**/skills/*.json",
        ),
        policy_globs: tuple[str, ...] = (
            "artifacts/policies/*.json",
            "artifacts/**/policies/*.json",
        ),
        redis_user_ids: tuple[str, ...] = ("default",),
        kafka_timeout_seconds: float = 1.2,
        max_event_files: int = 24,
        max_samples: int = 1200,
        min_success_ratio: float = 0.25,
        max_failure_ratio: float = 0.70,
        min_prompt_chars: int = 24,
        min_completion_chars: int = 16,
        max_prompt_chars: int = 4500,
        max_completion_chars: int = 2200,
    ) -> None:
        self._output_root = Path(output_root)
        self._runtime_lessons_path = Path(runtime_lessons_path)
        self._negative_failures_path = Path(negative_failures_path)
        self._learning_events_globs = learning_events_globs
        self._teacher_feedback_globs = teacher_feedback_globs
        self._vision_label_globs = vision_label_globs
        self._skill_globs = skill_globs
        self._policy_globs = policy_globs
        self._redis_user_ids = redis_user_ids
        self._kafka_timeout_seconds = max(0.2, float(kafka_timeout_seconds))
        self._max_event_files = max(1, int(max_event_files))
        self._max_samples = max(10, int(max_samples))
        self._min_success_ratio = min(0.95, max(0.0, float(min_success_ratio)))
        self._max_failure_ratio = min(0.95, max(0.05, float(max_failure_ratio)))
        self._min_prompt_chars = max(1, int(min_prompt_chars))
        self._min_completion_chars = max(1, int(min_completion_chars))
        self._max_prompt_chars = max(self._min_prompt_chars, int(max_prompt_chars))
        self._max_completion_chars = max(self._min_completion_chars, int(max_completion_chars))
        self._warned_missing_skill_artifacts = False
        self._warned_missing_policy_artifacts = False

    async def build(
        self,
        *,
        run_id: str,
        role: str,
        existing_dataset_paths: list[str] | None = None,
    ) -> QLoRADatasetBuildResult:
        """Build and persist learning dataset for one run."""
        records: list[dict[str, Any]] = []
        source_counts: dict[str, int] = {}

        file_records = self._collect_runtime_lessons()
        records.extend(file_records)
        source_counts["runtime_lessons_file"] = len(file_records)

        event_records = self._collect_learning_events()
        records.extend(event_records)
        source_counts["learning_events_file"] = len(event_records)

        teacher_records = self._collect_teacher_feedback()
        records.extend(teacher_records)
        source_counts["teacher_feedback_file"] = len(teacher_records)

        vision_records = self._collect_vision_labels()
        records.extend(vision_records)
        source_counts["vision_teacher_labels"] = len(vision_records)

        negative_records = self._collect_negative_failures()
        records.extend(negative_records)
        source_counts["negative_failure_memory_file"] = len(negative_records)

        skill_records = self._collect_skill_patterns()
        records.extend(skill_records)
        source_counts["approved_skills"] = len(skill_records)

        policy_records = self._collect_policy_patterns()
        records.extend(policy_records)
        source_counts["approved_policies"] = len(policy_records)

        redis_records = await self._collect_redis_lessons()
        records.extend(redis_records)
        source_counts["redis_runtime_lessons"] = len(redis_records)

        redis_negative_records = await self._collect_redis_negative_failures()
        records.extend(redis_negative_records)
        source_counts["redis_negative_failures"] = len(redis_negative_records)

        kafka_records = await self._collect_kafka_learning_artifacts()
        records.extend(kafka_records)
        source_counts["kafka_learning_artifacts"] = len(kafka_records)

        source_counts["records_before_role_filter"] = len(records)
        role_filtered = self._filter_for_role(records, role=role)
        source_counts["records_after_role_filter"] = len(role_filtered)

        quality_filtered = self._quality_filter(role_filtered)
        source_counts["records_after_quality_filter"] = len(quality_filtered)

        balanced = self._balance_success_failure(
            quality_filtered,
            seed=f"{run_id}:{role}:balance",
            limit=self._max_samples,
        )
        source_counts["records_after_balance"] = len(balanced)

        deduped = self._dedupe_and_trim(
            balanced,
            limit=self._max_samples,
            seed=f"{run_id}:{role}:dedupe",
        )
        source_counts["records_after_dedupe"] = len(deduped)
        dataset_path = self._output_root / str(role).strip().lower() / f"{run_id}.jsonl"
        dataset_path.parent.mkdir(parents=True, exist_ok=True)

        with dataset_path.open("w", encoding="utf-8") as handle:
            for row in deduped:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")

        if existing_dataset_paths:
            logger.info(
                "QLoRA dataset materialized (learning + existing datasets)",
                run_id=run_id,
                generated_samples=len(deduped),
                existing_dataset_count=len(existing_dataset_paths),
                generated_dataset_path=str(dataset_path),
            )
        else:
            logger.info(
                "QLoRA dataset materialized from learning traces",
                run_id=run_id,
                generated_samples=len(deduped),
                generated_dataset_path=str(dataset_path),
            )

        return QLoRADatasetBuildResult(
            dataset_path=str(dataset_path),
            sample_count=len(deduped),
            source_counts=source_counts,
        )

    def _collect_runtime_lessons(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        if not self._runtime_lessons_path.exists():
            return out
        try:
            lines = self._runtime_lessons_path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return out
        for raw in reversed(lines[-3000:]):
            row = self._safe_json(raw)
            if not isinstance(row, dict):
                continue
            out.append(self._lesson_to_sft(row, source="runtime_lessons_file"))
        return out

    def _collect_learning_events(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        visited: set[str] = set()
        candidates: list[Path] = []
        for pattern in self._learning_events_globs:
            for path in Path(".").glob(pattern):
                key = str(path.resolve())
                if key in visited or not path.is_file():
                    continue
                visited.add(key)
                candidates.append(path)
        def _mtime(path: Path) -> float:
            try:
                return float(path.stat().st_mtime)
            except OSError:
                return 0.0

        candidates.sort(key=_mtime, reverse=True)
        for path in candidates[: self._max_event_files]:
            out.extend(self._parse_learning_event_file(path))
        return out

    def _parse_learning_event_file(self, path: Path) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return rows
        for raw in reversed(lines[-4000:]):
            payload = self._safe_json(raw)
            if not isinstance(payload, dict):
                continue
            event_type = str(payload.get("type") or "").strip().lower()
            if event_type == "action_correlation":
                mapped = self._action_correlation_to_sft(payload, source=f"learning_events:{path.name}")
                if mapped:
                    rows.append(mapped)
            elif event_type == "attempt_summary":
                rows.append(self._attempt_summary_to_sft(payload, source=f"learning_events:{path.name}"))
        return rows

    def _collect_teacher_feedback(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for path in self._resolve_glob_candidates(self._teacher_feedback_globs):
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except OSError:
                continue
            for raw in reversed(lines[-3000:]):
                payload = self._safe_json(raw)
                if not isinstance(payload, dict):
                    continue
                mapped = self._teacher_feedback_to_sft(payload, source=f"teacher_feedback:{path.name}")
                if mapped:
                    rows.append(mapped)
        return rows

    def _collect_vision_labels(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for path in self._resolve_glob_candidates(self._vision_label_globs):
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except OSError:
                continue
            for raw in reversed(lines[-3000:]):
                payload = self._safe_json(raw)
                if not isinstance(payload, dict):
                    continue
                mapped = self._vision_label_to_sft(payload, source=f"vision_teacher:{path.name}")
                if mapped:
                    rows.append(mapped)
        return rows

    def _collect_negative_failures(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        if not self._negative_failures_path.exists():
            return rows
        try:
            lines = self._negative_failures_path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return rows
        for raw in reversed(lines[-4000:]):
            payload = self._safe_json(raw)
            if not isinstance(payload, dict):
                continue
            mapped = self._negative_failure_to_sft(
                payload,
                source=f"negative_failure:{self._negative_failures_path.name}",
            )
            if mapped:
                rows.append(mapped)
        return rows

    def _collect_skill_patterns(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        paths = self._resolve_glob_candidates(self._skill_globs)
        if not paths:
            if not self._warned_missing_skill_artifacts:
                logger.warning(
                    "QLoRA dataset builder found no skill artifacts; successful pattern source unavailable",
                    globs=list(self._skill_globs),
                )
                self._warned_missing_skill_artifacts = True
            return rows
        for path in paths:
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(payload, dict):
                continue
            mapped = self._skill_pattern_to_sft(payload, source=f"skills:{path.name}")
            if mapped:
                rows.append(mapped)
        return rows

    def _collect_policy_patterns(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        paths = self._resolve_glob_candidates(self._policy_globs)
        if not paths:
            if not self._warned_missing_policy_artifacts:
                logger.warning(
                    "QLoRA dataset builder found no policy artifacts; policy guidance source unavailable",
                    globs=list(self._policy_globs),
                )
                self._warned_missing_policy_artifacts = True
            return rows
        for path in paths:
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(payload, dict):
                continue
            mapped = self._policy_pattern_to_sft(payload, source=f"policies:{path.name}")
            if mapped:
                rows.append(mapped)
        return rows

    @staticmethod
    def _resolve_glob_candidates(patterns: tuple[str, ...]) -> list[Path]:
        seen: set[str] = set()
        candidates: list[Path] = []
        for pattern in patterns:
            for path in Path(".").glob(pattern):
                if not path.is_file():
                    continue
                key = str(path.resolve())
                if key in seen:
                    continue
                seen.add(key)
                candidates.append(path)

        def _mtime(path: Path) -> float:
            try:
                return float(path.stat().st_mtime)
            except OSError:
                return 0.0

        candidates.sort(key=_mtime, reverse=True)
        return candidates

    async def _collect_redis_lessons(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        try:
            store = await asyncio.wait_for(get_state_store(), timeout=1.0)
        except Exception:
            return out
        if not isinstance(store, StateStore):
            return out
        for user_id in self._redis_user_ids:
            key = f"runtime_lessons:{str(user_id).strip() or 'default'}"
            try:
                payload = await asyncio.wait_for(store.cache_get(key), timeout=0.5)
            except Exception:
                continue
            if not isinstance(payload, list):
                continue
            for item in payload[-120:]:
                if isinstance(item, dict):
                    out.append(self._lesson_to_sft(item, source="redis_runtime_lessons"))
        return out

    async def _collect_redis_negative_failures(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        try:
            store = await asyncio.wait_for(get_state_store(), timeout=1.0)
        except Exception:
            return out
        if not isinstance(store, StateStore):
            return out
        for user_id in self._redis_user_ids:
            key = f"negative_failures:{str(user_id).strip() or 'default'}"
            try:
                payload = await asyncio.wait_for(store.cache_get(key), timeout=0.5)
            except Exception:
                continue
            if not isinstance(payload, list):
                continue
            for item in payload[-160:]:
                if not isinstance(item, dict):
                    continue
                mapped = self._negative_failure_to_sft(item, source="redis_negative_failures")
                if mapped:
                    out.append(mapped)
        return out

    async def _collect_kafka_learning_artifacts(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        try:
            from aiokafka import AIOKafkaConsumer  # noqa: PLC0415
        except Exception:
            return out

        settings = get_settings().kafka
        group_id = f"qlora-dataset-{int(time.time())}"
        consumer = AIOKafkaConsumer(
            LEARNING_ARTIFACT_TOPIC,
            bootstrap_servers=settings.bootstrap_servers,
            group_id=group_id,
            auto_offset_reset="latest",
            enable_auto_commit=False,
            value_deserializer=EventEnvelope.from_kafka_message,
        )
        try:
            await consumer.start()
            deadline = time.monotonic() + self._kafka_timeout_seconds
            while time.monotonic() < deadline:
                batch = await consumer.getmany(timeout_ms=250, max_records=80)
                found = False
                for _tp, messages in batch.items():
                    for msg in messages:
                        event: EventEnvelope = msg.value
                        payload = event.payload if isinstance(event.payload, dict) else {}
                        mapped = self._learning_artifact_to_sft(payload)
                        if mapped:
                            out.append(mapped)
                            if str(payload.get("kind") or "").strip().lower() == "teacher_feedback_ready":
                                self._persist_teacher_feedback_payload(payload)
                            found = True
                if not found:
                    break
        except Exception as exc:  # noqa: BLE001
            logger.debug("Kafka learning artifact sample skipped", error=str(exc))
        finally:
            with contextlib.suppress(Exception):
                await consumer.stop()
        return out

    @staticmethod
    def _persist_teacher_feedback_payload(payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict):
            return
        trace_id = str(payload.get("trace_id") or "").strip()
        feedback_id = str(payload.get("feedback_id") or "").strip()
        if not trace_id and not feedback_id:
            return
        target = Path("data") / "teacher" / "feedback.jsonl"
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
        except OSError:
            return

    @staticmethod
    def _safe_json(raw: str) -> dict[str, Any] | None:
        line = str(raw or "").strip()
        if not line:
            return None
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            return None
        if isinstance(payload, dict):
            return payload
        return None

    @staticmethod
    def _to_record(
        *,
        prompt: str,
        completion: str,
        source: str,
        score: float,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        text_prompt = str(prompt).strip()
        text_completion = str(completion).strip()
        meta = dict(metadata or {})
        meta["source"] = source
        meta["score"] = max(0.0, min(1.0, float(score)))
        return {
            "prompt": text_prompt,
            "completion": text_completion,
            "metadata": meta,
        }

    def _lesson_to_sft(self, lesson: dict[str, Any], *, source: str) -> dict[str, Any]:
        goal = str(lesson.get("goal") or lesson.get("instruction") or "").strip()
        error = str(lesson.get("error") or lesson.get("last_error") or "").strip()
        failed_capability = str(
            lesson.get("failed_capability") or lesson.get("capability") or "",
        ).strip()
        params_summary = str(lesson.get("params_summary") or "").strip()
        error_signature = str(lesson.get("error_signature") or error).strip()
        suggestion = str(lesson.get("suggestion") or "").strip()
        if not suggestion:
            suggestion = (
                "Observe first, switch strategy, and avoid repeating the same failed action sequence."
            )
        prompt = (
            f"Task:\n{goal}\n\n"
            f"Previous failure:\n{error}\n\n"
            f"Failed capability:\n{failed_capability or 'unknown'}\n\n"
            f"Failed params:\n{params_summary or '{}'}\n\n"
            f"Error signature:\n{error_signature}\n\n"
            f"Do not suggest again: {failed_capability or 'same failed step'} "
            "with the same parameters.\n\n"
            "Provide the next safer and more effective action policy."
        )
        return self._to_record(
            prompt=prompt,
            completion=suggestion,
            source=source,
            score=0.72,
            metadata={
                "polarity": _POLARITY_FAILURE,
                "domain": str(lesson.get("domain") or "").strip().lower(),
                "task_class": str(lesson.get("task_class") or lesson.get("domain") or "").strip().lower(),
                "capability": failed_capability,
                "error_signature": error_signature[:240],
            },
        )

    def _attempt_summary_to_sft(self, payload: dict[str, Any], *, source: str) -> dict[str, Any]:
        goal = str(payload.get("goal") or "").strip()
        capability = str(payload.get("failed_capability") or "").strip()
        error = str(payload.get("error") or "").strip()
        params = payload.get("parameters") if isinstance(payload.get("parameters"), dict) else {}
        params_summary = json.dumps(params, ensure_ascii=False, sort_keys=True)
        completion = (
            f"Do not suggest again: {capability or 'the same failed step'} with the same parameters. "
            "Re-observe state, pick a different tactic, and validate before committing."
        )
        prompt = (
            f"Goal:\n{goal}\n\n"
            f"Failed capability:\n{capability}\n\n"
            f"Failed parameters:\n{params_summary}\n\n"
            f"Observed error:\n{error}\n\n"
            "What should be changed in the next attempt?"
        )
        return self._to_record(
            prompt=prompt,
            completion=completion,
            source=source,
            score=0.68,
            metadata={
                "polarity": _POLARITY_FAILURE,
                "domain": str(payload.get("domain") or "").strip().lower(),
                "task_class": str(payload.get("task_class") or payload.get("domain") or "").strip().lower(),
                "capability": capability,
                "error_signature": error[:240],
            },
        )

    def _action_correlation_to_sft(self, payload: dict[str, Any], *, source: str) -> dict[str, Any] | None:
        action = str(payload.get("action") or "").strip()
        result = payload.get("result")
        if not action or not isinstance(result, dict):
            return None
        success = bool(result.get("success"))
        reasoning = str(payload.get("reasoning") or payload.get("why_this_action") or "").strip()
        error = str(result.get("error") or "").strip()
        if success:
            prompt = (
                f"Action:\n{action}\n\n"
                f"Reasoning:\n{reasoning}\n\n"
                "Summarize why this was a good action pattern."
            )
            completion = (
                f"Use '{action}' when the same preconditions hold. "
                "Keep this reasoning pattern and verify state right after execution."
            )
            return self._to_record(
                prompt=prompt,
                completion=completion,
                source=source,
                score=0.84,
                metadata={
                    "polarity": _POLARITY_SUCCESS,
                    "domain": str(payload.get("domain") or "").strip().lower(),
                    "task_class": str(payload.get("task_class") or payload.get("domain") or "").strip().lower(),
                    "capability": action,
                },
            )

        prompt = (
            f"Failed action:\n{action}\n\n"
            f"Reasoning used:\n{reasoning}\n\n"
            f"Failure:\n{error}\n\n"
            f"Do not suggest again: {action}\n\n"
            "How should the policy change next time?"
        )
        completion = (
            f"Do not suggest again: {action}. "
            "Re-observe environment, choose a different capability, and add a guard condition before retry."
        )
        return self._to_record(
            prompt=prompt,
            completion=completion,
            source=source,
            score=0.74,
            metadata={
                "polarity": _POLARITY_FAILURE,
                "domain": str(payload.get("domain") or "").strip().lower(),
                "task_class": str(payload.get("task_class") or payload.get("domain") or "").strip().lower(),
                "capability": action,
                "error_signature": error[:240],
            },
        )

    def _learning_artifact_to_sft(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        kind = str(payload.get("kind") or "").strip().lower()
        if kind == "decision_guard_assessment":
            reason = str(payload.get("reason") or "").strip()
            recommendation = str(payload.get("recommendation") or "").strip()
            if not recommendation:
                recommendation = "Change strategy and gather fresh observation."
            prompt = (
                f"Decision guard reason:\n{reason}\n\n"
                "Provide the correct next policy for the agent."
            )
            return self._to_record(
                prompt=prompt,
                completion=recommendation,
                source="kafka_learning_artifacts",
                score=0.79,
                metadata={
                    "polarity": _POLARITY_FAILURE,
                    "task_class": "general",
                    "domain": str(payload.get("domain") or "").strip().lower(),
                },
            )
        if kind == "runtime_lesson":
            return self._lesson_to_sft(payload, source="kafka_learning_artifacts")
        if kind == "teacher_feedback_ready":
            return self._teacher_feedback_to_sft(payload, source="kafka_learning_artifacts")
        return None

    def _teacher_feedback_to_sft(
        self,
        payload: dict[str, Any],
        *,
        source: str,
    ) -> dict[str, Any] | None:
        goal = str(payload.get("goal") or "").strip()
        summary = str(payload.get("summary") or "").strip()
        verdict = str(payload.get("verdict") or "").strip().lower()
        task_class = str(payload.get("task_class") or payload.get("domain") or "general").strip()
        correction = str(payload.get("correction") or "").strip()
        confidence = str(payload.get("confidence") or "").strip().lower()
        decision_action = str(payload.get("decision_action") or "").strip().lower()
        learning_weight_raw = payload.get("learning_weight")
        try:
            learning_weight = float(learning_weight_raw) if learning_weight_raw is not None else 0.0
        except (TypeError, ValueError):
            learning_weight = 0.0
        suggestions_raw = payload.get("suggestions", [])
        avoid_patterns = payload.get("avoid_patterns")
        suggestion_lines: list[str] = []
        if isinstance(suggestions_raw, list):
            for item in suggestions_raw[:4]:
                if isinstance(item, dict):
                    action = str(item.get("action") or "").strip()
                    rationale = str(item.get("rationale") or "").strip()
                    if action:
                        suggestion_lines.append(
                            f"- {action}" + (f" ({rationale})" if rationale else ""),
                        )
        if not goal and not summary and not correction and not suggestion_lines:
            return None
        suggestion_text = (
            "\n".join(suggestion_lines) if suggestion_lines else "- Re-observe and pick a safer strategy."
        )
        correction_text = correction or "Re-check current state and choose one improved next step before retry."
        blocked_actions: list[str] = []
        if isinstance(avoid_patterns, list):
            for item in avoid_patterns[:3]:
                if not isinstance(item, dict):
                    continue
                capability = str(item.get("capability") or "").strip()
                params = item.get("parameters") if isinstance(item.get("parameters"), dict) else {}
                params_text = json.dumps(params, ensure_ascii=False, sort_keys=True) if params else "{}"
                if capability:
                    blocked_actions.append(f"{capability} {params_text}")
        blocked_text = (
            "\n".join(f"- {value}" for value in blocked_actions)
            if blocked_actions
            else "- same failed action pattern in this trace"
        )
        prompt = (
            f"Task class: {task_class}\n"
            f"Goal: {goal or 'unknown'}\n"
            f"Teacher verdict: {verdict or 'needs_review'}\n"
            f"Teacher confidence: {confidence or 'unknown'}\n"
            f"Teacher summary: {summary or 'n/a'}\n\n"
            f"Do not suggest again:\n{blocked_text}\n\n"
            "Provide the next policy update for this class of tasks."
        )
        completion = (
            "Teacher-guided policy update:\n"
            f"- Immediate correction: {correction_text}\n"
            f"{suggestion_text}\n"
            + (f"- Decision action: {decision_action}\n" if decision_action else "")
            + "Always verify safety before repeating previously failed actions."
        )
        base_score = 0.82 if verdict == "approve" else 0.67
        if correction:
            base_score = min(0.9, base_score + 0.03)
        if learning_weight > 0:
            base_score = min(0.95, base_score + min(0.05, learning_weight * 0.05))
        confidence_boost = {"high": 0.03, "medium": 0.01, "low": -0.02}.get(confidence, 0.0)
        return self._to_record(
            prompt=prompt,
            completion=completion,
            source=source,
            score=max(0.0, min(1.0, base_score + confidence_boost)),
            metadata={
                "polarity": _POLARITY_SUCCESS if verdict == "approve" else _POLARITY_FAILURE,
                "domain": str(payload.get("domain") or task_class).strip().lower(),
                "task_class": task_class.lower(),
                "teacher_verdict": verdict or "needs_review",
                "teacher_confidence": confidence or "unknown",
                "decision_action": decision_action or "unknown",
                "learning_weight": learning_weight,
            },
        )

    def _vision_label_to_sft(self, payload: dict[str, Any], *, source: str) -> dict[str, Any] | None:
        prompt_text = str(payload.get("prompt") or "").strip()
        output_text = str(payload.get("output") or "").strip()
        image_ref = str(payload.get("image_ref") or "").strip()
        if not output_text:
            return None
        prompt = (
            "Vision supervision example.\n"
            f"Image reference: {image_ref or 'unknown'}\n"
            f"Teacher request: {prompt_text or 'Describe actionable UI elements.'}\n\n"
            "Provide a compact actionable scene description."
        )
        return self._to_record(
            prompt=prompt,
            completion=output_text,
            source=source,
            score=0.74,
            metadata={
                "polarity": _POLARITY_SUCCESS,
                "domain": "vision",
                "task_class": "vision",
            },
        )

    def _negative_failure_to_sft(self, payload: dict[str, Any], *, source: str) -> dict[str, Any] | None:
        capability = str(payload.get("capability") or "").strip()
        error_signature = str(payload.get("error_signature") or payload.get("error") or "").strip()
        goal = str(payload.get("goal") or "").strip()
        domain = str(payload.get("domain") or "general").strip().lower()
        params_summary = str(payload.get("params_summary") or "{}").strip()
        if not capability and not error_signature:
            return None
        count = int(payload.get("count") or 1)
        prompt = (
            f"Goal:\n{goal or 'unknown'}\n\n"
            f"Domain:\n{domain}\n\n"
            f"Failed capability:\n{capability or 'unknown'}\n\n"
            f"Failed parameters:\n{params_summary}\n\n"
            f"Error signature:\n{error_signature or 'unknown'}\n\n"
            f"Observed failure repeat count:\n{count}\n\n"
            f"Do not suggest again: {capability or 'same failed step'} with these parameters.\n\n"
            "Provide a safer alternative strategy."
        )
        completion = (
            f"Do not suggest again: {capability or 'the same failed step'} with the same parameters. "
            "Re-observe state, choose a different capability or changed parameters, and verify checkpoint after action."
        )
        return self._to_record(
            prompt=prompt,
            completion=completion,
            source=source,
            score=0.75,
            metadata={
                "polarity": _POLARITY_FAILURE,
                "domain": domain,
                "task_class": domain,
                "capability": capability,
                "error_signature": error_signature[:240],
            },
        )

    def _skill_pattern_to_sft(self, payload: dict[str, Any], *, source: str) -> dict[str, Any] | None:
        status = str(payload.get("status") or payload.get("state") or "approved").strip().lower()
        if status not in _SKILL_APPROVED_STATUSES:
            return None
        description = str(payload.get("description") or payload.get("summary") or "").strip()
        if not description:
            return None
        skill_id = str(payload.get("skill_id") or payload.get("id") or "").strip()
        success_rate = float(payload.get("success_rate") or 0.0)
        use_count = int(payload.get("use_count") or 0)
        domain = str(payload.get("domain") or skill_id.split(".")[0] if skill_id else "general").strip().lower()
        prompt = (
            f"Approved skill pattern:\n{skill_id or 'unknown_skill'}\n\n"
            f"Domain:\n{domain}\n\n"
            f"Success rate:\n{success_rate:.2f}\n\n"
            f"Usage count:\n{use_count}\n\n"
            f"Pattern description:\n{description}\n\n"
            "Summarize how to reuse this successful pattern safely."
        )
        completion = (
            f"Prefer this pattern when preconditions are similar: {description}. "
            "Validate the preconditions first, then apply the same sequence with checkpoints."
        )
        return self._to_record(
            prompt=prompt,
            completion=completion,
            source=source,
            score=min(0.95, 0.78 + max(0.0, success_rate) * 0.15),
            metadata={
                "polarity": _POLARITY_SUCCESS,
                "domain": domain,
                "task_class": domain,
                "capability": skill_id,
            },
        )

    def _policy_pattern_to_sft(self, payload: dict[str, Any], *, source: str) -> dict[str, Any] | None:
        status = str(payload.get("status") or payload.get("state") or "approved").strip().lower()
        if status not in _SKILL_APPROVED_STATUSES:
            return None
        condition = str(payload.get("condition") or payload.get("when") or "").strip()
        action = str(payload.get("action") or payload.get("then") or "").strip()
        prohibition = str(payload.get("prohibition") or payload.get("dont") or "").strip()
        if not condition and not action and not prohibition:
            return None
        policy_id = str(payload.get("policy_id") or payload.get("id") or "").strip()
        domain = str(payload.get("domain") or "general").strip().lower()
        prompt = (
            f"Approved policy:\n{policy_id or 'policy'}\n\n"
            f"Domain:\n{domain}\n\n"
            f"Condition:\n{condition or 'n/a'}\n\n"
            f"Preferred action:\n{action or 'n/a'}\n\n"
            f"Do-not action:\n{prohibition or 'n/a'}\n\n"
            "Write a concise policy-following response."
        )
        completion = (
            f"When {condition or 'conditions match'}, do {action or 'the approved safe action'}. "
            f"Do not do {prohibition or 'unsafe or previously rejected actions'}."
        )
        return self._to_record(
            prompt=prompt,
            completion=completion,
            source=source,
            score=0.8,
            metadata={
                "polarity": _POLARITY_SUCCESS,
                "domain": domain,
                "task_class": domain,
                "capability": policy_id,
            },
        )

    def _dedupe_and_trim(
        self,
        rows: list[dict[str, Any]],
        *,
        limit: int,
        seed: str,
    ) -> list[dict[str, Any]]:
        """Stable shuffle then dedupe to reduce ordering bias across sources."""
        rng = random.Random(hashlib.sha256(seed.encode("utf-8")).hexdigest())
        shuffled = list(rows)
        rng.shuffle(shuffled)

        deduped: list[dict[str, Any]] = []
        seen_exact: set[str] = set()
        seen_semantic: set[str] = set()
        for row in shuffled:
            prompt = str(row.get("prompt") or "").strip()
            completion = str(row.get("completion") or "").strip()
            if not prompt or not completion:
                continue
            key = hashlib.sha256(f"{prompt}\n{completion}".encode("utf-8")).hexdigest()
            semantic_key = self._semantic_pair_key(prompt, completion)
            if key in seen_exact or semantic_key in seen_semantic:
                continue
            seen_exact.add(key)
            seen_semantic.add(semantic_key)
            deduped.append(row)
            if len(deduped) >= max(1, int(limit)):
                break
        return deduped

    @staticmethod
    def _semantic_pair_key(prompt: str, completion: str) -> str:
        """Approximate semantic dedupe key using normalized token prefixes."""
        prompt_tokens = [token.lower() for token in _WORD_RE.findall(prompt) if len(token) >= 3]
        completion_tokens = [token.lower() for token in _WORD_RE.findall(completion) if len(token) >= 3]
        prompt_sig = " ".join(prompt_tokens[:22])
        completion_sig = " ".join(completion_tokens[:18])
        return hashlib.sha256(f"{prompt_sig}|{completion_sig}".encode("utf-8")).hexdigest()

    def _balance_success_failure(
        self,
        rows: list[dict[str, Any]],
        *,
        seed: str,
        limit: int,
    ) -> list[dict[str, Any]]:
        """Ensure a minimum fraction of success examples and cap failure dominance."""
        successes: list[dict[str, Any]] = []
        failures: list[dict[str, Any]] = []
        neutral: list[dict[str, Any]] = []
        for row in rows:
            meta = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
            polarity = str(meta.get("polarity") or _POLARITY_NEUTRAL).strip().lower()
            if polarity == _POLARITY_SUCCESS:
                successes.append(row)
            elif polarity == _POLARITY_FAILURE:
                failures.append(row)
            else:
                neutral.append(row)

        rng = random.Random(hashlib.sha256(seed.encode("utf-8")).hexdigest())
        rng.shuffle(successes)
        rng.shuffle(failures)
        rng.shuffle(neutral)

        cap = max(1, int(limit))
        target_success = int(cap * self._min_success_ratio)
        max_failure = int(cap * self._max_failure_ratio)

        picked: list[dict[str, Any]] = []
        picked.extend(successes[:target_success])

        remaining = cap - len(picked)
        if remaining <= 0:
            return picked[:cap]

        allowed_failures = min(len(failures), max_failure)
        # Keep enough room for neutral samples.
        want_failures = min(allowed_failures, max(0, remaining - min(len(neutral), remaining // 2)))
        picked.extend(failures[:want_failures])
        remaining = cap - len(picked)
        if remaining <= 0:
            return picked[:cap]

        picked.extend(neutral[:remaining])
        remaining = cap - len(picked)
        if remaining <= 0:
            return picked[:cap]

        # Backfill with extra successes then failures as needed.
        picked.extend(successes[target_success : target_success + remaining])
        remaining = cap - len(picked)
        if remaining <= 0:
            return picked[:cap]
        picked.extend(failures[want_failures : want_failures + remaining])
        return picked[:cap]

    def _quality_filter(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Lightweight readability/length checks to reduce junk SFT rows."""
        filtered: list[dict[str, Any]] = []
        for row in rows:
            prompt = str(row.get("prompt") or "").strip()
            completion = str(row.get("completion") or "").strip()
            if len(prompt) < self._min_prompt_chars or len(completion) < self._min_completion_chars:
                continue
            if len(prompt) > self._max_prompt_chars or len(completion) > self._max_completion_chars:
                continue
            # Must have enough word-like tokens.
            if len(_WORD_RE.findall(prompt)) < 6:
                continue
            filtered.append(row)
        return filtered

    @staticmethod
    def _detect_language(text: str) -> str:
        if not str(text or "").strip():
            return "en"
        has_fa = bool(_PERSIAN_RE.search(text))
        has_en = bool(re.search(r"[A-Za-z]", text))
        if has_fa and has_en:
            return "mixed"
        if has_fa:
            return "fa"
        return "en"

    def _filter_for_role(self, rows: list[dict[str, Any]], *, role: str) -> list[dict[str, Any]]:
        """Avoid training one role on unrelated domains/tasks when metadata is present."""
        role_norm = str(role or "").strip().lower()
        if not role_norm:
            return list(rows)

        out: list[dict[str, Any]] = []
        for row in rows:
            meta = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
            domain = str(meta.get("domain") or "").strip().lower()
            task_class = str(meta.get("task_class") or domain or "").strip().lower()
            prompt = str(row.get("prompt") or "")

            if role_norm in {"vision", "eye"}:
                if task_class not in {"vision", "vlm"} and domain not in {"vision"}:
                    continue
            elif role_norm in {"coder", "coding"}:
                if task_class and task_class not in {"coding", "code", "cursor"} and domain not in {"coding", "cursor"}:
                    continue
            elif role_norm in {"brain_persian"}:
                if self._detect_language(prompt) not in {"fa", "mixed"}:
                    continue
            elif role_norm in {"brain"}:
                # Keep general + web/desktop; drop pure vision/coding-only examples.
                if task_class in {"vision", "vlm"}:
                    continue
            out.append(row)
        return out
