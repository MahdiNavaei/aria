---
title: "Phase 17: Why NOT? Inspector — توضیح ساخت‌یافته عدم اجرا"
version: v1
date: "2026-02-05"
status: pending
priority: critical
depends_on: ["phase-16"]
enables: ["phase-18", "phase-19"]
is_new: true
---

# فاز ۱۷: Why NOT? Inspector 🆕

## 🎯 هدف فاز

پیاده‌سازی **"Why NOT?" Inspector** — سیستمی که:
- **توضیح ساخت‌یافته** می‌دهد چرا یک action انجام نشد
- **بدون LLM** کار می‌کند (deterministic)
- **قابل audit** است (هر توضیح مستند است)
- **به UI** قابل نمایش است (برای debug و transparency)

## 🧠 مفهوم کلیدی

### مشکل فعلی

وقتی ARIA کاری انجام نمی‌دهد، نمی‌دانیم چرا:

```
User: "چرا apply نکردی؟"
ARIA (فعلی): "... نمی‌دانم 🤷"
```

### راه‌حل: Why NOT? Inspector

```
User: "چرا apply نکردی؟"
ARIA (با Why NOT?):
  "Apply نشد به دلایل زیر:
   1. Trust Level = LOW → Submit blocked
   2. UIRef 'apply_button' confidence < 0.3
   3. Safety policy 'no_auto_submit' active"
```

## 📐 معماری

```
┌─────────────────────────────────────────────────────────────────┐
│                      Why NOT? Inspector                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  Inputs:                                                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │   ETAC      │  │   Trust     │  │   Safety    │              │
│  │  Records    │  │  Envelope   │  │   Gate      │              │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘              │
│         │                │                │                      │
│         └────────────────┼────────────────┘                      │
│                          ▼                                        │
│         ┌─────────────────────────────────────┐                  │
│         │         Reason Aggregator            │                  │
│         │    (Collects all "NOT" reasons)      │                  │
│         └─────────────────┬───────────────────┘                  │
│                           │                                       │
│                           ▼                                       │
│         ┌─────────────────────────────────────┐                  │
│         │         Reason Formatter             │                  │
│         │    (Human-readable, structured)      │                  │
│         └─────────────────┬───────────────────┘                  │
│                           │                                       │
│                           ▼                                       │
│  Output:                                                          │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │  WhyNotResponse                                          │    │
│  │  • action: "job.apply"                                   │    │
│  │  • status: "NOT_EXECUTED"                                │    │
│  │  • reasons: [                                            │    │
│  │      {type: "TRUST", message: "Trust LOW..."},          │    │
│  │      {type: "UIREF", message: "Button not found..."},   │    │
│  │      {type: "SAFETY", message: "Policy blocked..."}     │    │
│  │    ]                                                     │    │
│  │  • suggestions: ["Increase trust", "Add UIRef"]         │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

## 📋 پیش‌نیازها

```bash
# ✅ فاز ۱۶ (ETAC) تکمیل شده باشد
python -c "from aria.routing import get_router; print('ETAC OK')"
python -c "from aria.routing.records import get_record_store; print('Records OK')"
```

---

## گام ۱: Why NOT Response Schema

### پرامپت Codex

```
Create Why NOT? Inspector in src/aria/inspector/:

```python
# src/aria/inspector/__init__.py
"""
Why NOT? Inspector for ARIA.

Provides structured explanations for why actions were not executed.
"""

from .inspector import WhyNotInspector, get_inspector
from .response import WhyNotResponse, NotReason, ReasonType, Suggestion

__all__ = [
    "WhyNotInspector",
    "get_inspector",
    "WhyNotResponse",
    "NotReason",
    "ReasonType",
    "Suggestion",
]
```

