---
title: "Phase 15: Trust Envelope — سیستم خودتنظیم اعتماد"
version: v1
date: "2026-02-05"
status: pending
priority: critical
depends_on: ["phase-14"]
enables: ["phase-16", "phase-18", "phase-20"]
is_new: true
---

# فاز ۱۵: Trust Envelope (Runtime Confidence Control) 🆕

## 🎯 هدف فاز

پیاده‌سازی **Trust Envelope** — یک سیستم خودتنظیم که:
- **سطح اعتماد ARIA به خودش** را در real-time کنترل می‌کند
- از **overconfidence** جلوگیری می‌کند
- **محدودیت‌های اجرا و یادگیری** را بر اساس trust تنظیم می‌کند
- **تصمیم می‌گیرد** چه زمانی به انسان مراجعه کند

## 🧠 مفهوم کلیدی

### چرا Trust Envelope لازم است؟

بدون Trust Envelope:
```
ARIA: "من 95% مطمئنم!" → اشتباه می‌کند → یاد می‌گیرد اشتباه → بدتر می‌شود
```

با Trust Envelope:
```
ARIA: "من 95% مطمئنم، اما Trust Envelope می‌گوید MEDIUM"
      → محدودیت‌ها فعال می‌شوند
      → از انسان تأیید می‌گیرد
      → یادگیری کنترل‌شده
```

### سه سطح Trust

| سطح | معنی | محدودیت‌ها |
|-----|------|-----------|
| **HIGH** | محیط آشنا، skill‌های stable، success rate بالا | اجرای کامل، یادگیری فعال |
| **MEDIUM** | محیط نیمه‌آشنا، برخی uncertainty | تأیید برای اقدامات برگشت‌ناپذیر، یادگیری با validation |
| **LOW** | محیط ناآشنا، skill‌های aging، failure‌های اخیر | فقط read-only، no learning، HITL برای همه چیز |

## 📐 معماری

```
┌─────────────────────────────────────────────────────────────────┐
│                         Trust Envelope                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐         │
│  │   Signals   │───▶│  Evaluator  │───▶│   Level     │         │
│  │  Collector  │    │             │    │ (H/M/L)     │         │
│  └─────────────┘    └─────────────┘    └──────┬──────┘         │
│                                                │                 │
│        Signals:                         Constrains:              │
│        • Skill confidence              ┌───────▼───────┐        │
│        • Environment familiarity       │  Execution    │        │
│        • Recent success rate           │  Constraints  │        │
│        • Time since last failure       └───────────────┘        │
│        • Domain match                  ┌───────────────┐        │
│        • User feedback                 │   Learning    │        │
│                                        │  Constraints  │        │
│                                        └───────────────┘        │
│                                        ┌───────────────┐        │
│                                        │     HITL      │        │
│                                        │   Triggers    │        │
│                                        └───────────────┘        │
└─────────────────────────────────────────────────────────────────┘
```

## 📋 پیش‌نیازها

```bash
# ✅ فاز ۱۴ تکمیل شده باشد
python -c "from aria.core.artifacts import get_artifact_store; print('Artifacts OK')"
python -c "from aria.events.bus import get_event_bus; print('EventBus OK')"
```

### فایل‌های جدید

```
WorkFinder/
├── src/aria/
│   └── core/
│       └── trust/
│           ├── __init__.py
│           ├── envelope.py         # TrustEnvelope core
│           ├── signals.py          # TrustSignal definitions
│           ├── evaluator.py        # Trust level evaluation
│           ├── constraints.py      # Execution constraints
│           └── integration.py      # Integration with Brain
└── config/
    └── trust.yaml                  # Trust configuration
```

---

## گام ۱: Trust Level و Signals

### پرامپت Codex

```
Create Trust Envelope core in src/aria/core/trust/:

Reference: Self-modifying systems, Confidence calibration

```python
# src/aria/core/trust/__init__.py
"""
Trust Envelope for ARIA.

Provides runtime confidence control and self-regulation.
"""

from .envelope import TrustEnvelope, TrustLevel, get_trust_envelope
from .signals import TrustSignal, SignalType, collect_signals
from .constraints import ExecutionConstraints, LearningConstraints

__all__ = [
    "TrustEnvelope",
    "TrustLevel",
    "get_trust_envelope",
    "TrustSignal",
    "SignalType",
    "collect_signals",
    "ExecutionConstraints",
    "LearningConstraints",
]
```

```python
# src/aria/core/trust/envelope.py
"""
Trust Envelope - Runtime Confidence Control.

The Trust Envelope is ARIA's self-regulation mechanism that:
1. Monitors trust signals in real-time
2. Evaluates current trust level
3. Applies constraints based on trust
4. Triggers HITL when needed
"""

from enum import Enum
from datetime import datetime, timedelta
from typing import Any, Callable, Awaitable
from pydantic import BaseModel, Field
from uuid import uuid4

from aria.utils.logging import get_logger
from aria.events.bus import get_event_bus

logger = get_logger(__name__)


class TrustLevel(str, Enum):
    """
    Trust levels for ARIA's self-confidence.
    
    These levels constrain what ARIA can do:
    - HIGH: Full autonomy, active learning
    - MEDIUM: Cautious execution, validated learning
    - LOW: Read-only, no learning, always ask human
    """
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TrustState(BaseModel):
    """Current state of the trust envelope."""
    
    # Current level
    level: TrustLevel = TrustLevel.MEDIUM
    
    # Confidence scores (0.0 - 1.0)
    environment_confidence: float = 0.5
    skill_confidence: float = 0.5
    execution_confidence: float = 0.5
    
    # Composite score
    composite_score: float = 0.5
    
    # History
    level_history: list[tuple[datetime, TrustLevel]] = Field(default_factory=list)
    last_evaluation: datetime | None = None
    
    # Triggers
    last_failure_at: datetime | None = None
    consecutive_successes: int = 0
    consecutive_failures: int = 0
    
    # Context
    current_domain: str | None = None
    current_session_id: str | None = None
    
    def record_level_change(self, new_level: TrustLevel) -> None:
        """Record a level change."""
        if new_level != self.level:
            self.level_history.append((datetime.utcnow(), self.level))
            self.level = new_level
            
            # Keep only last 100 changes
            if len(self.level_history) > 100:
                self.level_history = self.level_history[-100:]


