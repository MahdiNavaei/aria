---
title: "Phase 21: Failure Ownership Model — مدل مسئولیت‌پذیری خطاها"
version: v1.0
date: "2026-02-05"
status: pending
priority: critical
depends_on: ["phase-19", "phase-20"]
enables: ["phase-22"]
is_new: true
---

# فاز ۲۱: Failure Ownership Model 🆕

> **یادداشت مسیر (به‌روزشده):** مسیر canonical پیاده‌سازی این فاز `src/aria/ownership/` و کانفیگ آن `config/ownership.yaml` است. مسیرهای `src/aria/core/failure_ownership` و `config/failure_ownership.yaml` مربوط به نسخه‌ی طرح اولیه هستند.

## 🎯 هدف فاز

پیاده‌سازی **Failure Ownership Model** — مدل صریح و قابل اجرا برای تعیین:
- **چه چیزی یک failure است**
- **کدام لایه مالک آن failure است**
- **چه کسی مسئول recovery است**
- **چگونه blame به اشتباه تخصیص داده نمی‌شود**
- **چگونه کاربر مطلع می‌شود**

هدف این است که:
- Debugging قابل پیش‌بینی باشد
- Recovery قابل پاسخگویی باشد
- اعتماد پایدار بماند

> 🎯 **اهمیت:** بدون Ownership Model صریح، failures به اشتباه به عنوان "مشکلات LLM" برچسب می‌خورند، مهندسان لایه اشتباه را debug می‌کنند، و کاربران اعتماد خود را از دست می‌دهند.

## 🧠 مفهوم کلیدی

### مشکل بدون Ownership Model

```
❌ بدون Ownership:
   - "LLM failed" → اما واقعاً UI invalid intent فرستاده
   - "Network error" → اما واقعاً Policy block کرده
   - "Model hallucination" → اما واقعاً Execution layer element پیدا نکرده
   
   👆 همه چیز به LLM نسبت داده می‌شود!
```

### راه‌حل: Failure Ownership Model

```
✅ با Ownership:
   - هر failure یک owner مشخص دارد
   - Owner = لایه‌ای که باید پاسخ دهد
   - Owner ≠ لایه‌ای که "سبب" شده (ممکن است متفاوت باشد)
   - User-facing message همیشه owner را نشان می‌دهد
```

## 📐 معماری

```
┌─────────────────────────────────────────────────────────────────┐
│                    Failure Ownership System                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────┐                                            │
│  │  Failure Event   │   (from any component)                     │
│  └────────┬─────────┘                                            │
│           │                                                       │
│           ▼                                                       │
│  ┌─────────────────────────────────────┐                         │
│  │      Ownership Resolver              │                         │
│  │  • Detect failure type               │                         │
│  │  • Assign primary owner              │                         │
│  │  • Identify secondary contributors    │                         │
│  │  • Determine recovery policy          │                         │
│  └─────────────────┬───────────────────┘                         │
│                    │                                              │
│                    ▼                                              │
│  ┌─────────────────────────────────────┐                         │
│  │      Ownership Record               │                         │
│  │  • failure_id                      │                         │
│  │  • owner (layer)                   │                         │
│  │  • timestamp                       │                         │
│  │  • task_id                         │                         │
│  │  • recovery_attempted               │                         │
│  │  • final_state                     │                         │
│  └─────────────────┬───────────────────┘                         │
│                    │                                              │
│           ┌───────┴───────┐                                      │
│           ▼               ▼                                       │
│  ┌──────────────┐ ┌──────────────────────────┐                   │
│  │  Recovery    │ │    User Communication     │                   │
│  │  Handler     │ │    (Owner-based message)  │                   │
│  └──────────────┘ └──────────────────────────┘                   │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

## 📋 پیش‌نیازها و Setup

### چک‌لیست قبل از شروع

```bash
# ✅ فاز ۱۹ و ۲۰ تکمیل شده باشند
python -c "from aria.core.failure_taxonomy import FailureClassifier; print('Taxonomy OK')"
python -c "from aria.core.teacher import TeacherFeedback; print('Teacher OK')"
```

### ایجاد ساختار فولدرها

```bash
mkdir -p src/aria/core/failure_ownership
touch src/aria/core/failure_ownership/__init__.py
touch src/aria/core/failure_ownership/ownership.py
touch src/aria/core/failure_ownership/resolver.py
touch src/aria/core/failure_ownership/recovery.py
touch src/aria/core/failure_ownership/messaging.py
touch src/aria/core/failure_ownership/schema.py
```

---

## گام ۱: Failure Ownership Schema

### توضیحات

تعریف schema کامل برای Failure Ownership که شامل:
- **Ownership Layers**: 7 لایه مالکیت (User, UI, Policy, Brain, Model, Execution, Infrastructure)
- **Ownership Record**: رکورد کامل ownership با metadata
- **Recovery Policy**: سیاست recovery برای هر owner

### پرامپت Codex

```
Create Failure Ownership Schema in src/aria/core/failure_ownership/schema.py:

