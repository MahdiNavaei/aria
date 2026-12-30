"""Learning Guardrails for ARIA.

Integrates Trust constraints, Teacher feedback, failure taxonomy, replay
verification, and ETAC activation records.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any, Protocol
from uuid import uuid4

from pydantic import BaseModel, Field

from aria.core.task_scope import current_task_scope
from aria.core.trust import LearningConstraints, TrustLevel, get_trust_envelope
from aria.core.trust.constraints import get_learning_constraints_for_level
from aria.failures import get_analyzer as get_failure_analyzer
from aria.replay import get_replay_engine
from aria.replay.result import ReplayStatus
from aria.routing import get_record_store
from aria.teacher import LearningAction, get_teacher_analyzer
from aria.utils.logging import get_logger

logger = get_logger(__name__)

_AGING_RECOVERY_CONFIDENCE = 0.4
_AGING_CONFIDENCE_THRESHOLD = 0.3


class _TrustEnvelopeLike(Protocol):
    @property
    def level(self) -> TrustLevel:
        """Return current trust level."""


class _TeacherFeedbackLike(Protocol):
    feedback_id: str


class _TeacherDecisionLike(Protocol):
    action: LearningAction
    learning_weight: float


class _TeacherAnalyzerLike(Protocol):
    async def analyze_trace(
        self,
        trace_id: str,
        task_description: str | None = None,
    ) -> tuple[_TeacherFeedbackLike, _TeacherDecisionLike]:
        """Analyze trace and return feedback plus learning decision."""


class _FailureAnalyzerLike(Protocol):
    async def record_failure(
        self,
        error_message: str,
        error_type: str = "Error",
        stack_trace: str | None = None,
        context: dict[str, object] | None = None,
        component: str | None = None,
    ) -> object:
        """Record one failure record."""


class _ReplayResultLike(Protocol):
    status: ReplayStatus


class _ReplayEngineLike(Protocol):
    async def replay(self, trace_id: str) -> _ReplayResultLike:
        """Replay one trace."""


class LearningState(str, Enum):
    """Lifecycle state of a learned item."""

    CANDIDATE = "candidate"
    VALIDATING = "validating"
    QUARANTINED = "quarantined"
    ACTIVE = "active"
    AGING = "aging"
    RETIRED = "retired"


class LearningSource(str, Enum):
    """Source of a learned item."""

    EXECUTION = "execution"
    TEACHER = "teacher"
    HUMAN = "human"
    ROLLBACK = "rollback"


class LearnedItem(BaseModel):
    """A unit of learned knowledge (skill/policy/uiref/constraint)."""

    item_id: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    item_type: str
    domain: str
    name: str
    description: str
    content: dict[str, Any] = Field(default_factory=dict)

    state: LearningState = LearningState.CANDIDATE
    validation_traces: list[str] = Field(default_factory=list)
    required_validations: int = 3

    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    last_used: datetime | None = None
    use_count: int = 0
    success_count: int = 0
    failure_count: int = 0

    source: LearningSource = LearningSource.EXECUTION
    source_trace_id: str | None = None
    teacher_feedback_id: str | None = None
    routing_record_ids: list[str] = Field(default_factory=list)
    last_reviewed_at: datetime | None = None

    @property
    def success_rate(self) -> float:
        """Return observed success rate."""
        total = self.success_count + self.failure_count
        if total == 0:
            return 0.0
        return self.success_count / total

    @property
    def is_validated(self) -> bool:
        """Return True when item reached required multi-trace validations."""
        return len(self.validation_traces) >= self.required_validations

    def add_validation(self, trace_id: str, *, success: bool) -> None:
        """Add a validation outcome for a trace."""
        if success:
            if trace_id not in self.validation_traces:
                self.validation_traces.append(trace_id)
            self.success_count += 1
            return
        self.failure_count += 1


class LearningGuardrails:
    """Central gate for all learning operations."""

    def __init__(
        self,
        *,
        trust_envelope: _TrustEnvelopeLike | None = None,
        teacher_analyzer: _TeacherAnalyzerLike | None = None,
        failure_analyzer: _FailureAnalyzerLike | None = None,
        replay_engine: _ReplayEngineLike | None = None,
    ) -> None:
        """Initialize guardrails with pluggable dependencies for testability."""
        self._trust_envelope = trust_envelope or get_trust_envelope()
        self._teacher_analyzer = teacher_analyzer or get_teacher_analyzer()
        self._failure_analyzer = failure_analyzer or get_failure_analyzer()
        self._replay_engine = replay_engine or get_replay_engine()

        self._items: dict[str, LearnedItem] = {}

    async def propose_learning(  # noqa: PLR0913
        self,
        item_type: str,
        name: str,
        content: dict[str, Any],
        source_trace_id: str,
        domain: str = "job_apply",
        source: LearningSource = LearningSource.EXECUTION,
    ) -> LearnedItem | None:
        """Create a new candidate learning item if trust constraints allow it."""
        if current_task_scope() is not None:
            return None
        constraints = self._get_learning_constraints()
        if not self._is_learning_allowed(item_type, constraints):
            logger.warning(
                "Learning blocked by trust constraints",
                trust_level=constraints.trust_level.value,
                item_type=item_type,
                name=name,
            )
            return None

        required_validations = self._required_validations_for(item_type, constraints)
        state = (
            LearningState.QUARANTINED
            if item_type == "skill" and constraints.require_validation_for_skills
            else LearningState.CANDIDATE
        )

        item = LearnedItem(
            item_type=item_type,
            domain=domain,
            name=name,
            description=f"Learned from trace {source_trace_id}",
            content=content,
            state=state,
            source=source,
            source_trace_id=source_trace_id,
            required_validations=required_validations,
            confidence=self._initial_confidence_for_level(constraints.trust_level),
            routing_record_ids=self._collect_routing_record_ids(source_trace_id),
        )
        self._items[item.item_id] = item
        logger.info(
            "Learning candidate proposed",
            item_id=item.item_id,
            item_type=item.item_type,
            required_validations=item.required_validations,
            state=item.state.value,
        )
        return item

    async def validate_learning(
        self,
        item_id: str,
        trace_id: str,
        *,
        success: bool,
    ) -> bool:
        """Register validation signal and trigger promotion flow when eligible."""
        if current_task_scope() is not None:
            return False
        item = self._items.get(item_id)
        if item is None:
            return False

        item.add_validation(trace_id, success=success)
        item.last_reviewed_at = datetime.now(UTC)

        if not success:
            await self._record_learning_failure(
                item=item,
                trace_id=trace_id,
                error_message="Learning validation failed",
            )
            return True

        if item.is_validated:
            item.state = LearningState.VALIDATING
            await self._review_for_promotion(item)
            return True

        if item.state == LearningState.CANDIDATE:
            item.state = LearningState.VALIDATING
        return True

    async def promote_learning(self, item_id: str, *, teacher_approved: bool = False) -> bool:
        """Promote validated learning to ACTIVE if all constraints are satisfied."""
        # Legacy teacher_approved is not an authoritative Judge grant.
        if current_task_scope() is not None:
            return False
        item = self._items.get(item_id)
        if item is None:
            return False

        constraints = self._get_learning_constraints()
        if not item.is_validated:
            logger.warning(
                "Promotion blocked: not enough validation traces",
                item_id=item_id,
                got=len(item.validation_traces),
                required=item.required_validations,
            )
            return False

        if (
            item.success_count + item.failure_count > 0
            and item.success_rate < constraints.min_success_rate_for_learning
        ):
            logger.warning(
                "Promotion blocked: success rate below threshold",
                item_id=item_id,
                success_rate=item.success_rate,
                required=constraints.min_success_rate_for_learning,
            )
            return False

        if item.source_trace_id and not teacher_approved and item.teacher_feedback_id is None:
            logger.warning("Promotion blocked: teacher approval is missing", item_id=item_id)
            return False

        item.state = LearningState.ACTIVE
        item.confidence = min(1.0, max(item.confidence, 0.6))
        item.last_reviewed_at = datetime.now(UTC)
        logger.info("Learning promoted", item_id=item.item_id, confidence=item.confidence)
        return True

    async def quarantine_learning(self, item_id: str, reason: str) -> bool:
        """Move an item to quarantine."""
        if current_task_scope() is not None:
            return False
        item = self._items.get(item_id)
        if item is None:
            return False
        item.state = LearningState.QUARANTINED
        item.last_reviewed_at = datetime.now(UTC)
        logger.warning("Learning quarantined", item_id=item_id, reason=reason)
        return True

    async def record_usage(
        self,
        item_id: str,
        *,
        success: bool,
        trace_id: str | None = None,
        error_message: str | None = None,
    ) -> None:
        """Record runtime usage signal for confidence tracking and demotion."""
        if current_task_scope() is not None:
            return
        item = self._items.get(item_id)
        if item is None:
            return

        item.use_count += 1
        item.last_used = datetime.now(UTC)

        if success:
            item.success_count += 1
            item.confidence = min(1.0, item.confidence + 0.02)
            if item.state == LearningState.AGING and item.confidence >= _AGING_RECOVERY_CONFIDENCE:
                item.state = LearningState.ACTIVE
            return

        item.failure_count += 1
        item.confidence = max(0.0, item.confidence - 0.08)
        await self._record_learning_failure(
            item=item,
            trace_id=trace_id,
            error_message=error_message or "Learning usage failed",
        )

        constraints = self._get_learning_constraints()
        if item.failure_count >= constraints.auto_demote_after_failures:
            await self.quarantine_learning(item.item_id, "Auto-demoted due to repeated failures")

    async def apply_decay(self) -> None:
        """Decay confidence for stale learnings and retire very old ones."""
        if current_task_scope() is not None:
            return
        constraints = self._get_learning_constraints()
        now = datetime.now(UTC)
        max_age = timedelta(days=max(1, constraints.max_age_days_for_learning))

        for item in self._items.values():
            if item.state not in {LearningState.ACTIVE, LearningState.AGING}:
                continue

            reference = item.last_used or item.created_at
            age = now - reference
            if age > max_age:
                item.state = LearningState.RETIRED
                item.confidence = max(0.0, item.confidence - 0.2)
                continue

            if age > timedelta(hours=24):
                decay = 0.01 * (age.total_seconds() / 86_400)
                item.confidence = max(0.0, item.confidence - decay)
                if item.confidence < _AGING_CONFIDENCE_THRESHOLD:
                    item.state = LearningState.AGING

    async def rollback_learning(self, item_id: str, reason: str) -> bool:
        """Retire a learning item and add a negative-learning constraint."""
        if current_task_scope() is not None:
            return False
        item = self._items.get(item_id)
        if item is None:
            return False

        item.state = LearningState.RETIRED
        constraint = LearnedItem(
            item_type="constraint",
            domain=item.domain,
            name=f"not_{item.name}",
            description=f"Negative learning generated from rollback: {reason}",
            content={
                "original_item_id": item_id,
                "original_item_name": item.name,
                "original_content": item.content,
                "reason": reason,
            },
            state=LearningState.ACTIVE,
            required_validations=0,
            confidence=0.9,
            source=LearningSource.ROLLBACK,
        )
        self._items[constraint.item_id] = constraint
        logger.warning(
            "Learning rolled back",
            item_id=item_id,
            constraint_id=constraint.item_id,
            reason=reason,
        )
        return True

    def get_item(self, item_id: str) -> LearnedItem | None:
        """Return one learned item by id."""
        if current_task_scope() is not None:
            return None
        return self._items.get(item_id)

    def get_active_items(
        self,
        item_type: str | None = None,
        domain: str | None = None,
    ) -> list[LearnedItem]:
        """Return all active learnings, optionally filtered by type/domain."""
        if current_task_scope() is not None:
            return []
        items = []
        for item in self._items.values():
            if item.state != LearningState.ACTIVE:
                continue
            if item_type and item.item_type != item_type:
                continue
            if domain and item.domain != domain:
                continue
            items.append(item)
        return items

    def get_constraints(self, domain: str | None = None) -> list[LearnedItem]:
        """Return active negative-learning constraints."""
        if current_task_scope() is not None:
            return []
        constraints = []
        for item in self._items.values():
            if item.item_type != "constraint" or item.state != LearningState.ACTIVE:
                continue
            if domain and item.domain != domain:
                continue
            constraints.append(item)
        return constraints

    async def _review_for_promotion(self, item: LearnedItem) -> None:
        # Keep scoped learning in the independent Judge-gated pipeline, not
        # the legacy automatic promotion path (including missing trace cases).
        if current_task_scope() is not None:
            return
        constraints = self._get_learning_constraints()
        if item.success_rate < constraints.min_success_rate_for_learning:
            await self.quarantine_learning(
                item.item_id,
                "Validation success rate is below trust threshold",
            )
            return

        replay_ok = await self._verify_with_replay(item.source_trace_id)
        if not replay_ok:
            await self.quarantine_learning(item.item_id, "Replay validation failed")
            return

        if item.source_trace_id is None:
            await self.promote_learning(item.item_id, teacher_approved=True)
            return

        teacher_action, learning_weight = await self._request_teacher_review(item)
        if teacher_action == LearningAction.PROMOTE:
            await self.promote_learning(item.item_id, teacher_approved=True)
            return
        if teacher_action == LearningAction.PARTIAL:
            item.confidence = max(0.0, min(1.0, item.confidence * learning_weight))
            await self.quarantine_learning(item.item_id, "Teacher requested partial learning")
            return
        if teacher_action == LearningAction.REJECT:
            await self.rollback_learning(item.item_id, "Teacher rejected learning")
            return
        await self.quarantine_learning(item.item_id, "Teacher held/quarantined learning")

    async def _request_teacher_review(self, item: LearnedItem) -> tuple[LearningAction, float]:
        if item.source_trace_id is None:
            return LearningAction.HOLD, 0.0

        try:
            feedback, decision = await self._teacher_analyzer.analyze_trace(
                item.source_trace_id,
                task_description=f"Learning review for {item.name}",
            )
            item.teacher_feedback_id = feedback.feedback_id
            item.last_reviewed_at = datetime.now(UTC)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Teacher review failed", item_id=item.item_id, error=str(exc))
            return LearningAction.HOLD, 0.0
        else:
            return decision.action, decision.learning_weight

    async def _verify_with_replay(self, trace_id: str | None) -> bool:
        if trace_id is None:
            return True
        try:
            result = await self._replay_engine.replay(trace_id)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Replay validation failed", trace_id=trace_id, error=str(exc))
            return False
        else:
            return result.status == ReplayStatus.SUCCESS

    async def _record_learning_failure(
        self,
        item: LearnedItem,
        trace_id: str | None,
        error_message: str,
    ) -> None:
        try:
            await self._failure_analyzer.record_failure(
                error_message=error_message,
                error_type="LearningGuardrailError",
                context={
                    "item_id": item.item_id,
                    "item_type": item.item_type,
                    "domain": item.domain,
                    "trace_id": trace_id,
                },
                component="learning.guardrails",
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Failed to record learning failure",
                item_id=item.item_id,
                error=str(exc),
            )

    def _get_learning_constraints(self) -> LearningConstraints:
        level = self._trust_envelope.level
        return get_learning_constraints_for_level(level)

    @staticmethod
    def _required_validations_for(item_type: str, constraints: LearningConstraints) -> int:
        if item_type == "skill":
            return max(3, constraints.min_similar_traces_for_skill)
        return 3

    @staticmethod
    def _initial_confidence_for_level(level: TrustLevel) -> float:
        if level == TrustLevel.HIGH:
            return 0.65
        if level == TrustLevel.MEDIUM:
            return 0.5
        return 0.3

    @staticmethod
    def _is_learning_allowed(item_type: str, constraints: LearningConstraints) -> bool:
        normalized = item_type.lower().strip()
        if normalized == "skill":
            return constraints.allow_skill_learning
        if normalized in {"policy", "pattern"}:
            return constraints.allow_policy_learning
        if normalized in {"uiref", "ui_ref"}:
            return constraints.allow_uiref_learning
        if normalized == "constraint":
            return True
        return constraints.allow_policy_learning

    @staticmethod
    def _collect_routing_record_ids(trace_id: str) -> list[str]:
        try:
            records = get_record_store().get_for_trace(trace_id)
            return [record.record_id for record in records]
        except Exception:  # noqa: BLE001
            return []


_guardrails: LearningGuardrails | None = None


def get_learning_guardrails() -> LearningGuardrails:
    """Return singleton LearningGuardrails instance."""
    global _guardrails  # noqa: PLW0603
    if _guardrails is None:
        _guardrails = LearningGuardrails()
    return _guardrails