class TrustEnvelope:
    """
    Runtime Trust Envelope for ARIA.
    
    Continuously evaluates trust signals and maintains
    a trust level that constrains execution and learning.
    """
    
    def __init__(self):
        self._state = TrustState()
        self._signal_collectors: list[Callable[[], Awaitable[dict]]] = []
        self._level_callbacks: list[Callable[[TrustLevel], Awaitable[None]]] = []
        
        # Thresholds (configurable)
        self._high_threshold = 0.75
        self._low_threshold = 0.35
        
        # Decay settings
        self._confidence_decay_per_hour = 0.02
        self._failure_penalty = 0.15
        self._success_boost = 0.05
        
        # Cooldown
        self._min_time_in_low = timedelta(minutes=5)
        self._entered_low_at: datetime | None = None
    
    @property
    def level(self) -> TrustLevel:
        """Get current trust level."""
        return self._state.level
    
    @property
    def state(self) -> TrustState:
        """Get full trust state."""
        return self._state
    
    async def evaluate(self) -> TrustLevel:
        """
        Evaluate current trust level based on all signals.
        
        Returns the new trust level.
        """
        # Collect signals
        signals = await self._collect_all_signals()
        
        # Compute individual confidences
        self._state.environment_confidence = signals.get("environment", 0.5)
        self._state.skill_confidence = signals.get("skill", 0.5)
        self._state.execution_confidence = signals.get("execution", 0.5)
        
        # Apply time decay
        self._apply_decay()
        
        # Compute composite score
        # Weighted average (environment is most important)
        self._state.composite_score = (
            self._state.environment_confidence * 0.4 +
            self._state.skill_confidence * 0.35 +
            self._state.execution_confidence * 0.25
        )
        
        # Determine level
        new_level = self._determine_level(self._state.composite_score)
        
        # Check cooldown for leaving LOW
        if self._state.level == TrustLevel.LOW and new_level != TrustLevel.LOW:
            if self._entered_low_at:
                time_in_low = datetime.utcnow() - self._entered_low_at
                if time_in_low < self._min_time_in_low:
                    # Stay in LOW
                    new_level = TrustLevel.LOW
        
        # Record change
        if new_level != self._state.level:
            old_level = self._state.level
            self._state.record_level_change(new_level)
            
            if new_level == TrustLevel.LOW:
                self._entered_low_at = datetime.utcnow()
            
            logger.info(
                "Trust level changed",
                old_level=old_level.value,
                new_level=new_level.value,
                composite_score=round(self._state.composite_score, 3),
            )
            
            # Notify callbacks
            for callback in self._level_callbacks:
                try:
                    await callback(new_level)
                except Exception as e:
                    logger.error(f"Level callback error: {e}")
            
            # Emit event
            await self._emit_level_change(old_level, new_level)
        
        self._state.last_evaluation = datetime.utcnow()
        return new_level
    
    def _determine_level(self, score: float) -> TrustLevel:
        """Determine trust level from composite score."""
        if score >= self._high_threshold:
            return TrustLevel.HIGH
        elif score <= self._low_threshold:
            return TrustLevel.LOW
        else:
            return TrustLevel.MEDIUM
    
    async def _collect_all_signals(self) -> dict[str, float]:
        """Collect signals from all registered collectors."""
        signals = {
            "environment": 0.5,
            "skill": 0.5,
            "execution": 0.5,
        }
        
        for collector in self._signal_collectors:
            try:
                collected = await collector()
                signals.update(collected)
            except Exception as e:
                logger.warning(f"Signal collector error: {e}")
        
        return signals
    
    def _apply_decay(self) -> None:
        """Apply time-based confidence decay."""
        if self._state.last_evaluation:
            hours_since = (datetime.utcnow() - self._state.last_evaluation).total_seconds() / 3600
            decay = self._confidence_decay_per_hour * hours_since
            
            self._state.environment_confidence = max(0.1, self._state.environment_confidence - decay)
            self._state.skill_confidence = max(0.1, self._state.skill_confidence - decay)
            self._state.execution_confidence = max(0.1, self._state.execution_confidence - decay)
    
    async def record_success(self) -> None:
        """Record a successful execution."""
        self._state.consecutive_successes += 1
        self._state.consecutive_failures = 0
        
        # Boost execution confidence
        self._state.execution_confidence = min(
            1.0,
            self._state.execution_confidence + self._success_boost
        )
        
        await self.evaluate()
    
    async def record_failure(self, severity: str = "medium") -> None:
        """Record a failed execution."""
        self._state.consecutive_failures += 1
        self._state.consecutive_successes = 0
        self._state.last_failure_at = datetime.utcnow()
        
        # Penalty based on severity
        penalty_multiplier = {
            "low": 0.5,
            "medium": 1.0,
            "high": 2.0,
        }.get(severity, 1.0)
        
        penalty = self._failure_penalty * penalty_multiplier
        
        self._state.execution_confidence = max(
            0.0,
            self._state.execution_confidence - penalty
        )
        
        # Multiple consecutive failures → extra penalty
        if self._state.consecutive_failures >= 3:
            self._state.skill_confidence = max(
                0.0,
                self._state.skill_confidence - self._failure_penalty
            )
        
        await self.evaluate()
    
    async def enter_domain(self, domain: str, familiarity: float = 0.5) -> None:
        """Enter a new domain context."""
        self._state.current_domain = domain
        self._state.environment_confidence = familiarity
        
        await self.evaluate()
    
    def register_signal_collector(
        self,
        collector: Callable[[], Awaitable[dict]]
    ) -> None:
        """Register a signal collector."""
        self._signal_collectors.append(collector)
    
    def on_level_change(
        self,
        callback: Callable[[TrustLevel], Awaitable[None]]
    ) -> None:
        """Register callback for level changes."""
        self._level_callbacks.append(callback)
    
    async def _emit_level_change(
        self,
        old_level: TrustLevel,
        new_level: TrustLevel
    ) -> None:
        """Emit trust level change event."""
        try:
            bus = await get_event_bus()
            await bus.publish(
                topic="aria.trust",
                event_type="trust.level_changed",
                payload={
                    "old_level": old_level.value,
                    "new_level": new_level.value,
                    "composite_score": self._state.composite_score,
                    "environment_confidence": self._state.environment_confidence,
                    "skill_confidence": self._state.skill_confidence,
                    "execution_confidence": self._state.execution_confidence,
                    "consecutive_failures": self._state.consecutive_failures,
                },
                source="trust_envelope",
                session_id=self._state.current_session_id,
            )
        except Exception as e:
            logger.warning(f"Failed to emit trust event: {e}")
    
    def get_constraints(self) -> "ExecutionConstraints":
        """Get execution constraints based on current trust level."""
        from .constraints import get_constraints_for_level
        return get_constraints_for_level(self._state.level)
    
    def should_ask_human(self, action_type: str) -> bool:
        """Check if we should ask human for this action type."""
        constraints = self.get_constraints()
        return constraints.should_ask_human(action_type)


# Singleton
_trust_envelope: TrustEnvelope | None = None


def get_trust_envelope() -> TrustEnvelope:
    """Get the global trust envelope."""
    global _trust_envelope
    if _trust_envelope is None:
        _trust_envelope = TrustEnvelope()
    return _trust_envelope
```

---

## گام ۲: Execution Constraints

### پرامپت Codex

```
Create execution constraints based on trust level:

```python
# src/aria/core/trust/constraints.py
"""
Execution and Learning Constraints based on Trust Level.

These constraints are enforced by the Brain and other components.
"""

from enum import Enum
from typing import Literal
from pydantic import BaseModel, Field

from .envelope import TrustLevel


class ActionCategory(str, Enum):
    """Categories of actions with different risk levels."""
    READ_ONLY = "read_only"           # Observe, navigate, read
    REVERSIBLE = "reversible"          # Click, fill (can undo)
    IRREVERSIBLE = "irreversible"      # Submit, delete, send
    FINANCIAL = "financial"            # Payment, billing
    DESTRUCTIVE = "destructive"        # Delete account, unsubscribe


class ExecutionConstraints(BaseModel):
    """
    Constraints on execution based on trust level.
    
    These constraints are checked before executing any action.
    """
    trust_level: TrustLevel
    
    # Action permissions
    allowed_categories: list[ActionCategory] = Field(default_factory=list)
    blocked_categories: list[ActionCategory] = Field(default_factory=list)
    
    # HITL requirements
    require_human_for: list[ActionCategory] = Field(default_factory=list)
    
    # Capability restrictions
    blocked_capabilities: list[str] = Field(default_factory=list)
    
    # Rate limiting
    max_actions_per_minute: int = 60
    max_retries_per_step: int = 3
    
    # Timeouts
    max_step_timeout_ms: int = 30000
    
    # Execution mode
    dry_run_mode: bool = False
    
    def is_allowed(self, category: ActionCategory) -> bool:
        """Check if action category is allowed."""
        if category in self.blocked_categories:
            return False
        if self.allowed_categories and category not in self.allowed_categories:
            return False
        return True
    
    def should_ask_human(self, action_type: str) -> bool:
        """Check if human confirmation is required."""
        # Map action types to categories
        category_map = {
            "web.submit": ActionCategory.IRREVERSIBLE,
            "web.click": ActionCategory.REVERSIBLE,
            "web.fill": ActionCategory.REVERSIBLE,
            "web.navigate": ActionCategory.READ_ONLY,
            "job.apply": ActionCategory.IRREVERSIBLE,
            "job.submit_form": ActionCategory.IRREVERSIBLE,
            "desktop.delete": ActionCategory.DESTRUCTIVE,
            "payment.submit": ActionCategory.FINANCIAL,
        }
        
        category = category_map.get(action_type)
        if category and category in self.require_human_for:
            return True
        
        return False
    
    def is_capability_blocked(self, capability: str) -> bool:
        """Check if capability is blocked."""
        for blocked in self.blocked_capabilities:
            if capability.startswith(blocked) or capability == blocked:
                return True
        return False


class LearningConstraints(BaseModel):
    """
    Constraints on learning based on trust level.
    
    Controls when and how ARIA learns from executions.
    """
    trust_level: TrustLevel
    
    # Learning permissions
    allow_skill_learning: bool = True
    allow_policy_learning: bool = True
    allow_uiref_learning: bool = True
    
    # Validation requirements
    require_validation_for_skills: bool = False
    min_similar_traces_for_skill: int = 3
    
    # Promotion rules
    auto_promote_after_successes: int = 5
    auto_demote_after_failures: int = 2
    
    # Quality gates
    min_success_rate_for_learning: float = 0.8
    max_age_days_for_learning: int = 30


# Constraint configurations for each trust level

HIGH_TRUST_EXECUTION = ExecutionConstraints(
    trust_level=TrustLevel.HIGH,
    allowed_categories=[
        ActionCategory.READ_ONLY,
        ActionCategory.REVERSIBLE,
        ActionCategory.IRREVERSIBLE,
    ],
    blocked_categories=[
        ActionCategory.FINANCIAL,
        ActionCategory.DESTRUCTIVE,
    ],
    require_human_for=[
        ActionCategory.FINANCIAL,
        ActionCategory.DESTRUCTIVE,
    ],
    max_actions_per_minute=60,
    max_retries_per_step=3,
    max_step_timeout_ms=30000,
)

MEDIUM_TRUST_EXECUTION = ExecutionConstraints(
    trust_level=TrustLevel.MEDIUM,
    allowed_categories=[
        ActionCategory.READ_ONLY,
        ActionCategory.REVERSIBLE,
    ],
    blocked_categories=[
        ActionCategory.FINANCIAL,
        ActionCategory.DESTRUCTIVE,
    ],
    require_human_for=[
        ActionCategory.IRREVERSIBLE,
        ActionCategory.FINANCIAL,
        ActionCategory.DESTRUCTIVE,
    ],
    max_actions_per_minute=30,
    max_retries_per_step=2,
    max_step_timeout_ms=20000,
)

LOW_TRUST_EXECUTION = ExecutionConstraints(
    trust_level=TrustLevel.LOW,
    allowed_categories=[
        ActionCategory.READ_ONLY,
    ],
    blocked_categories=[
        ActionCategory.REVERSIBLE,
        ActionCategory.IRREVERSIBLE,
        ActionCategory.FINANCIAL,
        ActionCategory.DESTRUCTIVE,
    ],
    require_human_for=[
        ActionCategory.REVERSIBLE,
        ActionCategory.IRREVERSIBLE,
        ActionCategory.FINANCIAL,
        ActionCategory.DESTRUCTIVE,
    ],
    blocked_capabilities=[
        "web.fill",
        "web.submit",
        "web.click",
        "desktop.click",
        "desktop.type",
        "job.apply",
    ],
    max_actions_per_minute=10,
    max_retries_per_step=1,
    max_step_timeout_ms=10000,
    dry_run_mode=True,
)

HIGH_TRUST_LEARNING = LearningConstraints(
    trust_level=TrustLevel.HIGH,
    allow_skill_learning=True,
    allow_policy_learning=True,
    allow_uiref_learning=True,
    require_validation_for_skills=False,
    min_similar_traces_for_skill=3,
    auto_promote_after_successes=5,
    auto_demote_after_failures=2,
    min_success_rate_for_learning=0.8,
)

MEDIUM_TRUST_LEARNING = LearningConstraints(
    trust_level=TrustLevel.MEDIUM,
    allow_skill_learning=True,
    allow_policy_learning=True,
    allow_uiref_learning=True,
    require_validation_for_skills=True,  # Require validation
    min_similar_traces_for_skill=5,       # More traces needed
    auto_promote_after_successes=10,
    auto_demote_after_failures=1,
    min_success_rate_for_learning=0.9,
)

LOW_TRUST_LEARNING = LearningConstraints(
    trust_level=TrustLevel.LOW,
    allow_skill_learning=False,  # No learning
    allow_policy_learning=False,
    allow_uiref_learning=False,
    require_validation_for_skills=True,
    min_similar_traces_for_skill=10,
)


def get_constraints_for_level(level: TrustLevel) -> ExecutionConstraints:
    """Get execution constraints for a trust level."""
    constraints_map = {
        TrustLevel.HIGH: HIGH_TRUST_EXECUTION,
        TrustLevel.MEDIUM: MEDIUM_TRUST_EXECUTION,
        TrustLevel.LOW: LOW_TRUST_EXECUTION,
    }
    return constraints_map[level]


def get_learning_constraints_for_level(level: TrustLevel) -> LearningConstraints:
    """Get learning constraints for a trust level."""
    constraints_map = {
        TrustLevel.HIGH: HIGH_TRUST_LEARNING,
        TrustLevel.MEDIUM: MEDIUM_TRUST_LEARNING,
        TrustLevel.LOW: LOW_TRUST_LEARNING,
    }
    return constraints_map[level]
```
```

---

## گام ۳: Signal Collectors

### پرامپت Codex

```
Create trust signal collectors:

```python
# src/aria/core/trust/signals.py
"""
Trust Signal Collectors.

These collectors gather signals from various sources
to feed into the trust evaluation.
"""

from enum import Enum
from datetime import datetime, timedelta
from typing import Any
from pydantic import BaseModel

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class SignalType(str, Enum):
    """Types of trust signals."""
    ENVIRONMENT = "environment"
    SKILL = "skill"
    EXECUTION = "execution"
    USER_FEEDBACK = "user_feedback"


class TrustSignal(BaseModel):
    """A single trust signal."""
    signal_type: SignalType
    name: str
    value: float  # 0.0 - 1.0
    weight: float = 1.0
    timestamp: datetime
    source: str
    details: dict[str, Any] = {}


async def collect_environment_signals(
    domain: str,
    page_url: str | None = None,
) -> dict[str, float]:
    """
    Collect environment familiarity signals.
    
    Checks:
    - Domain familiarity (have we seen this domain before?)
    - Page pattern matching (does page match known patterns?)
    - Element stability (are expected elements present?)
    """
    signals = {}
    
    try:
        from aria.core.memory import SemanticMemory
        memory = SemanticMemory()
        
        # Check domain familiarity
        domain_skills = await memory.get_skills_for_domain(domain)
        domain_familiarity = min(1.0, len(domain_skills) / 10)  # 10+ skills = max familiarity
        signals["domain_familiarity"] = domain_familiarity
        
        # Check page pattern matching
        if page_url:
            known_patterns = await memory.get_page_patterns(domain)
            page_match = any(
                pattern_matches(page_url, p)
                for p in known_patterns
            )
            signals["page_pattern_match"] = 1.0 if page_match else 0.3
        
        # Composite environment score
        env_scores = list(signals.values())
        signals["environment"] = sum(env_scores) / len(env_scores) if env_scores else 0.5
        
    except Exception as e:
        logger.warning(f"Environment signal collection failed: {e}")
        signals["environment"] = 0.5
    
    return signals


async def collect_skill_signals(
    domain: str,
    capability: str | None = None,
) -> dict[str, float]:
    """
    Collect skill confidence signals.
    
    Checks:
    - Skill status (learned, validated, stable)
    - Skill success rate
    - Skill age (confidence decays)
    """
    signals = {}
    
    try:
        from aria.core.artifacts import get_artifact_store
        from aria.core.artifacts.store import ArtifactStatus
        
        store = get_artifact_store()
        
        # Get skills for domain
        skills = await store.get_by_domain(domain, "skill")
        
        if not skills:
            signals["skill"] = 0.3  # No skills = low confidence
            return signals
        
        # Calculate average skill health
        total_confidence = 0.0
        
        for skill_meta in skills:
            # Status bonus
            status_score = {
                ArtifactStatus.STABLE: 1.0,
                ArtifactStatus.VALIDATED: 0.8,
                ArtifactStatus.LEARNED: 0.5,
            }.get(skill_meta.status, 0.5)
            
            # Success rate
            if skill_meta.use_count > 0:
                success_rate = skill_meta.success_count / skill_meta.use_count
            else:
                success_rate = 0.5
            
            # Age decay (older skills = less confidence)
            try:
                updated = datetime.fromisoformat(skill_meta.updated_at)
                days_old = (datetime.utcnow() - updated).days
                age_factor = max(0.5, 1.0 - (days_old / 30) * 0.3)
            except:
                age_factor = 0.7
            
            skill_confidence = (status_score * 0.4 + success_rate * 0.4 + age_factor * 0.2)
            total_confidence += skill_confidence
        
        signals["skill"] = total_confidence / len(skills)
        
    except Exception as e:
        logger.warning(f"Skill signal collection failed: {e}")
        signals["skill"] = 0.5
    
    return signals


async def collect_execution_signals(
    session_id: str | None = None,
    window_minutes: int = 30,
) -> dict[str, float]:
    """
    Collect recent execution performance signals.
    
    Checks:
    - Recent success rate
    - Time since last failure
    - Error patterns
    """
    signals = {}
    
    try:
        from aria.events.bus import get_event_bus
        
        # This would typically query execution history
        # For now, return default
        
        # Recent success rate (would come from execution history)
        signals["recent_success_rate"] = 0.7
        
        # Time since failure (would come from failure records)
        signals["time_since_failure"] = 0.8
        
        # Composite
        signals["execution"] = (
            signals["recent_success_rate"] * 0.6 +
            signals["time_since_failure"] * 0.4
        )
        
    except Exception as e:
        logger.warning(f"Execution signal collection failed: {e}")
        signals["execution"] = 0.5
    
    return signals


def pattern_matches(url: str, pattern: str) -> bool:
    """Check if URL matches pattern."""
    import re
    
    # Convert pattern to regex
    regex = pattern.replace("*", ".*").replace("?", ".?")
    return bool(re.match(regex, url, re.IGNORECASE))


async def collect_signals(
    domain: str,
    page_url: str | None = None,
    capability: str | None = None,
    session_id: str | None = None,
) -> dict[str, float]:
    """
    Collect all trust signals.
    
    Aggregates signals from all collectors.
    """
    all_signals = {}
    
    # Collect from each source
    env_signals = await collect_environment_signals(domain, page_url)
    skill_signals = await collect_skill_signals(domain, capability)
    exec_signals = await collect_execution_signals(session_id)
    
    all_signals.update(env_signals)
    all_signals.update(skill_signals)
    all_signals.update(exec_signals)
    
    return all_signals
```
```

---

## گام ۴: Integration با Brain

### پرامپت Codex

```
Create integration with Brain in src/aria/core/trust/integration.py:

```python
"""
Trust Envelope Integration with Brain.

Provides hooks for Brain to check trust before execution.
"""

from typing import Any

from aria.utils.logging import get_logger
from aria.core.trust.envelope import get_trust_envelope, TrustLevel
from aria.core.trust.constraints import ActionCategory, get_learning_constraints_for_level

logger = get_logger(__name__)


class TrustGate:
    """
    Trust Gate - Checks trust before execution.
    
    Used by Brain nodes to verify actions are allowed.
    """
    
    @staticmethod
    async def check_execution(
        capability: str,
        parameters: dict[str, Any],
        context: dict[str, Any],
    ) -> tuple[bool, str | None]:
        """
        Check if execution is allowed under current trust.
        
        Returns:
            Tuple of (allowed, reason_if_blocked)
        """
        envelope = get_trust_envelope()
        constraints = envelope.get_constraints()
        
        # Check if capability is blocked
        if constraints.is_capability_blocked(capability):
            return False, f"Capability {capability} blocked at trust level {envelope.level.value}"
        
        # Check if human confirmation needed
        if constraints.should_ask_human(capability):
            return False, f"Human confirmation required for {capability} at trust level {envelope.level.value}"
        
        # Check dry run mode
        if constraints.dry_run_mode:
            # In dry run, only read-only allowed
            read_only_capabilities = ["eye.", "web.navigate", "web.read", "memory."]
            is_read_only = any(capability.startswith(ro) for ro in read_only_capabilities)
            
            if not is_read_only:
                return False, f"Dry run mode active at trust level {envelope.level.value}"
        
        return True, None
    
    @staticmethod
    async def check_learning(
        artifact_type: str,
        source_trace_id: str,
    ) -> tuple[bool, str | None]:
        """
        Check if learning is allowed under current trust.
        
        Returns:
            Tuple of (allowed, reason_if_blocked)
        """
        envelope = get_trust_envelope()
        constraints = get_learning_constraints_for_level(envelope.level)
        
        if artifact_type == "skill":
            if not constraints.allow_skill_learning:
                return False, f"Skill learning disabled at trust level {envelope.level.value}"
        
        elif artifact_type == "policy":
            if not constraints.allow_policy_learning:
                return False, f"Policy learning disabled at trust level {envelope.level.value}"
        
        elif artifact_type == "uiref":
            if not constraints.allow_uiref_learning:
                return False, f"UIRef learning disabled at trust level {envelope.level.value}"
        
        return True, None
    
    @staticmethod
    def get_hitl_required_actions() -> list[str]:
        """Get list of actions requiring human confirmation."""
        envelope = get_trust_envelope()
        constraints = envelope.get_constraints()
        
        # Build list based on require_human_for
        actions = []
        
        for category in constraints.require_human_for:
            if category == ActionCategory.IRREVERSIBLE:
                actions.extend(["web.submit", "job.apply", "job.submit_form"])
            elif category == ActionCategory.FINANCIAL:
                actions.extend(["payment.submit", "billing.update"])
            elif category == ActionCategory.DESTRUCTIVE:
                actions.extend(["desktop.delete", "account.delete"])
            elif category == ActionCategory.REVERSIBLE:
                actions.extend(["web.click", "web.fill", "desktop.click"])
        
        return actions


# Context manager for trust-aware execution
class TrustAwareExecution:
    """
    Context manager for trust-aware execution.
    
    Usage:
        async with TrustAwareExecution(capability, params) as allowed:
            if allowed:
                # Execute
            else:
                # Handle blocked
    """
    
    def __init__(
        self,
        capability: str,
        parameters: dict[str, Any],
        context: dict[str, Any] | None = None,
    ):
        self.capability = capability
        self.parameters = parameters
        self.context = context or {}
        self.allowed = False
        self.block_reason: str | None = None
    
    async def __aenter__(self) -> "TrustAwareExecution":
        self.allowed, self.block_reason = await TrustGate.check_execution(
            self.capability,
            self.parameters,
            self.context,
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        envelope = get_trust_envelope()
        
        if exc_type is not None:
            # Execution failed
            await envelope.record_failure("medium")
        elif self.allowed:
            # Execution succeeded
            await envelope.record_success()
```

Also update Brain executor to use TrustGate:

```python
# Add to src/aria/core/brain/nodes/executor.py:

from aria.core.trust.integration import TrustGate, TrustAwareExecution

class ExecutorNode:
    async def __call__(self, state: AgentState) -> dict:
        plan = state["plan"]
        step = plan.current_step
        
        # Check trust before execution
        allowed, block_reason = await TrustGate.check_execution(
            capability=step.capability,
            parameters=step.parameters,
            context={
                "domain": state["domain"],
                "session_id": state["session_id"],
            }
        )
        
        if not allowed:
            # Execution blocked by trust
            logger.warning(
                "Execution blocked by trust",
                capability=step.capability,
                reason=block_reason,
            )
            
            # Check if HITL is needed
            envelope = get_trust_envelope()
            if envelope.should_ask_human(step.capability):
                return {
                    "task_status": TaskStatus.WAITING_HUMAN,
                    "hitl_request": HITLRequest(
                        request_id=str(uuid4()),
                        reason="trust_requires_confirmation",
                        context={
                            "capability": step.capability,
                            "parameters": step.parameters,
                            "trust_level": envelope.level.value,
                            "block_reason": block_reason,
                        }
                    )
                }
            else:
                # Block without HITL option
                step.status = StepStatus.BLOCKED
                step.error = block_reason
                plan.current_step_index += 1
                return {"plan": plan}
        
        # Proceed with execution...
```
```

---

## گام ۵: 🆕 RBAC — Role-Based Access Control برای AI Agent

### مفهوم کلیدی

> **چالش اصلی:** RBAC سنتی برای انسان‌ها طراحی شده و برای AI Agent کار نمی‌کند.
>
> - **RBAC سنتی:** User → Role → Permissions → Resources (استاتیک)
> - **AI Agent RBAC:** Agent → Role + Context + Trust + Task → Permissions → Resources (پویا)

### چرا RBAC مخصوص AI Agent لازم است؟

| مشکل | RBAC سنتی | RBAC برای AI Agent |
|------|-----------|---------------------|
| **Permission Scope** | Static, predefined | Dynamic, task-scoped |
| **Decision Speed** | Human-scale (seconds) | Machine-scale (milliseconds) |
| **Context Awareness** | None | Essential |
| **Prompt Injection** | N/A | Critical threat |
| **Revocation** | Manual | Automatic on task completion |

### اصول طراحی RBAC برای ARIA

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    ARIA RBAC Architecture                                 │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐                  │
│  │   User      │───▶│   Task      │───▶│  TaskContext│                  │
│  │  Identity   │    │  Intent     │    │    ID       │                  │
│  └─────────────┘    └─────────────┘    └──────┬──────┘                  │
│                                                │                          │
│        ┌───────────────────────────────────────┘                          │
│        │                                                                   │
│        ▼                                                                   │
│  ┌─────────────────────────────────────────────────────────────┐        │
│  │                 Permission Policy Engine                      │        │
│  │  ┌─────────────────────────────────────────────────────────┐ │        │
│  │  │ Policy = f(TaskContext, TrustLevel, DataSource, Time)   │ │        │
│  │  └─────────────────────────────────────────────────────────┘ │        │
│  └───────────────────────────────────┬─────────────────────────┘        │
│                                       │                                   │
│        ┌──────────────────────────────┴──────────────────────────┐       │
│        │                                                          │       │
│        ▼                                                          ▼       │
│  ┌──────────────┐                                       ┌──────────────┐ │
│  │ Permission   │                                       │  Audit Log   │ │
│  │ Grant/Deny   │                                       │  (Every act) │ │
│  └──────┬───────┘                                       └──────────────┘ │
│         │                                                                 │
│         ▼                                                                 │
│  ┌──────────────┐                                                        │
│  │ Capability   │                                                        │
│  │ Execution    │                                                        │
│  └──────────────┘                                                        │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────┐        │
│  │  On Task Complete / Timeout: Automatic Permission Revoke     │        │
│  └─────────────────────────────────────────────────────────────┘        │
└─────────────────────────────────────────────────────────────────────────┘
```