```python
# src/aria/core/failure_ownership/schema.py
"""
Failure Ownership Model Schema.

Defines ownership layers, ownership records, and recovery policies.
"""

from enum import Enum
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class OwnershipLayer(str, Enum):
    """The 7 ownership layers in ARIA."""
    USER = "user"
    UI = "ui"
    POLICY = "policy"
    BRAIN = "brain"
    MODEL = "model"
    EXECUTION = "execution"
    INFRASTRUCTURE = "infrastructure"


class RecoveryStrategy(str, Enum):
    """Recovery strategies for each owner."""
    ASK_CORRECTION = "ask_correction"  # User
    BLOCK_AND_FIX = "block_and_fix"  # UI
    NO_RECOVERY = "no_recovery"  # Policy (by design)
    REPLAN = "replan"  # Brain
    DOWNGRADE_ROLLBACK = "downgrade_rollback"  # Model
    RETRY_FALLBACK = "retry_fallback"  # Execution
    RESUME = "resume"  # Infrastructure


class OwnershipRecord(BaseModel):
    """Complete ownership record for a failure."""
    failure_id: str = Field(..., description="Unique failure identifier")
    owner: OwnershipLayer = Field(..., description="Primary owner layer")
    secondary_contributors: List[OwnershipLayer] = Field(
        default_factory=list,
        description="Secondary contributing layers"
    )
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    task_id: Optional[str] = Field(None, description="Associated task ID")
    failure_type: str = Field(..., description="Type of failure")
    failure_context: Dict[str, Any] = Field(
        default_factory=dict,
        description="Context about the failure"
    )
    recovery_strategy: RecoveryStrategy = Field(
        ...,
        description="Recovery strategy for this owner"
    )
    recovery_attempted: bool = Field(default=False)
    recovery_successful: Optional[bool] = Field(None)
    final_state: str = Field(..., description="Final state after recovery")
    user_message: str = Field(..., description="User-facing message")
    audit_log_id: Optional[str] = Field(None, description="Audit log reference")


class OwnershipMatrix(BaseModel):
    """Canonical ownership matrix."""
    layer: OwnershipLayer
    examples: List[str] = Field(..., description="Example failure types")
    recovery_strategy: RecoveryStrategy
    user_message_template: str = Field(
        ...,
        description="Template for user-facing messages"
    )
    system_response: str = Field(..., description="System response description")


# Canonical ownership matrix
OWNERSHIP_MATRIX: Dict[OwnershipLayer, OwnershipMatrix] = {
    OwnershipLayer.USER: OwnershipMatrix(
        layer=OwnershipLayer.USER,
        examples=[
            "Incorrect resume uploaded",
            "Wrong job selected",
            "Manual override leading to rejection"
        ],
        recovery_strategy=RecoveryStrategy.ASK_CORRECTION,
        user_message_template="Please correct: {details}",
        system_response="Detect, warn, log, allow correction"
    ),
    OwnershipLayer.UI: OwnershipMatrix(
        layer=OwnershipLayer.UI,
        examples=[
            "UI sends invalid intent",
            "UI hides critical HITL prompt",
            "UI misrepresents state"
        ],
        recovery_strategy=RecoveryStrategy.BLOCK_AND_FIX,
        user_message_template="Action could not be performed due to interface constraints.",
        system_response="Reject intent, log contract violation, block execution"
    ),
    OwnershipLayer.POLICY: OwnershipMatrix(
        layer=OwnershipLayer.POLICY,
        examples=[
            "Action blocked by safety",
            "Trust level too low",
            "Policy conflict"
        ],
        recovery_strategy=RecoveryStrategy.NO_RECOVERY,
        user_message_template="ARIA could not safely complete this action: {reason}",
        system_response="Explicit block, human-readable explanation, suggest safer alternative"
    ),
    OwnershipLayer.BRAIN: OwnershipMatrix(
        layer=OwnershipLayer.BRAIN,
        examples=[
            "Invalid plan sequence",
            "Infinite loop detected",
            "Incorrect task decomposition"
        ],
        recovery_strategy=RecoveryStrategy.REPLAN,
        user_message_template="ARIA could not reliably plan this task.",
        system_response="Abort plan, attempt replan, escalate to HITL if repeated"
    ),
    OwnershipLayer.MODEL: OwnershipMatrix(
        layer=OwnershipLayer.MODEL,
        examples=[
            "Hallucinated instruction",
            "Wrong reasoning chain",
            "Skill mismatch after model change"
        ],
        recovery_strategy=RecoveryStrategy.DOWNGRADE_ROLLBACK,
        user_message_template="ARIA encountered a reasoning issue and stopped.",
        system_response="Confidence decay, skill quarantine, optional model rollback"
    ),
    OwnershipLayer.EXECUTION: OwnershipMatrix(
        layer=OwnershipLayer.EXECUTION,
        examples=[
            "Element not found",
            "Submit button failed",
            "Browser blocked"
        ],
        recovery_strategy=RecoveryStrategy.RETRY_FALLBACK,
        user_message_template="The action could not be completed due to the target system.",
        system_response="Retry (bounded), fallback strategy, partial success reporting"
    ),
    OwnershipLayer.INFRASTRUCTURE: OwnershipMatrix(
        layer=OwnershipLayer.INFRASTRUCTURE,
        examples=[
            "Network down",
            "Disk full",
            "GPU OOM",
            "Process crash"
        ],
        recovery_strategy=RecoveryStrategy.RESUME,
        user_message_template="ARIA encountered a system issue and will resume when available.",
        system_response="Suspend tasks, preserve state, resume on recovery"
    ),
}
```

