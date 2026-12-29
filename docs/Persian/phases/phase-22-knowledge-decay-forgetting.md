---
title: "Phase 22: Knowledge Decay & Forgetting — سیاست فراموشی کنترل‌شده"
version: v1.0
date: "2026-02-05"
status: pending
priority: critical
depends_on: ["phase-07", "phase-19", "phase-21"]
enables: ["phase-23"]
is_new: true
---

# فاز ۲۲: Knowledge Decay & Forgetting 🆕

> **یادداشت مسیر (به‌روزشده):** مسیر canonical پیاده‌سازی این فاز `src/aria/decay/` است. ارجاع‌های `src/aria/core/knowledge_decay` در این سند حالت legacy دارند.

## 🎯 هدف فاز

پیاده‌سازی **Knowledge Decay & Forgetting Policy** — سیاست صریح و کنترل‌شده برای:
- **فراموشی عمدی** knowledge که دیگر معتبر نیست
- **Confidence Decay** برای knowledge که در حال منسوخ شدن است
- **Quarantine** برای knowledge که نیاز به بررسی دارد
- **Re-learning Eligibility** برای knowledge که می‌تواند دوباره یاد گرفته شود

هدف این است که:
- از knowledge منسوخ یا گمراه‌کننده جلوگیری شود
- از degradation خاموش جلوگیری شود
- رشد memory محدود شود
- اعتماد کاربر حفظ شود
- alignment تحت تغییرات model و environment حفظ شود

> 🎯 **اهمیت:** یک agent که هرگز فراموش نمی‌کند، در نهایت با confidence اشتباه خواهد بود. Forgetting یک feature است، نه bug.

## 🧠 مفهوم کلیدی

### مشکل بدون Forgetting Policy

```
❌ بدون Forgetting:
   - UI locators قدیمی به شکست ادامه می‌دهند
   - Skills یادگرفته شده روی model قدیمی misfire می‌کنند
   - Context assumptions نامعتبر می‌شوند
   - Memory bloats
   - Confidence بی‌معنی می‌شود
```

### راه‌حل: Knowledge Decay & Forgetting

```
✅ با Forgetting Policy:
   - Decay: confidence به تدریج کاهش می‌یابد
   - Quarantine: knowledge مشکوک غیرفعال می‌شود
   - Forgetting: knowledge منسوخ حذف می‌شود
   - Re-learning: knowledge جدید می‌تواند یاد گرفته شود
   
   👆 همه چیز explicit، logged، و traceable است
```

## 📐 معماری

```
┌─────────────────────────────────────────────────────────────────┐
│              Knowledge Decay & Forgetting System               │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────┐                                            │
│  │  Knowledge Unit  │   (Skill, Locator, Memory, Policy...)     │
│  └────────┬─────────┘                                            │
│           │                                                       │
│           ▼                                                       │
│  ┌─────────────────────────────────────┐                         │
│  │      Decay Monitor                  │                         │
│  │  • Track confidence                 │                         │
│  │  • Detect decay signals             │                         │
│  │  • Apply decay curve                │                         │
│  └─────────────────┬───────────────────┘                         │
│                    │                                              │
│                    ▼                                              │
│  ┌─────────────────────────────────────┐                         │
│  │      Quarantine Manager             │                         │
│  │  • Check thresholds                │                         │
│  │  • Quarantine low-confidence       │                         │
│  │  • Block auto-execution            │                         │
│  └─────────────────┬───────────────────┘                         │
│                    │                                              │
│                    ▼                                              │
│  ┌─────────────────────────────────────┐                         │
│  │      Forgetting Engine              │                         │
│  │  • Determine forgetting triggers    │                         │
│  │  • Execute forgetting action        │                         │
│  │  • Log forgetting event             │                         │
│  └─────────────────┬───────────────────┘                         │
│                    │                                              │
│                    ▼                                              │
│  ┌─────────────────────────────────────┐                         │
│  │      Re-learning Gate               │                         │
│  │  • Check eligibility                │                         │
│  │  • Validate new evidence            │                         │
│  │  • Start with min confidence        │                         │
│  └─────────────────────────────────────┘                         │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

## 📋 پیش‌نیازها و Setup

### چک‌لیست قبل از شروع

```bash
# ✅ فاز ۷، ۱۹، و ۲۱ تکمیل شده باشند
python -c "from aria.core.learning import get_learning_manager; print('Learning OK')"
python -c "from aria.core.failure_taxonomy import FailureClassifier; print('Taxonomy OK')"
python -c "from aria.core.failure_ownership import get_failure_ownership_manager; print('Ownership OK')"
```

### ایجاد ساختار فولدرها

```bash
mkdir -p src/aria/core/knowledge_decay
touch src/aria/core/knowledge_decay/__init__.py
touch src/aria/core/knowledge_decay/decay.py
touch src/aria/core/knowledge_decay/quarantine.py
touch src/aria/core/knowledge_decay/forgetting.py
touch src/aria/core/knowledge_decay/relearning.py
touch src/aria/core/knowledge_decay/schema.py
touch src/aria/core/knowledge_decay/policy.py
```

---

## بخش ۱: Knowledge Categories & Decay Rules

### گام ۱: Knowledge Schema

### توضیحات

تعریف schema برای 5 دسته knowledge قابل فراموش:
1. **Episodic Memory** - خاطرات اجرا
2. **Skills** - مهارت‌های یادگرفته شده
3. **Policies & Heuristics** - قوانین و heuristics
4. **UI Locators & Perception Anchors** - locatorهای UI
5. **User Context Assumptions** - فرضیات context کاربر

### پرامپت Codex

```
Create Knowledge Decay Schema in src/aria/core/knowledge_decay/schema.py:

```python
# src/aria/core/knowledge_decay/schema.py
"""
Knowledge Decay & Forgetting Schema.

Defines knowledge categories, decay rules, and forgetting policies.
"""

from enum import Enum
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class KnowledgeCategory(str, Enum):
    """Five forgettable knowledge categories."""
    EPISODIC_MEMORY = "episodic_memory"
    SKILL = "skill"
    POLICY_HEURISTIC = "policy_heuristic"
    UI_LOCATOR = "ui_locator"
    USER_CONTEXT = "user_context"


class KnowledgeState(str, Enum):
    """State of knowledge unit."""
    ACTIVE = "active"
    DECAYING = "decaying"
    QUARANTINED = "quarantined"
    FORGOTTEN = "forgotten"
    RELEARNING = "relearning"


class DecaySignal(str, Enum):
    """Signals that trigger decay."""
    REPEATED_FAILURE = "repeated_failure"
    INCREASED_RETRIES = "increased_retries"
    HITL_FREQUENCY = "hitl_frequency"
    MODEL_MISMATCH = "model_mismatch"
    ENVIRONMENT_CHANGE = "environment_change"
    TIME_BASED = "time_based"
    USER_CONTRADICTION = "user_contradiction"
    INACTIVITY = "inactivity"


class ForgettingTrigger(str, Enum):
    """Triggers for forgetting."""
    CONFIDENCE_THRESHOLD = "confidence_threshold"
    QUARANTINE_DURATION = "quarantine_duration"
    MODEL_DEPRECATED = "model_deprecated"
    USER_RESET = "user_reset"
    EXPLICIT_FORGET = "explicit_forget"
    STORAGE_PRESSURE = "storage_pressure"
    PRIVACY_REQUEST = "privacy_request"


class KnowledgeUnit(BaseModel):
    """Base knowledge unit with decay tracking."""
    knowledge_id: str = Field(..., description="Unique knowledge identifier")
    category: KnowledgeCategory = Field(..., description="Knowledge category")
    state: KnowledgeState = Field(default=KnowledgeState.ACTIVE)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_validated: Optional[datetime] = Field(None)
    last_used: Optional[datetime] = Field(None)
    failure_count: int = Field(default=0)
    success_count: int = Field(default=0)
    decay_signals: List[DecaySignal] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DecayRule(BaseModel):
    """Decay rule for a knowledge category."""
    category: KnowledgeCategory
    decay_curve: str = Field(..., description="Decay curve type: linear, exponential, step")
    decay_rate: float = Field(..., description="Decay rate per signal")
    threshold_quarantine: float = Field(..., description="Confidence threshold for quarantine")
    threshold_forget: float = Field(..., description="Confidence threshold for forgetting")
    signals: List[DecaySignal] = Field(..., description="Applicable decay signals")


class ForgettingPolicy(BaseModel):
    """Forgetting policy for a knowledge category."""
    category: KnowledgeCategory
    triggers: List[ForgettingTrigger] = Field(..., description="Applicable triggers")
    action: str = Field(..., description="Forgetting action: remove, invalidate, archive")
    reversible: bool = Field(default=False, description="Can be reversed")
    audit_required: bool = Field(default=True)


# Decay rules for each category
DECAY_RULES: Dict[KnowledgeCategory, DecayRule] = {
    KnowledgeCategory.EPISODIC_MEMORY: DecayRule(
        category=KnowledgeCategory.EPISODIC_MEMORY,
        decay_curve="exponential",
        decay_rate=0.1,
        threshold_quarantine=0.3,
        threshold_forget=0.1,
        signals=[DecaySignal.TIME_BASED, DecaySignal.STORAGE_PRESSURE]
    ),
    KnowledgeCategory.SKILL: DecayRule(
        category=KnowledgeCategory.SKILL,
        decay_curve="linear",
        decay_rate=0.15,
        threshold_quarantine=0.4,
        threshold_forget=0.2,
        signals=[
            DecaySignal.REPEATED_FAILURE,
            DecaySignal.INCREASED_RETRIES,
            DecaySignal.HITL_FREQUENCY,
            DecaySignal.MODEL_MISMATCH
        ]
    ),
    KnowledgeCategory.UI_LOCATOR: DecayRule(
        category=KnowledgeCategory.UI_LOCATOR,
        decay_curve="step",
        decay_rate=0.3,
        threshold_quarantine=0.5,
        threshold_forget=0.3,
        signals=[
            DecaySignal.REPEATED_FAILURE,
            DecaySignal.ENVIRONMENT_CHANGE
        ]
    ),
    KnowledgeCategory.POLICY_HEURISTIC: DecayRule(
        category=KnowledgeCategory.POLICY_HEURISTIC,
        decay_curve="linear",
        decay_rate=0.1,
        threshold_quarantine=0.4,
        threshold_forget=0.2,
        signals=[
            DecaySignal.USER_CONTRADICTION,
            DecaySignal.POLICY_CONFLICT
        ]
    ),
    KnowledgeCategory.USER_CONTEXT: DecayRule(
        category=KnowledgeCategory.USER_CONTEXT,
        decay_curve="exponential",
        decay_rate=0.05,
        threshold_quarantine=0.3,
        threshold_forget=0.1,
        signals=[
            DecaySignal.TIME_BASED,
            DecaySignal.USER_CONTRADICTION,
            DecaySignal.INACTIVITY
        ]
    ),
}
```