### پرامپت Codex

```
Create RBAC System for ARIA in src/aria/core/trust/rbac/:

Reference: Modern AI Agent RBAC patterns, Task-centric access control
Reference: https://www.pylar.ai/blog/designing-rbac-for-ai-agents-complete-framework

```python
# src/aria/core/trust/rbac/__init__.py
"""
RBAC (Role-Based Access Control) for ARIA AI Agent.

Unlike traditional RBAC:
- Permissions are task-scoped, not user-scoped
- Context determines actual permissions
- Permissions automatically expire
- Every action is audited
"""

from .policy import (
    PolicyEngine,
    PermissionPolicy,
    PolicyDecision,
    get_policy_engine,
)
from .context import (
    TaskContext,
    DataSourceTrust,
    PermissionScope,
)
from .roles import (
    AgentRole,
    RolePermissions,
    ROLE_DEFINITIONS,
)
from .audit import (
    AccessAuditLog,
    AuditEntry,
    get_audit_log,
)

__all__ = [
    "PolicyEngine",
    "PermissionPolicy",
    "PolicyDecision",
    "get_policy_engine",
    "TaskContext",
    "DataSourceTrust",
    "PermissionScope",
    "AgentRole",
    "RolePermissions",
    "ROLE_DEFINITIONS",
    "AccessAuditLog",
    "AuditEntry",
    "get_audit_log",
]
```

```python
# src/aria/core/trust/rbac/context.py
"""
Task Context for RBAC decisions.

Every permission check happens within a TaskContext
that defines the scope and constraints.
"""

from enum import Enum
from datetime import datetime, timedelta
from typing import Any
from pydantic import BaseModel, Field
from uuid import uuid4


class DataSourceTrust(str, Enum):
    """Trust level of instruction source."""
    AUTHENTICATED_USER = "authenticated_user"  # Direct user command
    USER_DOCUMENT = "user_document"            # From user's file/data
    EXTERNAL_API = "external_api"              # From external service
    UNTRUSTED = "untrusted"                    # Unknown/unverified source


class PermissionScope(str, Enum):
    """Scope of permission grant."""
    TASK = "task"                # Valid for current task only
    SESSION = "session"          # Valid for current session
    CONVERSATION = "conversation" # Valid for current conversation
    TIME_BOUNDED = "time_bounded" # Valid for specified duration


class TaskContext(BaseModel):
    """
    Context for a task execution that determines permissions.
    
    Every action ARIA takes happens within a TaskContext.
    Permissions are bound to this context.
    """
    # Identity
    context_id: str = Field(default_factory=lambda: str(uuid4()))
    
    # User context
    user_id: str
    session_id: str
    
    # Task definition
    task_id: str
    task_intent: str           # Natural language intent
    task_type: str             # Classified task type
    
    # Source trust
    instruction_source: DataSourceTrust = DataSourceTrust.AUTHENTICATED_USER
    
    # Scope and lifetime
    scope: PermissionScope = PermissionScope.TASK
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime | None = None
    max_duration_minutes: int = 30
    
    # Granted permissions (filled by PolicyEngine)
    granted_permissions: list[str] = Field(default_factory=list)
    denied_permissions: list[str] = Field(default_factory=list)
    
    # Resource restrictions
    allowed_domains: list[str] = Field(default_factory=list)
    allowed_capabilities: list[str] = Field(default_factory=list)
    data_access_scope: dict[str, list[str]] = Field(default_factory=dict)
    
    # Status
    is_active: bool = True
    completed_at: datetime | None = None
    revocation_reason: str | None = None
    
    def __init__(self, **data):
        super().__init__(**data)
        if self.expires_at is None:
            self.expires_at = self.created_at + timedelta(minutes=self.max_duration_minutes)
    
    @property
    def is_expired(self) -> bool:
        """Check if context has expired."""
        if self.expires_at:
            return datetime.utcnow() > self.expires_at
        return False
    
    @property
    def remaining_time(self) -> timedelta | None:
        """Get remaining time before expiration."""
        if self.expires_at:
            remaining = self.expires_at - datetime.utcnow()
            return remaining if remaining.total_seconds() > 0 else timedelta(0)
        return None
    
    def has_permission(self, permission: str) -> bool:
        """Check if context has a specific permission."""
        if not self.is_active or self.is_expired:
            return False
        
        if permission in self.denied_permissions:
            return False
        
        return permission in self.granted_permissions
    
    def revoke(self, reason: str = "task_completed") -> None:
        """Revoke all permissions in this context."""
        self.is_active = False
        self.completed_at = datetime.utcnow()
        self.revocation_reason = reason
        self.granted_permissions = []
    
    def extend(self, minutes: int) -> bool:
        """Extend context lifetime (with limits)."""
        if not self.is_active:
            return False
        
        # Max extension: 2 hours total
        max_lifetime = timedelta(hours=2)
        new_expires = datetime.utcnow() + timedelta(minutes=minutes)
        max_allowed = self.created_at + max_lifetime
        
        if new_expires > max_allowed:
            self.expires_at = max_allowed
        else:
            self.expires_at = new_expires
        
        return True


class ContextManager:
    """
    Manages active TaskContexts.
    
    Responsibilities:
    - Create contexts for tasks
    - Track active contexts
    - Auto-revoke expired contexts
    - Enforce single-context-per-task
    """
    
    def __init__(self):
        self._active_contexts: dict[str, TaskContext] = {}
        self._context_by_task: dict[str, str] = {}  # task_id → context_id
    
    def create_context(
        self,
        user_id: str,
        session_id: str,
        task_id: str,
        task_intent: str,
        task_type: str,
        instruction_source: DataSourceTrust = DataSourceTrust.AUTHENTICATED_USER,
    ) -> TaskContext:
        """Create a new task context."""
        # Check if task already has context
        if task_id in self._context_by_task:
            old_context_id = self._context_by_task[task_id]
            old_context = self._active_contexts.get(old_context_id)
            if old_context and old_context.is_active:
                # Revoke old context
                old_context.revoke("replaced_by_new_context")
        
        context = TaskContext(
            user_id=user_id,
            session_id=session_id,
            task_id=task_id,
            task_intent=task_intent,
            task_type=task_type,
            instruction_source=instruction_source,
        )
        
        self._active_contexts[context.context_id] = context
        self._context_by_task[task_id] = context.context_id
        
        return context
    
    def get_context(self, context_id: str) -> TaskContext | None:
        """Get context by ID."""
        context = self._active_contexts.get(context_id)
        if context and context.is_expired and context.is_active:
            context.revoke("expired")
        return context
    
    def get_context_for_task(self, task_id: str) -> TaskContext | None:
        """Get active context for a task."""
        context_id = self._context_by_task.get(task_id)
        if context_id:
            return self.get_context(context_id)
        return None
    
    def cleanup_expired(self) -> int:
        """Clean up expired contexts. Returns count of revoked."""
        revoked = 0
        for context in self._active_contexts.values():
            if context.is_expired and context.is_active:
                context.revoke("expired")
                revoked += 1
        return revoked