---

## گام ۲: Ownership Resolver

### توضیحات

پیاده‌سازی resolver که ownership را در زمان detection تعیین می‌کند:
- **Ownership Assignment**: تخصیص owner بر اساس failure type و context
- **Secondary Contributors**: شناسایی لایه‌های ثانویه
- **Recovery Policy Selection**: انتخاب سیاست recovery مناسب

### پرامپت Codex

```
Create Ownership Resolver in src/aria/core/failure_ownership/resolver.py:

```python
# src/aria/core/failure_ownership/resolver.py
"""
Failure Ownership Resolver.

Determines ownership at failure detection time.
"""

from typing import Optional, List, Dict, Any
from aria.core.failure_ownership.schema import (
    OwnershipLayer,
    OwnershipRecord,
    RecoveryStrategy,
    OWNERSHIP_MATRIX
)
from aria.core.failure_taxonomy import FailureRecord


class OwnershipResolver:
    """Resolves ownership for failures."""
    
    def __init__(self):
        self.matrix = OWNERSHIP_MATRIX
    
    def resolve_ownership(
        self,
        failure: FailureRecord,
        context: Optional[Dict[str, Any]] = None
    ) -> OwnershipRecord:
        """
        Resolve ownership for a failure.
        
        Args:
            failure: The failure record
            context: Additional context about the failure
            
        Returns:
            OwnershipRecord with assigned owner and recovery strategy
        """
        context = context or {}
        
        # Determine primary owner based on failure type and source
        owner = self._determine_primary_owner(failure, context)
        
        # Identify secondary contributors
        secondary = self._identify_secondary_contributors(failure, context)
        
        # Get recovery strategy from matrix
        recovery_strategy = self.matrix[owner].recovery_strategy
        
        # Generate user message
        user_message = self._generate_user_message(owner, failure, context)
        
        return OwnershipRecord(
            failure_id=failure.failure_id,
            owner=owner,
            secondary_contributors=secondary,
            task_id=context.get("task_id"),
            failure_type=failure.category,
            failure_context={
                "source": failure.source,
                "severity": failure.severity,
                "message": failure.message,
                **context
            },
            recovery_strategy=recovery_strategy,
            final_state="pending",
            user_message=user_message
        )
    
    def _determine_primary_owner(
        self,
        failure: FailureRecord,
        context: Dict[str, Any]
    ) -> OwnershipLayer:
        """Determine primary owner based on failure characteristics."""
        
        # User-owned failures
        if failure.category == "USER_ERROR":
            return OwnershipLayer.USER
        
        # UI-owned failures
        if failure.source == "ui" or failure.category == "UI_CONTRACT_VIOLATION":
            return OwnershipLayer.UI
        
        # Policy-owned failures
        if failure.category == "SAFETY_BLOCK" or failure.category == "POLICY_BLOCK":
            return OwnershipLayer.POLICY
        
        # Brain-owned failures
        if failure.source == "brain" and failure.category in [
            "PLAN_ERROR", "INFINITE_LOOP", "TASK_DECOMPOSITION_ERROR"
        ]:
            return OwnershipLayer.BRAIN
        
        # Model-owned failures
        if failure.category in ["HALLUCINATION", "REASONING_ERROR", "SKILL_MISMATCH"]:
            return OwnershipLayer.MODEL
        
        # Execution-owned failures
        if failure.source in ["hand", "eye"] and failure.category in [
            "ELEMENT_NOT_FOUND", "ACTION_FAILED", "TIMEOUT"
        ]:
            return OwnershipLayer.EXECUTION
        
        # Infrastructure-owned failures (default)
        return OwnershipLayer.INFRASTRUCTURE
    
    def _identify_secondary_contributors(
        self,
        failure: FailureRecord,
        context: Dict[str, Any]
    ) -> List[OwnershipLayer]:
        """Identify secondary contributing layers."""
        contributors = []
        
        # If UI sent invalid intent, UI is secondary contributor
        if failure.source != "ui" and context.get("ui_intent_invalid"):
            contributors.append(OwnershipLayer.UI)
        
        # If model provided bad input to execution, model is contributor
        if failure.source == "hand" and context.get("model_instruction_unclear"):
            contributors.append(OwnershipLayer.MODEL)
        
        # If policy blocked but execution tried anyway, both are contributors
        if failure.category == "EXECUTION_ERROR" and context.get("policy_warning_ignored"):
            contributors.append(OwnershipLayer.POLICY)
        
        return contributors
    
    def _generate_user_message(
        self,
        owner: OwnershipLayer,
        failure: FailureRecord,
        context: Dict[str, Any]
    ) -> str:
        """Generate user-facing message based on owner."""
        template = self.matrix[owner].user_message_template
        
        # Fill template with context
        details = context.get("details", failure.message)
        reason = context.get("reason", "safety constraints")
        
        return template.format(details=details, reason=reason)