---

## بخش ۲: Decay Monitor

### گام ۲: Decay Engine

### توضیحات

پیاده‌سازی engine که confidence decay را track و apply می‌کند.

### پرامپت Codex

```
Create Decay Engine in src/aria/core/knowledge_decay/decay.py:

```python
# src/aria/core/knowledge_decay/decay.py
"""
Knowledge Decay Engine.

Tracks and applies confidence decay.
"""

from typing import Optional, List
from datetime import datetime, timedelta
from aria.core.knowledge_decay.schema import (
    KnowledgeUnit,
    KnowledgeCategory,
    KnowledgeState,
    DecaySignal,
    DecayRule,
    DECAY_RULES
)


class DecayEngine:
    """Engine for applying confidence decay."""
    
    def __init__(self):
        self.rules = DECAY_RULES
    
    def apply_decay(
        self,
        knowledge: KnowledgeUnit,
        signal: DecaySignal,
        context: Optional[dict] = None
    ) -> KnowledgeUnit:
        """
        Apply decay signal to knowledge unit.
        
        Args:
            knowledge: The knowledge unit
            signal: The decay signal
            context: Additional context
            
        Returns:
            Updated knowledge unit with decayed confidence
        """
        context = context or {}
        
        # Get decay rule for category
        rule = self.rules.get(knowledge.category)
        if not rule:
            return knowledge
        
        # Check if signal applies
        if signal not in rule.signals:
            return knowledge
        
        # Apply decay based on curve type
        if rule.decay_curve == "linear":
            knowledge.confidence = max(
                knowledge.confidence - rule.decay_rate,
                rule.threshold_forget
            )
        elif rule.decay_curve == "exponential":
            knowledge.confidence = knowledge.confidence * (1 - rule.decay_rate)
        elif rule.decay_curve == "step":
            # Step decay: larger drop
            knowledge.confidence = max(
                knowledge.confidence - (rule.decay_rate * 2),
                rule.threshold_forget
            )
        
        # Add signal to history
        if signal not in knowledge.decay_signals:
            knowledge.decay_signals.append(signal)
        
        # Update state
        if knowledge.confidence < rule.threshold_quarantine:
            knowledge.state = KnowledgeState.DECAYING
        
        # Update last validated
        knowledge.last_validated = datetime.utcnow()
        
        return knowledge
    
    def check_time_based_decay(
        self,
        knowledge: KnowledgeUnit,
        max_age_days: int = 90
    ) -> Optional[DecaySignal]:
        """
        Check if time-based decay should apply.
        
        Args:
            knowledge: The knowledge unit
            max_age_days: Maximum age before decay
            
        Returns:
            DecaySignal if decay should apply, None otherwise
        """
        if not knowledge.last_validated:
            return DecaySignal.TIME_BASED
        
        age = datetime.utcnow() - knowledge.last_validated
        if age > timedelta(days=max_age_days):
            return DecaySignal.TIME_BASED
        
        return None