# Singleton
_context_manager: ContextManager | None = None


def get_context_manager() -> ContextManager:
    """Get the context manager."""
    global _context_manager
    if _context_manager is None:
        _context_manager = ContextManager()
    return _context_manager
```

```python
# src/aria/core/trust/rbac/roles.py
"""
Agent Roles and Permissions.

Defines what each role can do.
These are BASE permissions - actual permissions
are further restricted by TaskContext and TrustLevel.
"""

from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class AgentRole(str, Enum):
    """
    Roles ARIA can assume.
    
    Unlike user roles, these represent operational modes.
    """
    OBSERVER = "observer"         # Read-only operations
    ASSISTANT = "assistant"       # Help with tasks, limited actions
    EXECUTOR = "executor"         # Execute tasks autonomously
    ADMIN = "admin"               # Full access (rarely used)


class ResourceCategory(str, Enum):
    """Categories of resources ARIA can access."""
    USER_DATA = "user_data"           # User's personal data
    JOB_LISTINGS = "job_listings"     # Job postings
    APPLICATIONS = "applications"     # Job applications
    DOCUMENTS = "documents"           # Resumes, cover letters
    CREDENTIALS = "credentials"       # Login info (highly restricted)
    SYSTEM = "system"                 # System resources
    EXTERNAL_API = "external_api"     # External services


class ActionType(str, Enum):
    """Types of actions."""
    READ = "read"
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    EXECUTE = "execute"
    SUBMIT = "submit"


class RolePermissions(BaseModel):
    """
    Permissions for a role.
    
    Format: resource_category.action_type
    """
    role: AgentRole
    
    # Allowed permissions
    allowed: list[str] = Field(default_factory=list)
    
    # Explicitly denied (override allowed)
    denied: list[str] = Field(default_factory=list)
    
    # Resource quotas
    max_actions_per_minute: int = 60
    max_data_access_mb: int = 100
    
    # HITL requirements
    require_confirmation_for: list[str] = Field(default_factory=list)
    
    def can_perform(self, resource: str, action: str) -> bool:
        """Check if role can perform action on resource."""
        permission = f"{resource}.{action}"
        
        # Check explicit deny first
        if permission in self.denied:
            return False
        
        # Check wildcards in denied
        for denied in self.denied:
            if denied.endswith(".*") and permission.startswith(denied[:-2]):
                return False
        
        # Check allowed
        if permission in self.allowed:
            return True
        
        # Check wildcards in allowed
        for allowed in self.allowed:
            if allowed.endswith(".*") and permission.startswith(allowed[:-2]):
                return True
        
        return False


# Role definitions

OBSERVER_PERMISSIONS = RolePermissions(
    role=AgentRole.OBSERVER,
    allowed=[
        "user_data.read",
        "job_listings.read",
        "applications.read",
        "documents.read",
    ],
    denied=[
        "credentials.*",
        "*.delete",
        "*.submit",
    ],
    max_actions_per_minute=100,
)

ASSISTANT_PERMISSIONS = RolePermissions(
    role=AgentRole.ASSISTANT,
    allowed=[
        "user_data.read",
        "job_listings.*",
        "applications.read",
        "applications.create",
        "applications.update",
        "documents.*",
    ],
    denied=[
        "credentials.*",
        "*.delete",
        "applications.submit",  # Requires EXECUTOR or confirmation
    ],
    require_confirmation_for=[
        "applications.create",
        "documents.create",
    ],
    max_actions_per_minute=60,
)

EXECUTOR_PERMISSIONS = RolePermissions(
    role=AgentRole.EXECUTOR,
    allowed=[
        "user_data.read",
        "job_listings.*",
        "applications.*",
        "documents.*",
    ],
    denied=[
        "credentials.delete",
        "system.delete",
    ],
    require_confirmation_for=[
        "applications.submit",
    ],
    max_actions_per_minute=30,  # Lower rate for powerful role
)

ADMIN_PERMISSIONS = RolePermissions(
    role=AgentRole.ADMIN,
    allowed=[
        "*.*",  # Full access
    ],
    denied=[],
    require_confirmation_for=[
        "*.delete",
        "credentials.*",
    ],
    max_actions_per_minute=20,
)

ROLE_DEFINITIONS: dict[AgentRole, RolePermissions] = {
    AgentRole.OBSERVER: OBSERVER_PERMISSIONS,
    AgentRole.ASSISTANT: ASSISTANT_PERMISSIONS,
    AgentRole.EXECUTOR: EXECUTOR_PERMISSIONS,
    AgentRole.ADMIN: ADMIN_PERMISSIONS,
}


def get_role_permissions(role: AgentRole) -> RolePermissions:
    """Get permissions for a role."""
    return ROLE_DEFINITIONS.get(role, OBSERVER_PERMISSIONS)
```

```python
# src/aria/core/trust/rbac/policy.py
"""
Permission Policy Engine.

Combines Role, TaskContext, TrustLevel, and DataSource
to make permission decisions.
"""

from enum import Enum
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field
from uuid import uuid4

from aria.utils.logging import get_logger
from aria.core.trust.envelope import get_trust_envelope, TrustLevel
from .context import TaskContext, DataSourceTrust, get_context_manager
from .roles import AgentRole, get_role_permissions, ActionType
from .audit import get_audit_log, AuditEntry, AuditDecision

logger = get_logger(__name__)


class PolicyDecision(str, Enum):
    """Result of policy evaluation."""
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_CONFIRMATION = "require_confirmation"
    ESCALATE = "escalate"  # Need human review


class PermissionPolicy(BaseModel):
    """
    A permission policy combining multiple factors.
    """
    policy_id: str = Field(default_factory=lambda: str(uuid4()))
    
    # Request
    context_id: str
    resource: str
    action: str
    capability: str | None = None
    
    # Factors considered
    role: AgentRole
    trust_level: TrustLevel
    data_source: DataSourceTrust
    
    # Decision
    decision: PolicyDecision
    reason: str
    
    # Constraints applied
    constraints: list[str] = Field(default_factory=list)
    
    # Timing
    evaluated_at: datetime = Field(default_factory=datetime.utcnow)
    valid_until: datetime | None = None