def get_ownership_resolver() -> OwnershipResolver:
    """Get singleton ownership resolver."""
    return OwnershipResolver()
```

---

## گام ۳: Recovery Handler

### توضیحات

پیاده‌سازی handler که recovery را بر اساس ownership و recovery strategy انجام می‌دهد.

### پرامپت Codex

```
Create Recovery Handler in src/aria/core/failure_ownership/recovery.py:

```python
# src/aria/core/failure_ownership/recovery.py
"""
Failure Recovery Handler.

Handles recovery based on ownership and recovery strategy.
"""

from typing import Optional, Dict, Any
from aria.core.failure_ownership.schema import (
    OwnershipRecord,
    RecoveryStrategy,
    OwnershipLayer
)
from aria.core.failure_ownership.resolver import OwnershipResolver


class RecoveryHandler:
    """Handles failure recovery based on ownership."""
    
    def __init__(self, resolver: Optional[OwnershipResolver] = None):
        self.resolver = resolver or OwnershipResolver()
    
    async def attempt_recovery(
        self,
        ownership_record: OwnershipRecord,
        context: Optional[Dict[str, Any]] = None
    ) -> OwnershipRecord:
        """
        Attempt recovery based on ownership strategy.
        
        Args:
            ownership_record: The ownership record
            context: Additional context
            
        Returns:
            Updated ownership record with recovery results
        """
        context = context or {}
        
        # Mark recovery as attempted
        ownership_record.recovery_attempted = True
        
        # Execute recovery strategy
        if ownership_record.recovery_strategy == RecoveryStrategy.ASK_CORRECTION:
            result = await self._ask_user_correction(ownership_record, context)
        elif ownership_record.recovery_strategy == RecoveryStrategy.BLOCK_AND_FIX:
            result = await self._block_and_fix_ui(ownership_record, context)
        elif ownership_record.recovery_strategy == RecoveryStrategy.NO_RECOVERY:
            result = await self._no_recovery_policy(ownership_record, context)
        elif ownership_record.recovery_strategy == RecoveryStrategy.REPLAN:
            result = await self._replan_brain(ownership_record, context)
        elif ownership_record.recovery_strategy == RecoveryStrategy.DOWNGRADE_ROLLBACK:
            result = await self._downgrade_model(ownership_record, context)
        elif ownership_record.recovery_strategy == RecoveryStrategy.RETRY_FALLBACK:
            result = await self._retry_execution(ownership_record, context)
        elif ownership_record.recovery_strategy == RecoveryStrategy.RESUME:
            result = await self._resume_infrastructure(ownership_record, context)
        else:
            result = False
        
        ownership_record.recovery_successful = result
        ownership_record.final_state = "recovered" if result else "failed"
        
        return ownership_record
    
    async def _ask_user_correction(
        self,
        record: OwnershipRecord,
        context: Dict[str, Any]
    ) -> bool:
        """User-owned failure: ask for correction."""
        # Trigger HITL for user correction
        # This is handled by UI layer
        return True  # User will correct
    
    async def _block_and_fix_ui(
        self,
        record: OwnershipRecord,
        context: Dict[str, Any]
    ) -> bool:
        """UI-owned failure: block and fix UI."""
        # Log UI contract violation
        # Block execution
        # UI layer must fix
        return True  # Blocked successfully
    
    async def _no_recovery_policy(
        self,
        record: OwnershipRecord,
        context: Dict[str, Any]
    ) -> bool:
        """Policy-owned failure: no recovery (by design)."""
        # Policy blocks are successes, not bugs
        return True  # Blocked as intended
    
    async def _replan_brain(
        self,
        record: OwnershipRecord,
        context: Dict[str, Any]
    ) -> bool:
        """Brain-owned failure: attempt replan."""
        # Abort current plan
        # Attempt replanning
        # Escalate to HITL if repeated
        from aria.core.brain import Brain
        brain = Brain()
        return await brain.replan(context.get("task_id"))
    
    async def _downgrade_model(
        self,
        record: OwnershipRecord,
        context: Dict[str, Any]
    ) -> bool:
        """Model-owned failure: downgrade/rollback."""
        # Apply confidence decay
        # Quarantine affected skills
        # Optional model rollback
        from aria.core.learning import get_learning_manager
        learning = get_learning_manager()
        await learning.decay_confidence(
            skill_id=context.get("skill_id"),
            reason="model_failure"
        )
        return True
    
    async def _retry_execution(
        self,
        record: OwnershipRecord,
        context: Dict[str, Any]
    ) -> bool:
        """Execution-owned failure: retry with fallback."""
        # Bounded retry
        # Fallback strategy
        # Partial success reporting
        max_retries = context.get("max_retries", 3)
        for attempt in range(max_retries):
            # Attempt retry
            success = await self._execute_with_fallback(context)
            if success:
                return True
        return False
    
    async def _resume_infrastructure(
        self,
        record: OwnershipRecord,
        context: Dict[str, Any]
    ) -> bool:
        """Infrastructure-owned failure: resume on recovery."""
        # Suspend tasks
        # Preserve state
        # Resume when infrastructure recovers
        from aria.core.resilience import get_resilience_manager
        resilience = get_resilience_manager()
        await resilience.suspend_tasks(context.get("task_id"))
        return True  # Will resume when ready
    
    async def _execute_with_fallback(self, context: Dict[str, Any]) -> bool:
        """Execute with fallback strategy."""
        # Implementation depends on specific execution context
        return False


def get_recovery_handler() -> RecoveryHandler:
    """Get singleton recovery handler."""
    return RecoveryHandler()
```