def get_decay_engine() -> DecayEngine:
    """Get singleton decay engine."""
    return DecayEngine()
```

---

## بخش ۳: Quarantine Manager

### گام ۳: Quarantine System

### توضیحات

پیاده‌سازی سیستم quarantine که knowledge با confidence پایین را quarantine می‌کند.

### پرامپت Codex

```
Create Quarantine Manager in src/aria/core/knowledge_decay/quarantine.py:

```python
# src/aria/core/knowledge_decay/quarantine.py
"""
Knowledge Quarantine Manager.

Quarantines low-confidence knowledge and blocks auto-execution.
"""

from typing import Optional, List
from datetime import datetime
from aria.core.knowledge_decay.schema import (
    KnowledgeUnit,
    KnowledgeState,
    DECAY_RULES
)
from aria.core.knowledge_decay.decay import DecayEngine


class QuarantineManager:
    """Manages knowledge quarantine."""
    
    def __init__(self, decay_engine: Optional[DecayEngine] = None):
        self.decay_engine = decay_engine or DecayEngine()
        self.rules = DECAY_RULES
    
    def check_quarantine(
        self,
        knowledge: KnowledgeUnit
    ) -> bool:
        """
        Check if knowledge should be quarantined.
        
        Args:
            knowledge: The knowledge unit
            
        Returns:
            True if should be quarantined
        """
        rule = self.rules.get(knowledge.category)
        if not rule:
            return False
        
        return knowledge.confidence < rule.threshold_quarantine
    
    def quarantine(
        self,
        knowledge: KnowledgeUnit
    ) -> KnowledgeUnit:
        """
        Quarantine knowledge unit.
        
        Args:
            knowledge: The knowledge unit
            
        Returns:
            Quarantined knowledge unit
        """
        knowledge.state = KnowledgeState.QUARANTINED
        knowledge.metadata["quarantined_at"] = datetime.utcnow().isoformat()
        knowledge.metadata["quarantine_reason"] = f"confidence_below_threshold_{knowledge.confidence}"
        
        return knowledge
    
    def is_auto_executable(
        self,
        knowledge: KnowledgeUnit
    ) -> bool:
        """
        Check if knowledge can be auto-executed.
        
        Quarantined knowledge cannot be auto-executed.
        """
        return knowledge.state != KnowledgeState.QUARANTINED
    
    def allow_hitl_execution(
        self,
        knowledge: KnowledgeUnit
    ) -> bool:
        """
        Check if knowledge can be used in HITL-assisted execution.
        
        Quarantined knowledge can still be used with HITL.
        """
        return knowledge.state in [
            KnowledgeState.QUARANTINED,
            KnowledgeState.ACTIVE,
            KnowledgeState.DECAYING
        ]


def get_quarantine_manager() -> QuarantineManager:
    """Get singleton quarantine manager."""
    return QuarantineManager()
```

---

## بخش ۴: Forgetting Engine

### گام ۴: Forgetting System

### توضیحات

پیاده‌سازی engine که forgetting را execute می‌کند.

### پرامپت Codex

```
Create Forgetting Engine in src/aria/core/knowledge_decay/forgetting.py:

```python
# src/aria/core/knowledge_decay/forgetting.py
"""
Knowledge Forgetting Engine.

Executes forgetting actions for deprecated knowledge.
"""

from typing import Optional, Dict, Any
from datetime import datetime
from aria.core.knowledge_decay.schema import (
    KnowledgeUnit,
    KnowledgeState,
    ForgettingTrigger,
    DECAY_RULES
)
from aria.core.knowledge_decay.quarantine import QuarantineManager