class PolicyEngine:
    """
    Central Policy Engine for ARIA RBAC.
    
    Evaluates permissions based on:
    1. Role base permissions
    2. TaskContext scope
    3. TrustLevel constraints
    4. Data source trust
    5. Time-based rules
    """
    
    def __init__(self):
        self._context_manager = get_context_manager()
        self._audit_log = get_audit_log()
        
        # Policy rules (can be loaded from config)
        self._rules = self._load_rules()
    
    def _load_rules(self) -> dict[str, Any]:
        """Load policy rules."""
        return {
            # Trust level restrictions
            "trust_restrictions": {
                TrustLevel.LOW: {
                    "blocked_actions": [ActionType.SUBMIT, ActionType.DELETE, ActionType.EXECUTE],
                    "max_actions_per_minute": 10,
                },
                TrustLevel.MEDIUM: {
                    "require_confirmation": [ActionType.SUBMIT],
                    "max_actions_per_minute": 30,
                },
                TrustLevel.HIGH: {
                    "require_confirmation": [],
                    "max_actions_per_minute": 60,
                },
            },
            # Data source restrictions
            "source_restrictions": {
                DataSourceTrust.UNTRUSTED: {
                    "blocked_actions": [ActionType.SUBMIT, ActionType.DELETE],
                    "require_confirmation": [ActionType.CREATE, ActionType.UPDATE],
                },
                DataSourceTrust.EXTERNAL_API: {
                    "require_confirmation": [ActionType.SUBMIT],
                },
            },
            # Always require confirmation
            "always_confirm": [
                "applications.submit",
                "credentials.update",
                "*.delete",
            ],
            # Always deny
            "always_deny": [
                "credentials.delete",
                "system.delete",
            ],
        }
    
    async def evaluate(
        self,
        context: TaskContext,
        resource: str,
        action: str,
        role: AgentRole | None = None,
        capability: str | None = None,
    ) -> PermissionPolicy:
        """
        Evaluate permission request.
        
        Args:
            context: TaskContext for the request
            resource: Resource being accessed
            action: Action being performed
            role: Agent role (defaults based on context)
            capability: Specific capability if applicable
        
        Returns:
            PermissionPolicy with decision
        """
        # Get trust level
        trust_envelope = get_trust_envelope()
        trust_level = trust_envelope.level
        
        # Determine role if not provided
        if role is None:
            role = self._infer_role(context, trust_level)
        
        permission_key = f"{resource}.{action}"
        constraints = []
        
        # Step 1: Check context validity
        if not context.is_active:
            policy = PermissionPolicy(
                context_id=context.context_id,
                resource=resource,
                action=action,
                capability=capability,
                role=role,
                trust_level=trust_level,
                data_source=context.instruction_source,
                decision=PolicyDecision.DENY,
                reason="TaskContext is not active",
            )
            await self._audit(policy)
            return policy
        
        if context.is_expired:
            policy = PermissionPolicy(
                context_id=context.context_id,
                resource=resource,
                action=action,
                capability=capability,
                role=role,
                trust_level=trust_level,
                data_source=context.instruction_source,
                decision=PolicyDecision.DENY,
                reason="TaskContext has expired",
            )
            await self._audit(policy)
            return policy
        
        # Step 2: Check always deny rules
        for deny_pattern in self._rules["always_deny"]:
            if self._matches_pattern(permission_key, deny_pattern):
                policy = PermissionPolicy(
                    context_id=context.context_id,
                    resource=resource,
                    action=action,
                    capability=capability,
                    role=role,
                    trust_level=trust_level,
                    data_source=context.instruction_source,
                    decision=PolicyDecision.DENY,
                    reason=f"Blocked by global rule: {deny_pattern}",
                )
                await self._audit(policy)
                return policy
        
        # Step 3: Check role base permissions
        role_perms = get_role_permissions(role)
        if not role_perms.can_perform(resource, action):
            policy = PermissionPolicy(
                context_id=context.context_id,
                resource=resource,
                action=action,
                capability=capability,
                role=role,
                trust_level=trust_level,
                data_source=context.instruction_source,
                decision=PolicyDecision.DENY,
                reason=f"Role {role.value} cannot perform {action} on {resource}",
            )
            await self._audit(policy)
            return policy
        
        # Step 4: Apply trust level restrictions
        trust_rules = self._rules["trust_restrictions"].get(trust_level, {})
        blocked_actions = trust_rules.get("blocked_actions", [])
        
        try:
            action_type = ActionType(action)
            if action_type in blocked_actions:
                policy = PermissionPolicy(
                    context_id=context.context_id,
                    resource=resource,
                    action=action,
                    capability=capability,
                    role=role,
                    trust_level=trust_level,
                    data_source=context.instruction_source,
                    decision=PolicyDecision.DENY,
                    reason=f"Action {action} blocked at trust level {trust_level.value}",
                    constraints=[f"trust_level={trust_level.value}"],
                )
                await self._audit(policy)
                return policy
        except ValueError:
            pass  # Unknown action type, continue
        
        # Step 5: Apply data source restrictions
        source_rules = self._rules["source_restrictions"].get(context.instruction_source, {})
        source_blocked = source_rules.get("blocked_actions", [])
        
        try:
            action_type = ActionType(action)
            if action_type in source_blocked:
                policy = PermissionPolicy(
                    context_id=context.context_id,
                    resource=resource,
                    action=action,
                    capability=capability,
                    role=role,
                    trust_level=trust_level,
                    data_source=context.instruction_source,
                    decision=PolicyDecision.DENY,
                    reason=f"Action {action} blocked for source {context.instruction_source.value}",
                    constraints=[f"source={context.instruction_source.value}"],
                )
                await self._audit(policy)
                return policy
        except ValueError:
            pass
        
        # Step 6: Check if confirmation required
        needs_confirmation = False
        confirmation_reasons = []
        
        # From always_confirm
        for confirm_pattern in self._rules["always_confirm"]:
            if self._matches_pattern(permission_key, confirm_pattern):
                needs_confirmation = True
                confirmation_reasons.append(f"global_rule:{confirm_pattern}")
        
        # From role
        if permission_key in role_perms.require_confirmation_for:
            needs_confirmation = True
            confirmation_reasons.append(f"role:{role.value}")
        
        # From trust level
        trust_confirm = trust_rules.get("require_confirmation", [])
        try:
            action_type = ActionType(action)
            if action_type in trust_confirm:
                needs_confirmation = True
                confirmation_reasons.append(f"trust:{trust_level.value}")
        except ValueError:
            pass
        
        # From data source
        source_confirm = source_rules.get("require_confirmation", [])
        try:
            action_type = ActionType(action)
            if action_type in source_confirm:
                needs_confirmation = True
                confirmation_reasons.append(f"source:{context.instruction_source.value}")
        except ValueError:
            pass
        
        if needs_confirmation:
            policy = PermissionPolicy(
                context_id=context.context_id,
                resource=resource,
                action=action,
                capability=capability,
                role=role,
                trust_level=trust_level,
                data_source=context.instruction_source,
                decision=PolicyDecision.REQUIRE_CONFIRMATION,
                reason=f"Confirmation required: {', '.join(confirmation_reasons)}",
                constraints=confirmation_reasons,
            )
            await self._audit(policy)
            return policy
        
        # Step 7: ALLOW
        # Add permission to context
        if permission_key not in context.granted_permissions:
            context.granted_permissions.append(permission_key)
        
        policy = PermissionPolicy(
            context_id=context.context_id,
            resource=resource,
            action=action,
            capability=capability,
            role=role,
            trust_level=trust_level,
            data_source=context.instruction_source,
            decision=PolicyDecision.ALLOW,
            reason="All checks passed",
            valid_until=context.expires_at,
        )
        
        await self._audit(policy)
        
        logger.debug(
            "Permission granted",
            resource=resource,
            action=action,
            role=role.value,
            trust=trust_level.value,
        )
        
        return policy
    
    def _infer_role(self, context: TaskContext, trust_level: TrustLevel) -> AgentRole:
        """Infer agent role from context and trust."""
        # LOW trust → OBSERVER
        if trust_level == TrustLevel.LOW:
            return AgentRole.OBSERVER
        
        # Based on task type
        task_type = context.task_type.lower()
        
        if "apply" in task_type or "submit" in task_type:
            return AgentRole.EXECUTOR if trust_level == TrustLevel.HIGH else AgentRole.ASSISTANT
        
        if "search" in task_type or "browse" in task_type or "read" in task_type:
            return AgentRole.OBSERVER
        
        # Default
        return AgentRole.ASSISTANT
    
    def _matches_pattern(self, permission: str, pattern: str) -> bool:
        """Check if permission matches pattern (supports wildcards)."""
        if pattern == "*.*":
            return True
        
        if pattern.endswith(".*"):
            prefix = pattern[:-2]
            return permission.startswith(prefix)
        
        if pattern.startswith("*."):
            suffix = pattern[2:]
            return permission.endswith(suffix)
        
        return permission == pattern
    
    async def _audit(self, policy: PermissionPolicy) -> None:
        """Log policy decision to audit log."""
        try:
            entry = AuditEntry(
                context_id=policy.context_id,
                resource=policy.resource,
                action=policy.action,
                decision=AuditDecision(policy.decision.value),
                role=policy.role.value,
                trust_level=policy.trust_level.value,
                reason=policy.reason,
            )
            await self._audit_log.log(entry)
        except Exception as e:
            logger.warning(f"Failed to audit policy decision: {e}")


# Singleton
_policy_engine: PolicyEngine | None = None


def get_policy_engine() -> PolicyEngine:
    """Get the policy engine."""
    global _policy_engine
    if _policy_engine is None:
        _policy_engine = PolicyEngine()
    return _policy_engine
```

```python
# src/aria/core/trust/rbac/audit.py
"""
Access Audit Log for RBAC.

Every permission check is logged for:
- Security auditing
- Debugging permission issues
- Compliance reporting
"""

from enum import Enum
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field
from uuid import uuid4
from collections import deque

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class AuditDecision(str, Enum):
    """Audit decision types."""
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_CONFIRMATION = "require_confirmation"
    ESCALATE = "escalate"


class AuditEntry(BaseModel):
    """A single audit log entry."""
    entry_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Context
    context_id: str
    
    # Request
    resource: str
    action: str
    capability: str | None = None
    
    # Decision
    decision: AuditDecision
    role: str
    trust_level: str
    reason: str
    
    # Additional data
    metadata: dict[str, Any] = Field(default_factory=dict)