---

## گام ۴: User Messaging

### توضیحات

پیاده‌سازی سیستم messaging که پیام‌های user-facing را بر اساس ownership تولید می‌کند.

### پرامپت Codex

```
Create User Messaging in src/aria/core/failure_ownership/messaging.py:

```python
# src/aria/core/failure_ownership/messaging.py
"""
User-Facing Failure Messages.

Generates understandable, non-technical, non-defensive messages.
"""

from typing import Dict, Any
from aria.core.failure_ownership.schema import OwnershipLayer, OWNERSHIP_MATRIX


class FailureMessenger:
    """Generates user-facing failure messages."""
    
    def __init__(self):
        self.matrix = OWNERSHIP_MATRIX
    
    def generate_message(
        self,
        owner: OwnershipLayer,
        failure_context: Dict[str, Any]
    ) -> str:
        """
        Generate user-facing message based on owner.
        
        Rules:
        - Understandable (no technical jargon)
        - Non-technical (no stack traces)
        - Non-defensive (no blame shifting)
        - References owner, not internal stack
        """
        template = self.matrix[owner].user_message_template
        
        # Extract user-friendly details
        details = failure_context.get("user_friendly_details", 
                                     failure_context.get("message", ""))
        reason = failure_context.get("user_friendly_reason", 
                                    failure_context.get("reason", ""))
        
        # Format message
        message = template.format(details=details, reason=reason)
        
        # Ensure message is non-technical
        message = self._sanitize_message(message)
        
        return message
    
    def _sanitize_message(self, message: str) -> str:
        """Remove technical terms from message."""
        # Replace technical terms with user-friendly equivalents
        replacements = {
            "LLM": "ARIA",
            "model": "ARIA",
            "API": "system",
            "endpoint": "service",
            "exception": "issue",
            "error": "issue",
            "stack trace": "details",
        }
        
        for tech_term, friendly_term in replacements.items():
            message = message.replace(tech_term, friendly_term)
        
        return message