```python
# src/aria/inspector/response.py
"""
Why NOT? Response Schema.

Structured responses explaining why actions were not executed.
"""

from enum import Enum
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field
from uuid import uuid4


class ReasonType(str, Enum):
    """Categories of reasons for not executing."""
    TRUST = "trust"               # Trust level constraint
    SAFETY = "safety"             # Safety policy blocked
    UIREF = "uiref"               # UI element not found/uncertain
    PRECONDITION = "precondition" # Precondition not met
    TIMEOUT = "timeout"           # Operation timed out
    RESOURCE = "resource"         # Resource not available
    POLICY = "policy"             # Policy blocked
    SKILL = "skill"               # Skill not available/aging
    ENVIRONMENT = "environment"   # Environment state issue
    USER = "user"                 # User cancelled/paused
    SYSTEM = "system"             # System error
    UNKNOWN = "unknown"           # Unknown reason


class Severity(str, Enum):
    """Severity of the reason."""
    INFO = "info"           # Informational
    WARNING = "warning"     # Could be a problem
    ERROR = "error"         # Definite problem
    CRITICAL = "critical"   # Blocks all progress


class NotReason(BaseModel):
    """
    A single reason why something was not executed.
    
    Designed to be:
    - Machine-readable (for automation)
    - Human-readable (for debugging)
    - Actionable (includes suggestions)
    """
    # Classification
    reason_type: ReasonType
    severity: Severity = Severity.WARNING
    
    # Message
    message: str  # Human-readable explanation
    code: str | None = None  # Machine-readable code (e.g., "TRUST_LOW")
    
    # Context
    component: str  # Which component raised this (etac, trust, safety, etc.)
    details: dict[str, Any] = Field(default_factory=dict)
    
    # Trace
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    def __str__(self) -> str:
        return f"[{self.reason_type.value}] {self.message}"


class Suggestion(BaseModel):
    """
    Actionable suggestion for resolving the "NOT" reason.
    """
    action: str  # What to do (e.g., "increase_trust", "add_uiref")
    description: str  # Human-readable description
    priority: int = 1  # 1 = highest priority
    auto_applicable: bool = False  # Can be applied automatically


class WhyNotResponse(BaseModel):
    """
    Complete response from Why NOT? Inspector.
    
    This is the primary output that can be:
    - Displayed to user
    - Logged for debugging
    - Used for automated recovery
    """
    # Identity
    response_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Query context
    action: str  # Action that was not executed
    intent_id: str | None = None
    trace_id: str | None = None
    step_id: str | None = None
    
    # Status
    status: str  # "NOT_EXECUTED", "PARTIALLY_EXECUTED", "BLOCKED"
    
    # Reasons (ordered by severity, then time)
    reasons: list[NotReason] = Field(default_factory=list)
    
    # Suggestions (ordered by priority)
    suggestions: list[Suggestion] = Field(default_factory=list)
    
    # Summary
    primary_reason: NotReason | None = None
    summary: str | None = None
    
    def add_reason(self, reason: NotReason) -> None:
        """Add a reason and update primary if more severe."""
        self.reasons.append(reason)
        
        # Update primary reason (highest severity)
        if self.primary_reason is None:
            self.primary_reason = reason
        elif self._severity_order(reason.severity) > self._severity_order(self.primary_reason.severity):
            self.primary_reason = reason
    
    def add_suggestion(self, suggestion: Suggestion) -> None:
        """Add a suggestion."""
        self.suggestions.append(suggestion)
        self.suggestions.sort(key=lambda s: s.priority)
    
    def _severity_order(self, severity: Severity) -> int:
        """Get numeric order for severity."""
        return {
            Severity.INFO: 0,
            Severity.WARNING: 1,
            Severity.ERROR: 2,
            Severity.CRITICAL: 3,
        }.get(severity, 0)
    
    def generate_summary(self) -> str:
        """Generate human-readable summary."""
        if not self.reasons:
            return f"Action '{self.action}' was not executed (no specific reasons recorded)"
        
        reason_count = len(self.reasons)
        primary = self.primary_reason
        
        if reason_count == 1:
            self.summary = f"Action '{self.action}' was not executed: {primary.message}"
        else:
            self.summary = f"Action '{self.action}' was not executed due to {reason_count} reasons. Primary: {primary.message}"
        
        return self.summary
    
    def to_display_dict(self) -> dict[str, Any]:
        """Convert to UI-friendly format."""
        return {
            "action": self.action,
            "status": self.status,
            "summary": self.summary or self.generate_summary(),
            "reason_count": len(self.reasons),
            "primary_reason": {
                "type": self.primary_reason.reason_type.value,
                "message": self.primary_reason.message,
                "severity": self.primary_reason.severity.value,
            } if self.primary_reason else None,
            "all_reasons": [
                {
                    "type": r.reason_type.value,
                    "message": r.message,
                    "severity": r.severity.value,
                    "component": r.component,
                }
                for r in self.reasons
            ],
            "suggestions": [
                {
                    "action": s.action,
                    "description": s.description,
                    "auto_applicable": s.auto_applicable,
                }
                for s in self.suggestions
            ],
        }
```
```

---

## گام ۲: Why NOT Inspector Core

### پرامپت Codex

```
Create inspector core in src/aria/inspector/inspector.py:

```python
"""
Why NOT? Inspector Core.

Aggregates reasons from all sources and generates explanations.
"""

from datetime import datetime
from typing import Any

from aria.utils.logging import get_logger
from aria.routing.records import get_record_store, ToolActivationRecord
from aria.core.trust import get_trust_envelope, TrustLevel
from .response import (
    WhyNotResponse,
    NotReason,
    ReasonType,
    Severity,
    Suggestion,
)

logger = get_logger(__name__)


class WhyNotInspector:
    """
    Why NOT? Inspector.
    
    Answers the question: "Why was this action not executed?"
    
    Sources:
    1. ETAC Records (tool routing decisions)
    2. Trust Envelope (trust constraints)
    3. Safety Gate (safety policies)
    4. Execution History (failures)
    """
    
    def __init__(self):
        self._record_store = get_record_store()
        self._trust_envelope = get_trust_envelope()
    
    async def inspect(
        self,
        action: str,
        trace_id: str | None = None,
        step_id: str | None = None,
        intent_id: str | None = None,
    ) -> WhyNotResponse:
        """
        Inspect why an action was not executed.
        
        Args:
            action: The action/capability that wasn't executed
            trace_id: Trace ID for context
            step_id: Step ID if applicable
            intent_id: Intent ID if applicable
        
        Returns:
            WhyNotResponse with all reasons and suggestions
        """
        response = WhyNotResponse(
            action=action,
            trace_id=trace_id,
            step_id=step_id,
            intent_id=intent_id,
            status="NOT_EXECUTED",
        )
        
        # Collect reasons from all sources
        await self._collect_etac_reasons(response, action, trace_id, intent_id)
        await self._collect_trust_reasons(response, action)
        await self._collect_safety_reasons(response, action)
        await self._collect_skill_reasons(response, action)
        
        # Generate suggestions based on reasons
        self._generate_suggestions(response)
        
        # Generate summary
        response.generate_summary()
        
        logger.info(
            "Why NOT? inspection complete",
            action=action,
            reason_count=len(response.reasons),
            primary_reason=response.primary_reason.reason_type.value if response.primary_reason else None,
        )
        
        return response
    
    async def _collect_etac_reasons(
        self,
        response: WhyNotResponse,
        action: str,
        trace_id: str | None,
        intent_id: str | None,
    ) -> None:
        """Collect reasons from ETAC routing records."""
        # Find relevant records
        records = []
        
        if trace_id:
            records = self._record_store.get_for_trace(trace_id)
        
        # Look for rejections related to this action
        for record in records:
            # Check if this action's tool was rejected
            tool = self._action_to_tool(action)
            
            if tool and tool in record.rejections:
                for rejection in record.rejections[tool]:
                    reason = NotReason(
                        reason_type=self._map_constraint_to_reason_type(rejection.get("constraint_type", "")),
                        severity=Severity.WARNING,
                        message=rejection.get("message", "Tool was rejected by ETAC"),
                        code=f"ETAC_{rejection.get('constraint_type', 'UNKNOWN')}",
                        component="etac",
                        details=rejection.get("details", {}),
                    )
                    response.add_reason(reason)
    
    async def _collect_trust_reasons(
        self,
        response: WhyNotResponse,
        action: str,
    ) -> None:
        """Collect reasons from Trust Envelope."""
        trust_level = self._trust_envelope.level
        constraints = self._trust_envelope.get_constraints()
        
        # Check if action is blocked by trust level
        if constraints.is_capability_blocked(action):
            reason = NotReason(
                reason_type=ReasonType.TRUST,
                severity=Severity.ERROR,
                message=f"Action '{action}' blocked at trust level {trust_level.value}",
                code=f"TRUST_{trust_level.value.upper()}_BLOCKED",
                component="trust_envelope",
                details={
                    "trust_level": trust_level.value,
                    "blocked_capabilities": constraints.blocked_capabilities,
                },
            )
            response.add_reason(reason)
        
        # Check if action requires human confirmation
        if constraints.should_ask_human(action):
            reason = NotReason(
                reason_type=ReasonType.TRUST,
                severity=Severity.WARNING,
                message=f"Action '{action}' requires human confirmation at trust level {trust_level.value}",
                code="TRUST_REQUIRES_HUMAN",
                component="trust_envelope",
                details={"trust_level": trust_level.value},
            )
            response.add_reason(reason)
    
    async def _collect_safety_reasons(
        self,
        response: WhyNotResponse,
        action: str,
    ) -> None:
        """Collect reasons from Safety Gate."""
        try:
            from aria.core.safety import get_safety_gate
            
            safety_gate = get_safety_gate()
            
            # Check if action is blocked
            # (Safety gate should have recent decisions logged)
            # For now, check if action matches known blocked patterns
            
            blocked_patterns = [
                ("payment.", "SAFETY_NO_PAYMENT"),
                ("account.delete", "SAFETY_NO_DELETE"),
                (".destructive", "SAFETY_NO_DESTRUCTIVE"),
            ]
            
            for pattern, code in blocked_patterns:
                if pattern in action:
                    reason = NotReason(
                        reason_type=ReasonType.SAFETY,
                        severity=Severity.ERROR,
                        message=f"Action '{action}' blocked by safety policy",
                        code=code,
                        component="safety_gate",
                        details={"pattern": pattern},
                    )
                    response.add_reason(reason)
                    
        except ImportError:
            pass
    
    async def _collect_skill_reasons(
        self,
        response: WhyNotResponse,
        action: str,
    ) -> None:
        """Collect reasons from skill availability."""
        try:
            from aria.core.artifacts import get_artifact_store
            from aria.core.artifacts.store import ArtifactStatus
            
            # Check if there's a skill for this action
            # and if it's in a usable state
            
            # This would query the artifact store for relevant skills
            # For now, simplified check
            
        except ImportError:
            pass
    
    def _generate_suggestions(self, response: WhyNotResponse) -> None:
        """Generate actionable suggestions based on reasons."""
        for reason in response.reasons:
            suggestions = self._get_suggestions_for_reason(reason)
            for suggestion in suggestions:
                response.add_suggestion(suggestion)
    
    def _get_suggestions_for_reason(self, reason: NotReason) -> list[Suggestion]:
        """Get suggestions for a specific reason."""
        suggestions = []
        
        if reason.reason_type == ReasonType.TRUST:
            if "LOW" in str(reason.code):
                suggestions.append(Suggestion(
                    action="wait_for_trust_recovery",
                    description="Wait for trust level to recover through successful operations",
                    priority=2,
                ))
                suggestions.append(Suggestion(
                    action="manual_trust_boost",
                    description="Manually confirm trust through successful human oversight",
                    priority=1,
                ))
            elif "REQUIRES_HUMAN" in str(reason.code):
                suggestions.append(Suggestion(
                    action="request_human_confirmation",
                    description="Request human confirmation for this action",
                    priority=1,
                    auto_applicable=True,
                ))
        
        elif reason.reason_type == ReasonType.UIREF:
            suggestions.append(Suggestion(
                action="refresh_observation",
                description="Take a fresh screenshot and re-analyze the UI",
                priority=1,
                auto_applicable=True,
            ))
            suggestions.append(Suggestion(
                action="add_alternative_locator",
                description="Add alternative locator strategies for the element",
                priority=2,
            ))
        
        elif reason.reason_type == ReasonType.PRECONDITION:
            suggestions.append(Suggestion(
                action="check_prerequisites",
                description="Verify all prerequisites are met before retrying",
                priority=1,
            ))
        
        elif reason.reason_type == ReasonType.SAFETY:
            suggestions.append(Suggestion(
                action="review_safety_policy",
                description="Review and potentially adjust safety policies",
                priority=1,
            ))
        
        return suggestions
    
    def _action_to_tool(self, action: str) -> str | None:
        """Map action to tool name."""
        if action.startswith("eye."):
            return "eye"
        elif action.startswith("hand.") or action.startswith("web.") or action.startswith("desktop."):
            return "hand"
        elif action.startswith("coder."):
            return "coder"
        elif action.startswith("memory."):
            return "memory"
        return None
    
    def _map_constraint_to_reason_type(self, constraint_type: str) -> ReasonType:
        """Map ETAC constraint type to reason type."""
        mapping = {
            "TRUST_LEVEL": ReasonType.TRUST,
            "PRECONDITION": ReasonType.PRECONDITION,
            "UI_UNKNOWN": ReasonType.UIREF,
            "SAFETY": ReasonType.SAFETY,
        }
        return mapping.get(constraint_type, ReasonType.UNKNOWN)
    
    async def inspect_trace(self, trace_id: str) -> list[WhyNotResponse]:
        """
        Inspect all "NOT" events in a trace.
        
        Returns list of WhyNotResponse for each blocked action.
        """
        responses = []
        records = self._record_store.get_for_trace(trace_id)
        
        for record in records:
            if not record.selected_tool:
                # This was a routing that didn't select any tool
                response = await self.inspect(
                    action=record.intent_goal,
                    trace_id=trace_id,
                    intent_id=record.intent_id,
                )
                responses.append(response)
        
        return responses


# Singleton
_inspector: WhyNotInspector | None = None


def get_inspector() -> WhyNotInspector:
    """Get the Why NOT? inspector."""
    global _inspector
    if _inspector is None:
        _inspector = WhyNotInspector()
    return _inspector
```
```

---

## گام ۳: API Endpoint

### پرامپت Codex

```
Create API endpoint for Why NOT? in src/aria/api/routes/inspector.py:

```python
"""
Why NOT? Inspector API.
"""

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from aria.inspector import get_inspector

router = APIRouter()


@router.get("/why-not/{action}")
async def why_not_action(
    action: str,
    trace_id: str | None = Query(None),
    step_id: str | None = Query(None),
):
    """
    Explain why an action was not executed.
    
    Args:
        action: The action/capability to inspect
        trace_id: Optional trace ID for context
        step_id: Optional step ID
    
    Returns:
        WhyNotResponse with reasons and suggestions
    """
    inspector = get_inspector()
    
    response = await inspector.inspect(
        action=action,
        trace_id=trace_id,
        step_id=step_id,
    )
    
    return response.to_display_dict()


@router.get("/why-not/trace/{trace_id}")
async def why_not_trace(trace_id: str):
    """
    Get all "NOT" explanations for a trace.
    
    Returns list of WhyNotResponse for each blocked action.
    """
    inspector = get_inspector()
    
    responses = await inspector.inspect_trace(trace_id)
    
    return {
        "trace_id": trace_id,
        "blocked_actions": len(responses),
        "explanations": [r.to_display_dict() for r in responses],
    }
```
```

---

## ✅ چک‌لیست تکمیل فاز ۱۷

- [ ] WhyNotResponse schema با reasons و suggestions
- [ ] NotReason با ReasonType و Severity
- [ ] Suggestion برای actionable recommendations
- [ ] WhyNotInspector جمع‌آوری reasons از همه sources
- [ ] Integration با ETAC records
- [ ] Integration با Trust Envelope
- [ ] Integration با Safety Gate
- [ ] Suggestion generation بر اساس reason type
- [ ] API endpoint `/why-not/{action}` کار می‌کند
- [ ] API endpoint `/why-not/trace/{trace_id}` کار می‌کند
- [ ] تست‌ها پاس می‌شوند

---

## 📎 خروجی‌های فاز

```
src/aria/inspector/
├── __init__.py
├── response.py           # WhyNotResponse, NotReason, Suggestion
└── inspector.py          # WhyNotInspector core

src/aria/api/routes/
└── inspector.py          # API endpoints
```

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 17 | Phase 16 (ETAC Records) | Phase 18 (Replay) |
| | | Phase 19 (Failure Taxonomy) |

---

## ➡️ فاز بعدی

[Phase 18: Deterministic Replay](phase-18-deterministic-replay.md) 🆕