class AccessAuditLog:
    """
    In-memory audit log with persistence support.
    
    Features:
    - Recent entries in memory (ring buffer)
    - Async persistence to storage
    - Query interface for debugging
    """
    
    def __init__(self, max_entries: int = 10000):
        self._entries: deque[AuditEntry] = deque(maxlen=max_entries)
        self._by_context: dict[str, list[AuditEntry]] = {}
    
    async def log(self, entry: AuditEntry) -> None:
        """Log an audit entry."""
        self._entries.append(entry)
        
        # Index by context
        if entry.context_id not in self._by_context:
            self._by_context[entry.context_id] = []
        self._by_context[entry.context_id].append(entry)
        
        # Log to structured logger
        logger.info(
            "RBAC audit",
            entry_id=entry.entry_id,
            decision=entry.decision.value,
            resource=entry.resource,
            action=entry.action,
            reason=entry.reason[:100],
        )
    
    def get_recent(self, count: int = 100) -> list[AuditEntry]:
        """Get recent audit entries."""
        return list(self._entries)[-count:]
    
    def get_for_context(self, context_id: str) -> list[AuditEntry]:
        """Get all entries for a context."""
        return self._by_context.get(context_id, [])
    
    def get_denials(self, hours: int = 24) -> list[AuditEntry]:
        """Get recent denial entries."""
        cutoff = datetime.utcnow().replace(
            hour=datetime.utcnow().hour - hours if datetime.utcnow().hour >= hours else 0
        )
        
        return [
            e for e in self._entries
            if e.decision == AuditDecision.DENY and e.timestamp > cutoff
        ]
    
    def get_summary(self) -> dict[str, Any]:
        """Get summary statistics."""
        if not self._entries:
            return {"total": 0, "by_decision": {}}
        
        by_decision = {}
        for entry in self._entries:
            d = entry.decision.value
            by_decision[d] = by_decision.get(d, 0) + 1
        
        return {
            "total": len(self._entries),
            "by_decision": by_decision,
            "unique_contexts": len(self._by_context),
        }


# Singleton
_audit_log: AccessAuditLog | None = None


def get_audit_log() -> AccessAuditLog:
    """Get the audit log."""
    global _audit_log
    if _audit_log is None:
        _audit_log = AccessAuditLog()
    return _audit_log
```

### Integration با Trust Envelope

```python
# Add to src/aria/core/trust/integration.py:

from aria.core.trust.rbac import (
    get_policy_engine,
    get_context_manager,
    TaskContext,
    PolicyDecision,
    DataSourceTrust,
)


class RBACGate:
    """
    RBAC Gate - Checks permissions before execution.
    
    Integrates RBAC with Trust Envelope.
    """
    
    @staticmethod
    async def check_permission(
        task_id: str,
        resource: str,
        action: str,
        capability: str | None = None,
    ) -> tuple[bool, str | None]:
        """
        Check if action is allowed under RBAC.
        
        Returns:
            Tuple of (allowed, reason_if_blocked)
        """
        context_manager = get_context_manager()
        context = context_manager.get_context_for_task(task_id)
        
        if not context:
            return False, "No active TaskContext for this task"
        
        policy_engine = get_policy_engine()
        policy = await policy_engine.evaluate(
            context=context,
            resource=resource,
            action=action,
            capability=capability,
        )
        
        if policy.decision == PolicyDecision.ALLOW:
            return True, None
        
        if policy.decision == PolicyDecision.REQUIRE_CONFIRMATION:
            return False, f"RBAC requires confirmation: {policy.reason}"
        
        return False, f"RBAC denied: {policy.reason}"
    
    @staticmethod
    async def create_task_context(
        user_id: str,
        session_id: str,
        task_id: str,
        task_intent: str,
        task_type: str,
        instruction_source: str = "authenticated_user",
    ) -> TaskContext:
        """Create a new TaskContext for RBAC."""
        context_manager = get_context_manager()
        
        source = DataSourceTrust(instruction_source)
        
        return context_manager.create_context(
            user_id=user_id,
            session_id=session_id,
            task_id=task_id,
            task_intent=task_intent,
            task_type=task_type,
            instruction_source=source,
        )
    
    @staticmethod
    def revoke_task_context(task_id: str) -> bool:
        """Revoke context for a completed/cancelled task."""
        context_manager = get_context_manager()
        context = context_manager.get_context_for_task(task_id)
        
        if context:
            context.revoke("task_completed")
            return True
        
        return False
```
```

---

## گام ۶: RBAC Configuration

### فایل config/rbac.yaml

```yaml
# config/rbac.yaml
# RBAC Configuration for ARIA

rbac:
  enabled: true
  
  # Default role for new tasks
  default_role: assistant
  
  # Context settings
  context:
    default_duration_minutes: 30
    max_duration_minutes: 120
    auto_revoke_on_completion: true
  
  # Trust-based role mapping
  trust_role_mapping:
    low: observer
    medium: assistant
    high: executor
  
  # Task type to role mapping
  task_type_roles:
    job_search: observer
    job_apply: executor
    document_edit: assistant
    file_upload: executor
  
  # Additional restrictions
  restrictions:
    # Domains that need extra confirmation
    sensitive_domains:
      - payment
      - credentials
      - account_settings
    
    # Actions that are always logged
    audit_actions:
      - submit
      - delete
      - update_credentials
  
  # Quotas
  quotas:
    max_contexts_per_session: 10
    max_permissions_per_context: 100
```

---

## ✅ چک‌لیست تکمیل فاز ۱۵

### Trust Envelope
- [ ] TrustLevel enum (HIGH, MEDIUM, LOW) تعریف شده
- [ ] TrustEnvelope core با state management
- [ ] TrustState با confidence scores
- [ ] evaluate() سطح trust را محاسبه می‌کند
- [ ] record_success() و record_failure() کار می‌کنند
- [ ] Confidence decay بر اساس زمان
- [ ] ExecutionConstraints برای هر سطح
- [ ] LearningConstraints برای هر سطح
- [ ] Signal collectors (environment, skill, execution)
- [ ] TrustGate برای چک قبل از اجرا
- [ ] TrustAwareExecution context manager
- [ ] Integration با Brain executor
- [ ] Events برای level changes emit می‌شوند

### 🆕 RBAC (Role-Based Access Control)
- [ ] TaskContext model با lifetime و scope
- [ ] ContextManager برای مدیریت contexts
- [ ] AgentRole enum (OBSERVER, ASSISTANT, EXECUTOR, ADMIN)
- [ ] RolePermissions با allowed/denied lists
- [ ] PolicyEngine برای evaluate permissions
- [ ] DataSourceTrust برای منابع دستور
- [ ] AccessAuditLog برای logging همه decisions
- [ ] Integration با TrustEnvelope
- [ ] RBACGate برای permission checks
- [ ] Auto-revoke در task completion
- [ ] config/rbac.yaml ایجاد شده

### تست‌ها
- [ ] تست‌های Trust Envelope پاس می‌شوند
- [ ] تست‌های RBAC پاس می‌شوند
- [ ] Integration tests پاس می‌شوند

---

## 📎 خروجی‌های فاز

```
src/aria/core/trust/
├── __init__.py
├── envelope.py           # TrustEnvelope core
├── signals.py            # Signal collectors
├── constraints.py        # ExecutionConstraints, LearningConstraints
├── integration.py        # TrustGate, RBACGate, TrustAwareExecution
└── rbac/                 # 🆕 RBAC subsystem
    ├── __init__.py
    ├── context.py        # TaskContext, ContextManager
    ├── roles.py          # AgentRole, RolePermissions
    ├── policy.py         # PolicyEngine, PermissionPolicy
    └── audit.py          # AccessAuditLog, AuditEntry

src/aria/core/brain/nodes/
└── executor.py           # به‌روز شده با TrustGate + RBACGate

config/
├── trust.yaml            # Trust configuration
└── rbac.yaml             # 🆕 RBAC configuration
```

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 15 | Phase 14 (Artifact Schemas) | Phase 16 (ETAC) |
| | | Phase 18 (Replay) |
| | | Phase 20 (Teacher Feedback) |

---

## ➡️ فاز بعدی

[Phase 16: ETAC (Tool Routing & Activation)](phase-16-etac.md) 🆕