def get_failure_messenger() -> FailureMessenger:
    """Get singleton failure messenger."""
    return FailureMessenger()
```

---

## گام ۵: Integration با Failure Taxonomy

### توضیحات

یکپارچه‌سازی Failure Ownership با Phase 19 (Failure Taxonomy) برای استفاده از classification موجود.

### پرامپت Codex

```
Integrate Failure Ownership with Failure Taxonomy in src/aria/core/failure_ownership/ownership.py:

```python
# src/aria/core/failure_ownership/ownership.py
"""
Main Failure Ownership Module.

Integrates with Failure Taxonomy (Phase 19) to assign ownership.
"""

from typing import Optional, Dict, Any
from aria.core.failure_taxonomy import (
    FailureClassifier,
    FailureRecord,
    get_failure_classifier
)
from aria.core.failure_ownership.resolver import OwnershipResolver
from aria.core.failure_ownership.recovery import RecoveryHandler
from aria.core.failure_ownership.messaging import FailureMessenger
from aria.core.failure_ownership.schema import OwnershipRecord


class FailureOwnershipManager:
    """Main manager for failure ownership."""
    
    def __init__(
        self,
        classifier: Optional[FailureClassifier] = None,
        resolver: Optional[OwnershipResolver] = None,
        recovery_handler: Optional[RecoveryHandler] = None,
        messenger: Optional[FailureMessenger] = None
    ):
        self.classifier = classifier or get_failure_classifier()
        self.resolver = resolver or OwnershipResolver()
        self.recovery_handler = recovery_handler or RecoveryHandler()
        self.messenger = messenger or FailureMessenger()
    
    async def process_failure(
        self,
        failure_event: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> OwnershipRecord:
        """
        Process a failure event and assign ownership.
        
        Args:
            failure_event: Raw failure event
            context: Additional context
            
        Returns:
            OwnershipRecord with assigned owner and recovery plan
        """
        context = context or {}
        
        # Classify failure using Taxonomy (Phase 19)
        failure_record = await self.classifier.classify(failure_event)
        
        # Resolve ownership
        ownership_record = self.resolver.resolve_ownership(
            failure_record,
            context
        )
        
        # Generate user message
        user_message = self.messenger.generate_message(
            ownership_record.owner,
            ownership_record.failure_context
        )
        ownership_record.user_message = user_message
        
        # Attempt recovery
        ownership_record = await self.recovery_handler.attempt_recovery(
            ownership_record,
            context
        )
        
        # Log ownership record
        await self._log_ownership(ownership_record)
        
        return ownership_record
    
    async def _log_ownership(self, record: OwnershipRecord):
        """Log ownership record for audit."""
        # Store in audit log
        # This enables postmortems, trust analysis, learning eligibility
        from aria.core.observability import get_audit_logger
        logger = get_audit_logger()
        await logger.log_ownership(record)


def get_failure_ownership_manager() -> FailureOwnershipManager:
    """Get singleton failure ownership manager."""
    return FailureOwnershipManager()
```