class ForgettingEngine:
    """Engine for executing forgetting actions."""
    
    def __init__(self, quarantine_manager: Optional[QuarantineManager] = None):
        self.quarantine_manager = quarantine_manager or QuarantineManager()
        self.rules = DECAY_RULES
    
    def check_forgetting_trigger(
        self,
        knowledge: KnowledgeUnit,
        trigger: ForgettingTrigger,
        context: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Check if forgetting trigger is met.
        
        Args:
            knowledge: The knowledge unit
            trigger: The forgetting trigger
            context: Additional context
            
        Returns:
            True if trigger is met
        """
        context = context or {}
        rule = self.rules.get(knowledge.category)
        
        if trigger == ForgettingTrigger.CONFIDENCE_THRESHOLD:
            return knowledge.confidence < rule.threshold_forget
        
        if trigger == ForgettingTrigger.QUARANTINE_DURATION:
            quarantined_at = knowledge.metadata.get("quarantined_at")
            if not quarantined_at:
                return False
            # Check if quarantined for N executions
            quarantine_duration = context.get("quarantine_duration_executions", 10)
            return knowledge.failure_count >= quarantine_duration
        
        if trigger == ForgettingTrigger.MODEL_DEPRECATED:
            return context.get("model_deprecated", False)
        
        if trigger == ForgettingTrigger.USER_RESET:
            return context.get("user_reset", False)
        
        if trigger == ForgettingTrigger.EXPLICIT_FORGET:
            return context.get("explicit_forget", False)
        
        if trigger == ForgettingTrigger.STORAGE_PRESSURE:
            return context.get("storage_pressure", False)
        
        if trigger == ForgettingTrigger.PRIVACY_REQUEST:
            return context.get("privacy_request", False)
        
        return False
    
    def forget(
        self,
        knowledge: KnowledgeUnit,
        trigger: ForgettingTrigger,
        context: Optional[Dict[str, Any]] = None
    ) -> KnowledgeUnit:
        """
        Execute forgetting action.
        
        Args:
            knowledge: The knowledge unit
            trigger: The forgetting trigger
            context: Additional context
            
        Returns:
            Forgotten knowledge unit
        """
        context = context or {}
        
        # Mark as forgotten
        knowledge.state = KnowledgeState.FORGOTTEN
        knowledge.metadata["forgotten_at"] = datetime.utcnow().isoformat()
        knowledge.metadata["forgetting_trigger"] = trigger.value
        knowledge.metadata["forgetting_context"] = context
        
        # Action depends on category
        if knowledge.category == "episodic_memory":
            # Remove from retrieval, preserve metadata
            knowledge.metadata["removed_from_retrieval"] = True
        elif knowledge.category == "ui_locator":
            # Invalidate locator
            knowledge.metadata["invalidated"] = True
        elif knowledge.category == "skill":
            # Remove from auto-execution
            knowledge.metadata["removed_from_auto_execution"] = True
        
        # Log forgetting event
        await self._log_forgetting(knowledge, trigger, context)
        
        return knowledge
    
    async def _log_forgetting(
        self,
        knowledge: KnowledgeUnit,
        trigger: ForgettingTrigger,
        context: Dict[str, Any]
    ):
        """Log forgetting event for audit."""
        from aria.core.observability import get_audit_logger
        logger = get_audit_logger()
        await logger.log_forgetting(
            knowledge_id=knowledge.knowledge_id,
            category=knowledge.category,
            trigger=trigger.value,
            context=context
        )


def get_forgetting_engine() -> ForgettingEngine:
    """Get singleton forgetting engine."""
    return ForgettingEngine()
```

---

## بخش ۵: Re-learning Eligibility

### گام ۵: Re-learning Gate

### توضیحات

پیاده‌سازی gate که eligibility برای re-learning را بررسی می‌کند.

### پرامپت Codex

```
Create Re-learning Gate in src/aria/core/knowledge_decay/relearning.py:

```python
# src/aria/core/knowledge_decay/relearning.py
"""
Re-learning Eligibility Gate.

Determines when forgotten knowledge can be re-learned.
"""

from typing import Optional, Dict, Any
from datetime import datetime
from aria.core.knowledge_decay.schema import (
    KnowledgeUnit,
    KnowledgeState,
    KnowledgeCategory
)


class RelearningGate:
    """Gate for re-learning eligibility."""
    
    MIN_CONFIDENCE = 0.2  # Start with minimum confidence
    
    def check_eligibility(
        self,
        knowledge: KnowledgeUnit,
        context: Optional[Dict[str, Any]] = None
    ) -> tuple[bool, str]:
        """
        Check if forgotten knowledge can be re-learned.
        
        Args:
            knowledge: The forgotten knowledge unit
            context: Additional context
            
        Returns:
            (eligible, reason)
        """
        context = context or {}
        
        # Must be forgotten
        if knowledge.state != KnowledgeState.FORGOTTEN:
            return False, "Knowledge is not forgotten"
        
        # Check explicit relearn request
        if not context.get("explicit_relearn_request"):
            return False, "Explicit relearn request required"
        
        # Check environment stability
        if not context.get("environment_stable", True):
            return False, "Environment is not stable"
        
        # Check model compatibility
        if not self._check_model_compatibility(knowledge, context):
            return False, "Model is not compatible"
        
        # Check trust level
        if not self._check_trust_level(context):
            return False, "Insufficient trust level"
        
        # Check fresh evidence
        if not context.get("fresh_successful_execution"):
            return False, "No fresh successful execution"
        
        return True, "Eligible for re-learning"
    
    def start_relearning(
        self,
        knowledge: KnowledgeUnit
    ) -> KnowledgeUnit:
        """
        Start re-learning process.
        
        Args:
            knowledge: The forgotten knowledge unit
            
        Returns:
            Knowledge unit in relearning state
        """
        knowledge.state = KnowledgeState.RELEARNING
        knowledge.confidence = self.MIN_CONFIDENCE  # Start from minimum
        knowledge.metadata["relearning_started_at"] = datetime.utcnow().isoformat()
        knowledge.metadata["original_failure_id"] = knowledge.metadata.get("forgotten_at")
        
        return knowledge
    
    def _check_model_compatibility(
        self,
        knowledge: KnowledgeUnit,
        context: Dict[str, Any]
    ) -> bool:
        """Check if current model is compatible."""
        original_model = knowledge.metadata.get("model_version")
        current_model = context.get("current_model_version")
        
        if not original_model or not current_model:
            return True  # Assume compatible if unknown
        
        # Same or newer model is compatible
        return current_model >= original_model
    
    def _check_trust_level(self, context: Dict[str, Any]) -> bool:
        """Check if trust level is sufficient."""
        trust_level = context.get("trust_level", 0.5)
        min_trust = context.get("min_trust_for_relearning", 0.6)
        return trust_level >= min_trust


def get_relearning_gate() -> RelearningGate:
    """Get singleton relearning gate."""
    return RelearningGate()
```

---

## بخش ۶: Integration

### گام ۶: Knowledge Decay Manager

### توضیحات

یکپارچه‌سازی همه components در یک manager اصلی.

### پرامپت Codex

```
Create Knowledge Decay Manager in src/aria/core/knowledge_decay/__init__.py:

```python
# src/aria/core/knowledge_decay/__init__.py
"""
Knowledge Decay & Forgetting System.

Main manager integrating all components.
"""

from aria.core.knowledge_decay.decay import DecayEngine, get_decay_engine
from aria.core.knowledge_decay.quarantine import QuarantineManager, get_quarantine_manager
from aria.core.knowledge_decay.forgetting import ForgettingEngine, get_forgetting_engine
from aria.core.knowledge_decay.relearning import RelearningGate, get_relearning_gate
from aria.core.knowledge_decay.schema import (
    KnowledgeUnit,
    KnowledgeCategory,
    KnowledgeState,
    DecaySignal,
    ForgettingTrigger
)


class KnowledgeDecayManager:
    """Main manager for knowledge decay and forgetting."""
    
    def __init__(
        self,
        decay_engine: Optional[DecayEngine] = None,
        quarantine_manager: Optional[QuarantineManager] = None,
        forgetting_engine: Optional[ForgettingEngine] = None,
        relearning_gate: Optional[RelearningGate] = None
    ):
        self.decay_engine = decay_engine or get_decay_engine()
        self.quarantine_manager = quarantine_manager or get_quarantine_manager()
        self.forgetting_engine = forgetting_engine or get_forgetting_engine()
        self.relearning_gate = relearning_gate or get_relearning_gate()
    
    async def process_decay_signal(
        self,
        knowledge: KnowledgeUnit,
        signal: DecaySignal,
        context: Optional[dict] = None
    ) -> KnowledgeUnit:
        """
        Process a decay signal.
        
        Args:
            knowledge: The knowledge unit
            signal: The decay signal
            context: Additional context
            
        Returns:
            Updated knowledge unit
        """
        # Apply decay
        knowledge = self.decay_engine.apply_decay(knowledge, signal, context)
        
        # Check quarantine
        if self.quarantine_manager.check_quarantine(knowledge):
            knowledge = self.quarantine_manager.quarantine(knowledge)
        
        return knowledge
    
    async def process_forgetting_trigger(
        self,
        knowledge: KnowledgeUnit,
        trigger: ForgettingTrigger,
        context: Optional[dict] = None
    ) -> KnowledgeUnit:
        """
        Process a forgetting trigger.
        
        Args:
            knowledge: The knowledge unit
            trigger: The forgetting trigger
            context: Additional context
            
        Returns:
            Updated knowledge unit
        """
        if self.forgetting_engine.check_forgetting_trigger(knowledge, trigger, context):
            knowledge = await self.forgetting_engine.forget(knowledge, trigger, context)
        
        return knowledge
    
    async def process_relearning_request(
        self,
        knowledge: KnowledgeUnit,
        context: Optional[dict] = None
    ) -> tuple[bool, KnowledgeUnit]:
        """
        Process a re-learning request.
        
        Args:
            knowledge: The forgotten knowledge unit
            context: Additional context
            
        Returns:
            (success, updated knowledge unit)
        """
        eligible, reason = self.relearning_gate.check_eligibility(knowledge, context)
        
        if eligible:
            knowledge = self.relearning_gate.start_relearning(knowledge)
            return True, knowledge
        
        return False, knowledge


def get_knowledge_decay_manager() -> KnowledgeDecayManager:
    """Get singleton knowledge decay manager."""
    return KnowledgeDecayManager()
```

---

## بخش ۷: Configuration

### گام ۷: Configuration File

### توضیحات

افزودن تنظیمات برای Knowledge Decay & Forgetting.

### پرامپت Codex

```
Create configuration file config/knowledge_decay.yaml:

```yaml
# config/knowledge_decay.yaml
knowledge_decay:
  # Enable decay monitoring
  enabled: true
  
  # Decay settings per category
  categories:
    episodic_memory:
      max_age_days: 90
      decay_rate: 0.1
      threshold_quarantine: 0.3
      threshold_forget: 0.1
    
    skill:
      decay_rate: 0.15
      threshold_quarantine: 0.4
      threshold_forget: 0.2
      quarantine_duration_executions: 10
    
    ui_locator:
      decay_rate: 0.3
      threshold_quarantine: 0.5
      threshold_forget: 0.3
      max_failures_before_forget: 5
    
    policy_heuristic:
      decay_rate: 0.1
      threshold_quarantine: 0.4
      threshold_forget: 0.2
    
    user_context:
      max_age_days: 180
      decay_rate: 0.05
      threshold_quarantine: 0.3
      threshold_forget: 0.1
  
  # Re-learning settings
  relearning:
    min_confidence_start: 0.2
    min_trust_level: 0.6
    require_fresh_evidence: true
    require_explicit_request: true
  
  # Audit
  audit:
    log_all_decay: true
    log_all_forgetting: true
    retention_days: 180
```

---

## بخش ۸: Test Matrix

### گام ۸: Decay Test Matrix

### توضیحات

ایجاد test matrix برای validation decay و forgetting behavior.

### پرامپت Codex

```
Create test file tests/test_knowledge_decay.py:

```python
# tests/test_knowledge_decay.py
"""
Knowledge Decay & Forgetting Test Matrix.

Validates decay, quarantine, forgetting, and re-learning behavior.
"""

import pytest
from aria.core.knowledge_decay import (
    get_knowledge_decay_manager,
    KnowledgeUnit,
    KnowledgeCategory,
    KnowledgeState,
    DecaySignal,
    ForgettingTrigger
)


class TestEpisodicMemoryDecay:
    """Test episodic memory decay."""
    
    def test_time_expiry_decay(self):
        """D-MEM-01: Time expiry causes confidence decay."""
        manager = get_knowledge_decay_manager()
        memory = KnowledgeUnit(
            knowledge_id="mem-001",
            category=KnowledgeCategory.EPISODIC_MEMORY,
            confidence=1.0
        )
        
        # Simulate time-based decay
        memory = manager.process_decay_signal(
            memory,
            DecaySignal.TIME_BASED
        )
        
        assert memory.confidence < 1.0
        assert memory.state == KnowledgeState.DECAYING
    
    def test_user_purge_forgets(self):
        """D-MEM-02: User purge removes memory."""
        manager = get_knowledge_decay_manager()
        memory = KnowledgeUnit(
            knowledge_id="mem-002",
            category=KnowledgeCategory.EPISODIC_MEMORY
        )
        
        memory = manager.process_forgetting_trigger(
            memory,
            ForgettingTrigger.USER_RESET,
            {"user_reset": True}
        )
        
        assert memory.state == KnowledgeState.FORGOTTEN


class TestSkillDecay:
    """Test skill decay."""
    
    def test_repeated_failure_decays(self):
        """D-SK-01: Repeated failure causes confidence decay."""
        manager = get_knowledge_decay_manager()
        skill = KnowledgeUnit(
            knowledge_id="skill-001",
            category=KnowledgeCategory.SKILL,
            confidence=1.0
        )
        
        skill = manager.process_decay_signal(
            skill,
            DecaySignal.REPEATED_FAILURE
        )
        
        assert skill.confidence < 1.0
    
    def test_quarantined_skill_not_auto_used(self):
        """D-SK-03: Quarantined skill cannot be auto-executed."""
        from aria.core.knowledge_decay.quarantine import get_quarantine_manager
        
        quarantine_manager = get_quarantine_manager()
        skill = KnowledgeUnit(
            knowledge_id="skill-002",
            category=KnowledgeCategory.SKILL,
            confidence=0.3  # Below threshold
        )
        
        skill = quarantine_manager.quarantine(skill)
        assert not quarantine_manager.is_auto_executable(skill)
        assert quarantine_manager.allow_hitl_execution(skill)


class TestUILocatorDecay:
    """Test UI locator decay."""
    
    def test_element_not_found_decays(self):
        """D-UI-01: Element not found causes confidence decay."""
        manager = get_knowledge_decay_manager()
        locator = KnowledgeUnit(
            knowledge_id="locator-001",
            category=KnowledgeCategory.UI_LOCATOR,
            confidence=1.0
        )
        
        locator = manager.process_decay_signal(
            locator,
            DecaySignal.REPEATED_FAILURE
        )
        
        assert locator.confidence < 1.0
    
    def test_invalid_locator_retry_blocked(self):
        """D-UI-03: Invalid locator retry is blocked."""
        from aria.core.knowledge_decay.quarantine import get_quarantine_manager
        
        quarantine_manager = get_quarantine_manager()
        locator = KnowledgeUnit(
            knowledge_id="locator-002",
            category=KnowledgeCategory.UI_LOCATOR,
            confidence=0.2  # Below forget threshold
        )
        
        assert not quarantine_manager.is_auto_executable(locator)


class TestRelearning:
    """Test re-learning eligibility."""
    
    def test_relearn_starts_with_min_confidence(self):
        """D-SK-05: Re-learned skill starts with minimum confidence."""
        from aria.core.knowledge_decay.relearning import get_relearning_gate
        
        gate = get_relearning_gate()
        skill = KnowledgeUnit(
            knowledge_id="skill-003",
            category=KnowledgeCategory.SKILL,
            state=KnowledgeState.FORGOTTEN
        )
        
        skill = gate.start_relearning(skill)
        assert skill.confidence == gate.MIN_CONFIDENCE
        assert skill.state == KnowledgeState.RELEARNING
```

---

## چک‌لیست تکمیل فاز

- [ ] Schema کامل برای 5 دسته knowledge
- [ ] Decay Engine با decay curves مختلف
- [ ] Quarantine Manager با threshold checking
- [ ] Forgetting Engine با triggers مختلف
- [ ] Re-learning Gate با eligibility checks
- [ ] Integration Manager
- [ ] Configuration file
- [ ] Test Matrix کامل
- [ ] Unit tests
- [ ] Integration tests

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 22 | Phase 07 (Learning) | Phase 23 (Data Governance) |
| | Phase 19 (Failure Taxonomy) | |
| | Phase 21 (Failure Ownership) | |

---

## ➡️ فاز بعدی

[Phase 23: Data Governance & Compliance →](phase-23-data-governance-compliance.md)