---

## گام ۶: Audit & Traceability

### توضیحات

پیاده‌سازی سیستم audit برای traceability کامل ownership records.

### پرامپت Codex

```
Add audit logging to src/aria/core/observability/audit.py:

```python
# Add to existing audit.py

from aria.core.failure_ownership.schema import OwnershipRecord

class AuditLogger:
    # ... existing code ...
    
    async def log_ownership(self, record: OwnershipRecord):
        """Log ownership record for audit trail."""
        audit_entry = {
            "type": "failure_ownership",
            "failure_id": record.failure_id,
            "owner": record.owner.value,
            "timestamp": record.timestamp.isoformat(),
            "task_id": record.task_id,
            "recovery_attempted": record.recovery_attempted,
            "recovery_successful": record.recovery_successful,
            "final_state": record.final_state,
        }
        await self.log(audit_entry)
```

---

## گام ۷: Configuration

### توضیحات

افزودن تنظیمات برای Ownership Model.

### پرامپت Codex

```
Create configuration file config/failure_ownership.yaml:

```yaml
# config/failure_ownership.yaml
failure_ownership:
  # Enable ownership resolution
  enabled: true
  
  # Auto-recovery settings
  auto_recovery:
    enabled: true
    max_retries: 3
    
  # User messaging
  messaging:
    sanitize_technical_terms: true
    include_owner_in_message: true
    
  # Audit
  audit:
    log_all_ownership: true
    retention_days: 90
```

---

## چک‌لیست تکمیل فاز

- [ ] Schema کامل برای Ownership Layers و Ownership Records
- [ ] Ownership Resolver با logic صحیح
- [ ] Recovery Handler برای همه strategies
- [ ] User Messaging با sanitization
- [ ] Integration با Failure Taxonomy
- [ ] Audit logging برای traceability
- [ ] Configuration file
- [ ] Unit tests برای resolver و recovery
- [ ] Integration tests برای end-to-end flow

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 21 | Phase 19 (Failure Taxonomy) | Phase 22 (Knowledge Decay) |
| | Phase 20 (Teacher Feedback) | |

---

## ➡️ فاز بعدی

[Phase 22: Knowledge Decay & Forgetting →](phase-22-knowledge-decay-forgetting.md)
