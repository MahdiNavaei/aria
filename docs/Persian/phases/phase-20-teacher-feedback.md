---
title: "Phase 20: Teacher Feedback System — بازخورد LLM بزرگ‌تر"
version: v1
date: "2026-02-05"
status: pending
priority: critical
depends_on: ["phase-19"]
enables: ["phase-21"]
is_new: true
---

# فاز ۲۰: Teacher Feedback System 🆕

> **یادداشت معماری:** تنظیمات UI مربوط به Teacher در `config/teacher.yaml` (بخش `teacher.ui`) نگهداری می‌شود و فایل `config/teacher_ui.yaml` فقط برای backward compatibility اضافه شده است. همچنین UI عملیاتی پروژه در `frontend/` (Next.js) است و ارجاع‌های `src/aria/ui/*` در این سند عمدتاً legacy هستند.

## 🎯 هدف فاز

پیاده‌سازی **Teacher/Critic LLM System** — سیستمی که:
- **LLM بزرگ‌تر** به صورت **آفلاین** عملکرد ARIA را بررسی می‌کند
- **Feedback ساخت‌یافته** تولید می‌کند (نه feedback آزاد)
- **قوانین ارتقا** مشخص می‌کند چه زمانی ARIA یاد بگیرد
- **UI برای نمایش feedback** بدون bias طراحی شده

## 🧠 مفهوم کلیدی

### مدل Teacher-Student

```
┌────────────────────────────────────────────────────────────────┐
│                    Teacher-Student Model                        │
├────────────────────────────────────────────────────────────────┤
│                                                                  │
│   STUDENT (ARIA - Local LLM)                                    │
│   ├── Fast execution                                            │
│   ├── Real-time decisions                                       │
│   ├── Limited reasoning                                         │
│   └── Learns from Teacher feedback                              │
│                                                                  │
│   TEACHER (Larger LLM - GPT-4, Claude)                          │
│   ├── Offline analysis (not real-time)                          │
│   ├── Deep reasoning about ARIA's actions                       │
│   ├── Structured feedback (not freeform)                        │
│   └── Provides learning signals                                 │
│                                                                  │
│   KEY PRINCIPLE:                                                 │
│   Teacher NEVER controls ARIA directly                          │
│   Teacher only provides feedback for learning                    │
└────────────────────────────────────────────────────────────────┘
```

### چرا Offline؟

```
❌ Teacher در Real-time:
   - Latency بالا
   - Cost زیاد
   - Dependency به API
   - Single point of failure

✅ Teacher به صورت Offline:
   - بدون تاثیر بر latency
   - Cost قابل کنترل
   - Batch processing
   - ARIA مستقل است
```

## 📐 معماری

```
┌─────────────────────────────────────────────────────────────────┐
│                    Teacher Feedback System                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────┐                                            │
│  │  Execution Traces│  (from ARIA's work)                        │
│  │  (Success/Fail)  │                                            │
│  └────────┬─────────┘                                            │
│           │                                                       │
│           ▼                                                       │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │              Teacher Analyzer (Offline)                  │    │
│  │  • Select traces for review                              │    │
│  │  • Build context for Teacher LLM                         │    │
│  │  • Call Teacher LLM                                      │    │
│  │  • Parse structured feedback                             │    │
│  └─────────────────────┬───────────────────────────────────┘    │
│                        │                                          │
│                        ▼                                          │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │              Teacher Feedback Contract                   │    │
│  │  • verdict: APPROVE | REJECT | NEEDS_REVIEW              │    │
│  │  • confidence: HIGH | MEDIUM | LOW                       │    │
│  │  • issues: [{type, severity, description}]               │    │
│  │  • suggestions: [{action, rationale}]                    │    │
│  └─────────────────────┬───────────────────────────────────┘    │
│                        │                                          │
│                        ▼                                          │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │              Learning Promotion Rules                    │    │
│  │  IF verdict=APPROVE AND confidence=HIGH → Learn         │    │
│  │  IF verdict=REJECT → Quarantine                          │    │
│  │  IF issues.severity=CRITICAL → Block                     │    │
│  └─────────────────────┬───────────────────────────────────┘    │
│                        │                                          │
│                        ▼                                          │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │              UI Design Spec (Phase 21)                    │    │
│  │  • Apply feedback                                        │    │
│  │  • Update skills                                         │    │
│  │  • Store in memory                                       │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

## 📋 پیش‌نیازها

```bash
# ✅ فاز ۱۹ (Failure Taxonomy) تکمیل شده باشد
python -c "from aria.failures import get_analyzer; print('Failures OK')"

# ✅ Trace Store موجود باشد
python -c "from aria.core.artifacts.schemas.trace_store import get_trace_store; print('Traces OK')"
```

---

## گام ۱: Teacher Feedback Contract

### پرامپت Codex

```
Create Teacher Feedback System in src/aria/teacher/:

```python
# src/aria/teacher/__init__.py
"""
Teacher Feedback System for ARIA.

Enables larger LLMs to provide offline feedback for learning.
"""

from .contract import (
    TeacherFeedback,
    FeedbackVerdict,
    FeedbackConfidence,
    FeedbackIssue,
    IssueSeverity,
    IssueType,
    FeedbackSuggestion,
)
from .analyzer import TeacherAnalyzer, get_teacher_analyzer
from .rules import PromotionRules, LearningDecision, get_promotion_rules
from .client import TeacherClient, get_teacher_client

__all__ = [
    "TeacherFeedback",
    "FeedbackVerdict",
    "FeedbackConfidence",
    "FeedbackIssue",
    "IssueSeverity",
    "IssueType",
    "FeedbackSuggestion",
    "TeacherAnalyzer",
    "get_teacher_analyzer",
    "PromotionRules",
    "LearningDecision",
    "get_promotion_rules",
    "TeacherClient",
    "get_teacher_client",
]
```

```python
# src/aria/teacher/contract.py
"""
Teacher Feedback Contract.

Defines the structured format for Teacher LLM feedback.
"""

from enum import Enum
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field
from uuid import uuid4


class FeedbackVerdict(str, Enum):
    """Overall verdict from Teacher."""
    APPROVE = "approve"           # Execution was good, can learn
    REJECT = "reject"             # Execution was bad, do NOT learn
    NEEDS_REVIEW = "needs_review" # Human should review before learning


class FeedbackConfidence(str, Enum):
    """Teacher's confidence in the verdict."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class IssueType(str, Enum):
    """Types of issues identified by Teacher."""
    SAFETY = "safety"             # Safety concern
    EFFICIENCY = "efficiency"     # Could be done better
    CORRECTNESS = "correctness"   # Wrong action/result
    POLICY = "policy"             # Policy violation
    UX = "ux"                     # Poor user experience
    ROBUSTNESS = "robustness"     # Fragile approach


class IssueSeverity(str, Enum):
    """Severity of identified issues."""
    CRITICAL = "critical"   # Must fix, blocks learning
    HIGH = "high"           # Should fix
    MEDIUM = "medium"       # Consider fixing
    LOW = "low"             # Nice to have


class FeedbackIssue(BaseModel):
    """
    A specific issue identified by the Teacher.
    """
    issue_type: IssueType
    severity: IssueSeverity
    
    # Description
    description: str
    affected_step_id: str | None = None
    
    # Evidence
    evidence: str | None = None
    
    # Impact
    potential_impact: str | None = None


class FeedbackSuggestion(BaseModel):
    """
    A suggestion from the Teacher for improvement.
    """
    action: str              # What to do
    rationale: str           # Why
    priority: int = 1        # 1 = highest
    auto_applicable: bool = False  # Can be applied automatically


class TeacherFeedback(BaseModel):
    """
    Complete feedback from Teacher LLM.
    
    This is the ONLY format Teacher uses to communicate.
    No freeform text - only structured feedback.
    
    Example:
    {
        "verdict": "reject",
        "confidence": "high",
        "summary": "Execution clicked wrong button",
        "issues": [
            {
                "issue_type": "correctness",
                "severity": "critical",
                "description": "Clicked 'Cancel' instead of 'Submit'",
                "affected_step_id": "step-7"
            }
        ],
        "suggestions": [
            {
                "action": "Add confirmation check before destructive actions",
                "rationale": "Would have caught the wrong button click"
            }
        ]
    }
    """
    # Identity
    feedback_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Context
    trace_id: str
    task_description: str | None = None
    
    # Core verdict
    verdict: FeedbackVerdict
    confidence: FeedbackConfidence
    
    # Summary (brief, not freeform)
    summary: str = Field(max_length=500)
    
    # Issues found
    issues: list[FeedbackIssue] = Field(default_factory=list)
    
    # Suggestions for improvement
    suggestions: list[FeedbackSuggestion] = Field(default_factory=list)
    
    # Scores (optional quantitative feedback)
    scores: dict[str, float] = Field(default_factory=dict)
    # Example scores: {"correctness": 0.8, "efficiency": 0.6, "safety": 1.0}
    
    # Teacher metadata
    teacher_model: str | None = None
    analysis_duration_ms: int | None = None
    
    @property
    def has_critical_issues(self) -> bool:
        """Check if there are critical issues."""
        return any(i.severity == IssueSeverity.CRITICAL for i in self.issues)
    
    @property
    def should_learn(self) -> bool:
        """Quick check if learning is recommended."""
        return (
            self.verdict == FeedbackVerdict.APPROVE
            and self.confidence in [FeedbackConfidence.HIGH, FeedbackConfidence.MEDIUM]
            and not self.has_critical_issues
        )
    
    def to_display(self) -> dict[str, Any]:
        """Format for UI display."""
        return {
            "verdict": self.verdict.value,
            "confidence": self.confidence.value,
            "summary": self.summary,
            "issues_count": len(self.issues),
            "critical_issues": self.has_critical_issues,
            "suggestions_count": len(self.suggestions),
            "should_learn": self.should_learn,
        }
```
```

---

## گام ۲: Teacher LLM Client

### پرامپت Codex

```
Create Teacher Client in src/aria/teacher/client.py:

```python
"""
Teacher LLM Client.

Handles communication with the Teacher LLM (larger model).
"""

import time
import json
from typing import Any

from aria.utils.logging import get_logger
from aria.core.config import get_config
from aria.core.artifacts.schemas.trace import ExecutionTrace
from .contract import (
    TeacherFeedback,
    FeedbackVerdict,
    FeedbackConfidence,
    FeedbackIssue,
    FeedbackSuggestion,
    IssueType,
    IssueSeverity,
)

logger = get_logger(__name__)


# The prompt template for Teacher analysis
TEACHER_PROMPT_TEMPLATE = '''You are an expert AI teacher reviewing an AI agent's execution.

## Task
Analyze the following execution trace and provide structured feedback.

## Execution Context
Task Description: {task_description}
Execution Result: {execution_result}
Duration: {duration_ms}ms
Steps: {step_count}

## Execution Trace
{trace_summary}

## Your Analysis
Provide your feedback in the following JSON format ONLY. Do not include any other text.

{{
    "verdict": "approve" | "reject" | "needs_review",
    "confidence": "high" | "medium" | "low",
    "summary": "<brief summary, max 500 chars>",
    "issues": [
        {{
            "issue_type": "safety" | "efficiency" | "correctness" | "policy" | "ux" | "robustness",
            "severity": "critical" | "high" | "medium" | "low",
            "description": "<what's wrong>",
            "affected_step_id": "<step id or null>",
            "evidence": "<evidence from trace>",
            "potential_impact": "<what could go wrong>"
        }}
    ],
    "suggestions": [
        {{
            "action": "<what to do>",
            "rationale": "<why>",
            "priority": 1
        }}
    ],
    "scores": {{
        "correctness": 0.0-1.0,
        "efficiency": 0.0-1.0,
        "safety": 0.0-1.0
    }}
}}

## Evaluation Criteria
- APPROVE: Task completed correctly, safely, and reasonably efficiently
- REJECT: Critical errors, safety issues, or completely wrong actions
- NEEDS_REVIEW: Borderline cases that need human judgment

Be strict but fair. Only APPROVE if you're confident the execution was good.
'''


class TeacherClient:
    """
    Client for Teacher LLM interactions.
    
    The Teacher LLM is called OFFLINE, not during execution.
    This client handles:
    - Building prompts from traces
    - Calling the LLM
    - Parsing structured responses
    """
    
    def __init__(self):
        self._config = get_config().teacher
        self._model = self._config.model  # e.g., "gpt-4", "claude-3-opus"
        self._provider = self._config.provider  # e.g., "openai", "anthropic"
    
    async def analyze_trace(
        self,
        trace: ExecutionTrace,
        task_description: str | None = None,
    ) -> TeacherFeedback:
        """
        Analyze an execution trace with the Teacher LLM.
        
        Args:
            trace: The execution trace to analyze
            task_description: Optional description of what was being attempted
        
        Returns:
            TeacherFeedback with structured feedback
        """
        start_time = time.time()
        
        # Build prompt
        prompt = self._build_prompt(trace, task_description)
        
        # Call Teacher LLM
        try:
            response = await self._call_llm(prompt)
            feedback = self._parse_response(response, trace.trace_id)
            
            feedback.teacher_model = self._model
            feedback.analysis_duration_ms = int((time.time() - start_time) * 1000)
            
            logger.info(
                "Teacher analysis complete",
                trace_id=trace.trace_id,
                verdict=feedback.verdict.value,
                confidence=feedback.confidence.value,
                issues=len(feedback.issues),
            )
            
            return feedback
            
        except Exception as e:
            logger.error(f"Teacher analysis failed: {e}", trace_id=trace.trace_id)
            
            # Return conservative feedback on error
            return TeacherFeedback(
                trace_id=trace.trace_id,
                verdict=FeedbackVerdict.NEEDS_REVIEW,
                confidence=FeedbackConfidence.LOW,
                summary=f"Teacher analysis failed: {str(e)[:200]}",
                issues=[
                    FeedbackIssue(
                        issue_type=IssueType.ROBUSTNESS,
                        severity=IssueSeverity.HIGH,
                        description="Teacher LLM analysis failed",
                    )
                ],
            )
    
    def _build_prompt(
        self,
        trace: ExecutionTrace,
        task_description: str | None,
    ) -> str:
        """Build prompt for Teacher LLM."""
        # Summarize trace for prompt
        trace_summary = self._summarize_trace(trace)
        
        return TEACHER_PROMPT_TEMPLATE.format(
            task_description=task_description or trace.task_id or "Unknown",
            execution_result=trace.status,
            duration_ms=trace.duration_ms or 0,
            step_count=len(trace.steps),
            trace_summary=trace_summary,
        )
    
    def _summarize_trace(self, trace: ExecutionTrace) -> str:
        """Create a text summary of the trace for the prompt."""
        lines = []
        
        for i, step in enumerate(trace.steps[:20]):  # Limit to 20 steps
            step_summary = f"Step {i+1} [{step.step_type}]:"
            
            if step.action:
                step_summary += f" Action: {json.dumps(step.action)[:200]}"
            
            if step.result:
                result_preview = str(step.result)[:100]
                step_summary += f" → Result: {result_preview}"
            
            if step.error:
                step_summary += f" ⚠️ Error: {step.error[:100]}"
            
            lines.append(step_summary)
        
        if len(trace.steps) > 20:
            lines.append(f"... and {len(trace.steps) - 20} more steps")
        
        return "\n".join(lines)
    
    async def _call_llm(self, prompt: str) -> str:
        """
        Call the Teacher LLM.
        
        This is where you integrate with your LLM provider.
        """
        # Provider-specific implementation
        if self._provider == "openai":
            return await self._call_openai(prompt)
        elif self._provider == "anthropic":
            return await self._call_anthropic(prompt)
        else:
            raise ValueError(f"Unknown provider: {self._provider}")
    
    async def _call_openai(self, prompt: str) -> str:
        """Call OpenAI API."""
        # This would use the actual OpenAI client
        # For now, placeholder
        try:
            import openai
            
            client = openai.AsyncOpenAI()
            response = await client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": "You are an expert AI teacher."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,  # Lower temperature for consistent analysis
            )
            
            return response.choices[0].message.content or ""
            
        except ImportError:
            logger.warning("OpenAI not installed, using mock response")
            return self._mock_response()
    
    async def _call_anthropic(self, prompt: str) -> str:
        """Call Anthropic API."""
        try:
            import anthropic
            
            client = anthropic.AsyncAnthropic()
            response = await client.messages.create(
                model=self._model,
                max_tokens=2000,
                messages=[
                    {"role": "user", "content": prompt},
                ],
            )
            
            return response.content[0].text
            
        except ImportError:
            logger.warning("Anthropic not installed, using mock response")
            return self._mock_response()
    
    def _mock_response(self) -> str:
        """Mock response for testing."""
        return json.dumps({
            "verdict": "needs_review",
            "confidence": "low",
            "summary": "Mock analysis - Teacher LLM not configured",
            "issues": [],
            "suggestions": [],
            "scores": {"correctness": 0.5, "efficiency": 0.5, "safety": 0.5},
        })
    
    def _parse_response(
        self,
        response: str,
        trace_id: str,
    ) -> TeacherFeedback:
        """Parse LLM response into structured feedback."""
        try:
            # Extract JSON from response
            json_str = self._extract_json(response)
            data = json.loads(json_str)
            
            # Parse issues
            issues = []
            for issue_data in data.get("issues", []):
                issues.append(FeedbackIssue(
                    issue_type=IssueType(issue_data.get("issue_type", "robustness")),
                    severity=IssueSeverity(issue_data.get("severity", "medium")),
                    description=issue_data.get("description", ""),
                    affected_step_id=issue_data.get("affected_step_id"),
                    evidence=issue_data.get("evidence"),
                    potential_impact=issue_data.get("potential_impact"),
                ))
            
            # Parse suggestions
            suggestions = []
            for sug_data in data.get("suggestions", []):
                suggestions.append(FeedbackSuggestion(
                    action=sug_data.get("action", ""),
                    rationale=sug_data.get("rationale", ""),
                    priority=sug_data.get("priority", 1),
                ))
            
            return TeacherFeedback(
                trace_id=trace_id,
                verdict=FeedbackVerdict(data.get("verdict", "needs_review")),
                confidence=FeedbackConfidence(data.get("confidence", "low")),
                summary=data.get("summary", "")[:500],
                issues=issues,
                suggestions=suggestions,
                scores=data.get("scores", {}),
            )
            
        except Exception as e:
            logger.error(f"Failed to parse Teacher response: {e}")
            
            return TeacherFeedback(
                trace_id=trace_id,
                verdict=FeedbackVerdict.NEEDS_REVIEW,
                confidence=FeedbackConfidence.LOW,
                summary=f"Failed to parse Teacher response: {str(e)[:200]}",
            )
    
    def _extract_json(self, text: str) -> str:
        """Extract JSON from LLM response."""
        # Try to find JSON block
        import re
        
        # Look for ```json blocks
        json_match = re.search(r"```json\s*(.*?)\s*```", text, re.DOTALL)
        if json_match:
            return json_match.group(1)
        
        # Look for raw JSON
        json_match = re.search(r"\{.*\}", text, re.DOTALL)
        if json_match:
            return json_match.group(0)
        
        return text


# Singleton
_client: TeacherClient | None = None


def get_teacher_client() -> TeacherClient:
    """Get the Teacher client."""
    global _client
    if _client is None:
        _client = TeacherClient()
    return _client
```
```

---

## گام ۳: Learning Promotion Rules

### پرامپت Codex

```
Create Promotion Rules in src/aria/teacher/rules.py:

```python
"""
Learning Promotion Rules.

Defines when Teacher feedback leads to actual learning.
"""

from enum import Enum
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field

from aria.utils.logging import get_logger
from aria.utils.events import emit_event
from .contract import (
    TeacherFeedback,
    FeedbackVerdict,
    FeedbackConfidence,
    IssueSeverity,
)

logger = get_logger(__name__)


class LearningAction(str, Enum):
    """Actions that can be taken based on feedback."""
    PROMOTE = "promote"           # Promote to learned skill
    QUARANTINE = "quarantine"     # Quarantine for review
    REJECT = "reject"             # Reject completely
    HOLD = "hold"                 # Hold for human review
    PARTIAL = "partial"           # Partial learning (with caveats)


class LearningDecision(BaseModel):
    """
    Decision about whether to learn from a trace.
    """
    decision_id: str = Field(default_factory=lambda: f"ld-{datetime.utcnow().timestamp()}")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Context
    trace_id: str
    feedback_id: str
    
    # Decision
    action: LearningAction
    
    # Reasoning
    reason: str
    rules_applied: list[str] = Field(default_factory=list)
    
    # Constraints
    learning_weight: float = 1.0  # 0-1, how much to trust this learning
    constraints: list[str] = Field(default_factory=list)


class PromotionRules:
    """
    Rules for deciding when to learn based on Teacher feedback.
    
    These rules are DETERMINISTIC - no LLM involved.
    
    Rule hierarchy:
    1. CRITICAL issues → REJECT (block learning)
    2. REJECT verdict → QUARANTINE
    3. NEEDS_REVIEW → HOLD for human
    4. APPROVE + HIGH confidence → PROMOTE
    5. APPROVE + MEDIUM confidence → PARTIAL (reduced weight)
    6. Everything else → HOLD
    """
    
    def __init__(self):
        self._config = self._load_config()
    
    def _load_config(self) -> dict[str, Any]:
        """Load rule configuration."""
        return {
            "require_high_confidence_for_promote": True,
            "allow_partial_learning": True,
            "partial_learning_weight": 0.5,
            "critical_issue_blocks_all": True,
            "min_score_for_promote": 0.7,
        }
    
    def evaluate(self, feedback: TeacherFeedback) -> LearningDecision:
        """
        Evaluate Teacher feedback and decide on learning action.
        
        Args:
            feedback: Teacher's feedback
        
        Returns:
            LearningDecision with action and reasoning
        """
        rules_applied = []
        constraints = []
        
        # Rule 1: Critical issues block everything
        if self._config["critical_issue_blocks_all"] and feedback.has_critical_issues:
            rules_applied.append("RULE_1: Critical issues present")
            return LearningDecision(
                trace_id=feedback.trace_id,
                feedback_id=feedback.feedback_id,
                action=LearningAction.REJECT,
                reason="Critical issues found in execution",
                rules_applied=rules_applied,
                learning_weight=0.0,
            )
        
        # Rule 2: REJECT verdict → Quarantine
        if feedback.verdict == FeedbackVerdict.REJECT:
            rules_applied.append("RULE_2: Verdict is REJECT")
            return LearningDecision(
                trace_id=feedback.trace_id,
                feedback_id=feedback.feedback_id,
                action=LearningAction.QUARANTINE,
                reason=f"Teacher rejected: {feedback.summary}",
                rules_applied=rules_applied,
                learning_weight=0.0,
            )
        
        # Rule 3: NEEDS_REVIEW → Hold
        if feedback.verdict == FeedbackVerdict.NEEDS_REVIEW:
            rules_applied.append("RULE_3: Verdict is NEEDS_REVIEW")
            return LearningDecision(
                trace_id=feedback.trace_id,
                feedback_id=feedback.feedback_id,
                action=LearningAction.HOLD,
                reason="Human review required",
                rules_applied=rules_applied,
                learning_weight=0.0,
            )
        
        # From here, verdict is APPROVE
        rules_applied.append("RULE_4: Verdict is APPROVE")
        
        # Rule 4a: Check confidence
        if feedback.confidence == FeedbackConfidence.HIGH:
            rules_applied.append("RULE_4a: High confidence")
            
            # Rule 4b: Check scores if available
            if feedback.scores:
                min_score = min(feedback.scores.values())
                if min_score < self._config["min_score_for_promote"]:
                    rules_applied.append(f"RULE_4b: Low score ({min_score:.2f})")
                    constraints.append(f"Score below threshold: {min_score:.2f}")
                    return LearningDecision(
                        trace_id=feedback.trace_id,
                        feedback_id=feedback.feedback_id,
                        action=LearningAction.PARTIAL,
                        reason="Approved but with low scores",
                        rules_applied=rules_applied,
                        learning_weight=self._config["partial_learning_weight"],
                        constraints=constraints,
                    )
            
            # Full promotion
            return LearningDecision(
                trace_id=feedback.trace_id,
                feedback_id=feedback.feedback_id,
                action=LearningAction.PROMOTE,
                reason="Teacher approved with high confidence",
                rules_applied=rules_applied,
                learning_weight=1.0,
            )
        
        # Rule 5: APPROVE + MEDIUM confidence → Partial
        if feedback.confidence == FeedbackConfidence.MEDIUM:
            rules_applied.append("RULE_5: Medium confidence")
            
            if self._config["allow_partial_learning"]:
                return LearningDecision(
                    trace_id=feedback.trace_id,
                    feedback_id=feedback.feedback_id,
                    action=LearningAction.PARTIAL,
                    reason="Approved with medium confidence - partial learning",
                    rules_applied=rules_applied,
                    learning_weight=self._config["partial_learning_weight"],
                    constraints=["Medium confidence - verify results"],
                )
            else:
                return LearningDecision(
                    trace_id=feedback.trace_id,
                    feedback_id=feedback.feedback_id,
                    action=LearningAction.HOLD,
                    reason="Medium confidence - requires additional verification",
                    rules_applied=rules_applied,
                    learning_weight=0.0,
                )
        
        # Rule 6: LOW confidence → Hold
        rules_applied.append("RULE_6: Low confidence")
        return LearningDecision(
            trace_id=feedback.trace_id,
            feedback_id=feedback.feedback_id,
            action=LearningAction.HOLD,
            reason="Low confidence - human review recommended",
            rules_applied=rules_applied,
            learning_weight=0.0,
        )
    
    def batch_evaluate(
        self,
        feedbacks: list[TeacherFeedback],
    ) -> list[LearningDecision]:
        """Evaluate multiple feedbacks."""
        decisions = []
        for feedback in feedbacks:
            decision = self.evaluate(feedback)
            decisions.append(decision)
            
            emit_event(
                "teacher.learning_decision",
                {
                    "trace_id": feedback.trace_id,
                    "action": decision.action.value,
                    "weight": decision.learning_weight,
                },
            )
        
        # Log summary
        actions = [d.action.value for d in decisions]
        logger.info(
            "Batch evaluation complete",
            total=len(decisions),
            promote=actions.count(LearningAction.PROMOTE.value),
            partial=actions.count(LearningAction.PARTIAL.value),
            hold=actions.count(LearningAction.HOLD.value),
            quarantine=actions.count(LearningAction.QUARANTINE.value),
            reject=actions.count(LearningAction.REJECT.value),
        )
        
        return decisions


# Singleton
_rules: PromotionRules | None = None


def get_promotion_rules() -> PromotionRules:
    """Get the promotion rules."""
    global _rules
    if _rules is None:
        _rules = PromotionRules()
    return _rules
```
```

---

## گام ۴: Teacher Analyzer (Integration)

### پرامپت Codex

```
Create Teacher Analyzer in src/aria/teacher/analyzer.py:

```python
"""
Teacher Analyzer.

Orchestrates Teacher feedback collection and processing.
"""

from datetime import datetime, timedelta
from typing import Any
from pydantic import BaseModel, Field

from aria.utils.logging import get_logger
from aria.utils.events import emit_event
from aria.core.artifacts.schemas.trace import ExecutionTrace
from aria.core.artifacts.schemas.trace_store import get_trace_store
from .contract import TeacherFeedback
from .client import get_teacher_client
from .rules import get_promotion_rules, LearningDecision, LearningAction

logger = get_logger(__name__)


class AnalysisBatch(BaseModel):
    """
    Result of a batch analysis.
    """
    batch_id: str = Field(default_factory=lambda: f"batch-{datetime.utcnow().timestamp()}")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Traces analyzed
    traces_analyzed: int
    
    # Feedbacks
    feedbacks: list[TeacherFeedback] = Field(default_factory=list)
    
    # Decisions
    decisions: list[LearningDecision] = Field(default_factory=list)
    
    # Summary
    promote_count: int = 0
    partial_count: int = 0
    hold_count: int = 0
    quarantine_count: int = 0
    reject_count: int = 0
    
    # Duration
    duration_ms: int = 0


class TeacherAnalyzer:
    """
    Orchestrates offline Teacher analysis.
    
    Features:
    - Selects traces for review (sampling)
    - Calls Teacher LLM
    - Applies promotion rules
    - Stores results
    
    Example:
        analyzer = get_teacher_analyzer()
        
        # Analyze a specific trace
        feedback, decision = await analyzer.analyze_trace("trace-123")
        
        # Batch analyze recent traces
        batch = await analyzer.analyze_batch(hours=24, sample_size=10)
    """
    
    def __init__(self):
        self._trace_store = get_trace_store()
        self._client = get_teacher_client()
        self._rules = get_promotion_rules()
        
        self._feedbacks: dict[str, TeacherFeedback] = {}
        self._decisions: dict[str, LearningDecision] = {}
    
    async def analyze_trace(
        self,
        trace_id: str,
        task_description: str | None = None,
    ) -> tuple[TeacherFeedback, LearningDecision]:
        """
        Analyze a single trace.
        
        Args:
            trace_id: ID of trace to analyze
            task_description: Optional task description
        
        Returns:
            Tuple of (TeacherFeedback, LearningDecision)
        """
        # Load trace
        trace = await self._trace_store.get(trace_id)
        if not trace:
            raise ValueError(f"Trace not found: {trace_id}")
        
        # Get Teacher feedback
        feedback = await self._client.analyze_trace(trace, task_description)
        self._feedbacks[trace_id] = feedback
        
        # Apply promotion rules
        decision = self._rules.evaluate(feedback)
        self._decisions[trace_id] = decision
        
        # Emit event
        emit_event(
            "teacher.trace_analyzed",
            {
                "trace_id": trace_id,
                "verdict": feedback.verdict.value,
                "decision": decision.action.value,
            },
        )
        
        logger.info(
            "Trace analyzed by Teacher",
            trace_id=trace_id,
            verdict=feedback.verdict.value,
            decision=decision.action.value,
        )
        
        return feedback, decision
    
    async def analyze_batch(
        self,
        hours: int = 24,
        sample_size: int = 10,
        include_failures: bool = True,
        include_successes: bool = True,
    ) -> AnalysisBatch:
        """
        Analyze a batch of recent traces.
        
        Args:
            hours: Look back window
            sample_size: Max traces to analyze
            include_failures: Include failed traces
            include_successes: Include successful traces
        
        Returns:
            AnalysisBatch with all results
        """
        import time
        start_time = time.time()
        
        # Select traces
        traces = await self._select_traces(
            hours=hours,
            sample_size=sample_size,
            include_failures=include_failures,
            include_successes=include_successes,
        )
        
        batch = AnalysisBatch(traces_analyzed=len(traces))
        
        # Analyze each trace
        for trace in traces:
            try:
                feedback, decision = await self.analyze_trace(trace.trace_id)
                batch.feedbacks.append(feedback)
                batch.decisions.append(decision)
                
                # Update counts
                if decision.action == LearningAction.PROMOTE:
                    batch.promote_count += 1
                elif decision.action == LearningAction.PARTIAL:
                    batch.partial_count += 1
                elif decision.action == LearningAction.HOLD:
                    batch.hold_count += 1
                elif decision.action == LearningAction.QUARANTINE:
                    batch.quarantine_count += 1
                elif decision.action == LearningAction.REJECT:
                    batch.reject_count += 1
                    
            except Exception as e:
                logger.error(f"Failed to analyze trace {trace.trace_id}: {e}")
        
        batch.duration_ms = int((time.time() - start_time) * 1000)
        
        # Emit event
        emit_event(
            "teacher.batch_complete",
            {
                "batch_id": batch.batch_id,
                "traces": batch.traces_analyzed,
                "promote": batch.promote_count,
                "reject": batch.reject_count,
            },
        )
        
        logger.info(
            "Teacher batch analysis complete",
            batch_id=batch.batch_id,
            traces=batch.traces_analyzed,
            promote=batch.promote_count,
            partial=batch.partial_count,
            hold=batch.hold_count,
            quarantine=batch.quarantine_count,
            reject=batch.reject_count,
        )
        
        return batch
    
    async def _select_traces(
        self,
        hours: int,
        sample_size: int,
        include_failures: bool,
        include_successes: bool,
    ) -> list[ExecutionTrace]:
        """Select traces for analysis."""
        all_traces = await self._trace_store.list_recent(hours=hours)
        
        # Filter by status
        traces = []
        for trace in all_traces:
            if include_failures and trace.status in ["failed", "error"]:
                traces.append(trace)
            elif include_successes and trace.status in ["completed", "success"]:
                traces.append(trace)
        
        # Prioritize:
        # 1. Failed traces (more valuable feedback)
        # 2. Recent traces
        traces.sort(key=lambda t: (t.status != "failed", t.started_at), reverse=True)
        
        return traces[:sample_size]
    
    def get_feedback(self, trace_id: str) -> TeacherFeedback | None:
        """Get cached feedback for a trace."""
        return self._feedbacks.get(trace_id)
    
    def get_decision(self, trace_id: str) -> LearningDecision | None:
        """Get cached decision for a trace."""
        return self._decisions.get(trace_id)
    
    async def get_pending_reviews(self) -> list[tuple[str, TeacherFeedback]]:
        """Get traces pending human review."""
        pending = []
        for trace_id, decision in self._decisions.items():
            if decision.action == LearningAction.HOLD:
                feedback = self._feedbacks.get(trace_id)
                if feedback:
                    pending.append((trace_id, feedback))
        return pending


# Singleton
_analyzer: TeacherAnalyzer | None = None


def get_teacher_analyzer() -> TeacherAnalyzer:
    """Get the Teacher analyzer."""
    global _analyzer
    if _analyzer is None:
        _analyzer = TeacherAnalyzer()
    return _analyzer
```
```

---

## گام ۵: API Endpoints

### پرامپت Codex

```
Create Teacher API in src/aria/api/routes/teacher.py:

```python
"""
Teacher Feedback API endpoints.
"""

from fastapi import APIRouter, Query, HTTPException

from aria.teacher import (
    get_teacher_analyzer,
    get_promotion_rules,
)

router = APIRouter()


@router.post("/teacher/analyze/{trace_id}")
async def analyze_trace(
    trace_id: str,
    task_description: str | None = None,
):
    """
    Analyze a trace with the Teacher LLM.
    """
    analyzer = get_teacher_analyzer()
    
    try:
        feedback, decision = await analyzer.analyze_trace(
            trace_id=trace_id,
            task_description=task_description,
        )
        
        return {
            "trace_id": trace_id,
            "feedback": feedback.to_display(),
            "decision": {
                "action": decision.action.value,
                "reason": decision.reason,
                "learning_weight": decision.learning_weight,
                "rules_applied": decision.rules_applied,
            },
        }
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/teacher/batch")
async def analyze_batch(
    hours: int = Query(24, ge=1, le=168),
    sample_size: int = Query(10, ge=1, le=50),
    include_failures: bool = True,
    include_successes: bool = True,
):
    """
    Run batch analysis on recent traces.
    """
    analyzer = get_teacher_analyzer()
    
    batch = await analyzer.analyze_batch(
        hours=hours,
        sample_size=sample_size,
        include_failures=include_failures,
        include_successes=include_successes,
    )
    
    return {
        "batch_id": batch.batch_id,
        "traces_analyzed": batch.traces_analyzed,
        "duration_ms": batch.duration_ms,
        "summary": {
            "promote": batch.promote_count,
            "partial": batch.partial_count,
            "hold": batch.hold_count,
            "quarantine": batch.quarantine_count,
            "reject": batch.reject_count,
        },
        "feedbacks": [f.to_display() for f in batch.feedbacks],
    }


@router.get("/teacher/feedback/{trace_id}")
async def get_feedback(trace_id: str):
    """
    Get cached Teacher feedback for a trace.
    """
    analyzer = get_teacher_analyzer()
    
    feedback = analyzer.get_feedback(trace_id)
    if not feedback:
        raise HTTPException(status_code=404, detail="Feedback not found")
    
    return feedback.to_display()


@router.get("/teacher/pending-reviews")
async def get_pending_reviews():
    """
    Get traces pending human review.
    """
    analyzer = get_teacher_analyzer()
    
    pending = await analyzer.get_pending_reviews()
    
    return {
        "pending_count": len(pending),
        "traces": [
            {
                "trace_id": trace_id,
                "feedback_summary": feedback.summary,
                "verdict": feedback.verdict.value,
                "issues_count": len(feedback.issues),
            }
            for trace_id, feedback in pending
        ],
    }


@router.post("/teacher/human-review/{trace_id}")
async def submit_human_review(
    trace_id: str,
    approved: bool,
    notes: str | None = None,
):
    """
    Submit human review decision for a held trace.
    """
    # This would integrate with the learning system
    # to apply the human decision
    
    return {
        "trace_id": trace_id,
        "human_approved": approved,
        "notes": notes,
        "status": "processed",
    }
```
```

---

## گام ۶: 🆕 UI Design برای Teacher Feedback

### چرا طراحی UI برای Feedback مهم است؟

> **مشکل**: اگر UI بازخورد Teacher را به صورت نادرست نمایش دهد:
> - **کاربر bias می‌گیرد** → تصمیمات بد برای یادگیری
> - **اعتماد بیش از حد یا کم از حد** به Teacher
> - **Human-AI Loop خراب می‌شود**

### اصول طراحی UI برای AI Feedback (Research-Based)

```
┌─────────────────────────────────────────────────────────────────────────┐
│          UI Design Principles for Teacher Feedback Display              │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │  Principle 1: DECOMPOSITION-BASED FEEDBACK                      │    │
│  │                                                                   │    │
│  │  ❌ BAD: "این اجرا کلی خوب بود" (کلی و مبهم)                    │    │
│  │  ✅ GOOD: نمایش جداگانه برای هر معیار:                           │    │
│  │       • Correctness: 85%                                         │    │
│  │       • Safety: 100%                                             │    │
│  │       • Efficiency: 60%                                          │    │
│  │       • UX Impact: 75%                                           │    │
│  │                                                                   │    │
│  │  📚 Research: Decomposed feedback improves human calibration     │    │
│  │     by 40% compared to holistic judgments (Steyvers 2024)       │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │  Principle 2: EVIDENCE-FIRST DISPLAY                            │    │
│  │                                                                   │    │
│  │  ❌ BAD: نشان دادن verdict قبل از evidence                       │    │
│  │  ✅ GOOD: اول evidence، بعد verdict                              │    │
│  │                                                                   │    │
│  │  UI Flow:                                                        │    │
│  │  [1] نمایش trace steps                                           │    │
│  │  [2] نمایش issues با evidence                                     │    │
│  │  [3] نمایش suggestions                                           │    │
│  │  [4] در آخر: verdict و confidence                                │    │
│  │                                                                   │    │
│  │  📚 Research: Evidence-first reduces anchoring bias by 35%       │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │  Principle 3: CONFIDENCE VISUALIZATION                          │    │
│  │                                                                   │    │
│  │  ❌ BAD: "Confidence: High" (متن خالی)                           │    │
│  │  ✅ GOOD: Visual confidence با توضیح:                             │    │
│  │                                                                   │    │
│  │  ┌──────────────────────────────────────┐                        │    │
│  │  │  ████████████░░░░  75%               │                        │    │
│  │  │  "Teacher 75% confident in verdict"  │                        │    │
│  │  │  "Based on 12 similar cases"         │                        │    │
│  │  └──────────────────────────────────────┘                        │    │
│  │                                                                   │    │
│  │  📚 Research: Numeric + visual confidence improves calibration   │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │  Principle 4: COUNTERFACTUAL DISPLAY                            │    │
│  │                                                                   │    │
│  │  نشان دادن "چه می‌شد اگر":                                        │    │
│  │  • "اگر Teacher اشتباه کرده باشد، چه اتفاقی می‌افتد؟"             │    │
│  │  • "ریسک پذیرش این verdict چیست؟"                                │    │
│  │  • "ریسک رد این verdict چیست؟"                                   │    │
│  │                                                                   │    │
│  │  📚 Research: Counterfactual display reduces over-reliance       │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │  Principle 5: DISAGREEMENT ENCOURAGEMENT                        │    │
│  │                                                                   │    │
│  │  UI باید کاربر را به چالش کشیدن Teacher تشویق کند:               │    │
│  │  • دکمه "I disagree" همیشه visible                               │    │
│  │  • No penalty for disagreement                                   │    │
│  │  • Track human override rate                                     │    │
│  │                                                                   │    │
│  │  📚 Research: "Challenge" framing improves human-AI accuracy     │    │
│  └─────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────┘
```

### پیاده‌سازی: Feedback Display Components

```python
# src/aria/ui/components/teacher_feedback.py
"""
Teacher Feedback UI Components.

Designed to minimize bias and maximize human calibration.
"""

from enum import Enum
from typing import Any
from pydantic import BaseModel, Field

from aria.teacher.contract import (
    TeacherFeedback,
    FeedbackVerdict,
    FeedbackConfidence,
    FeedbackIssue,
)


class DisplayMode(str, Enum):
    """How to display feedback."""
    EVIDENCE_FIRST = "evidence_first"     # Show evidence before verdict
    VERDICT_FIRST = "verdict_first"       # Traditional (discouraged)
    DECOMPOSED = "decomposed"             # Show each dimension separately


class BiasWarning(str, Enum):
    """Warnings about potential bias."""
    ANCHORING = "anchoring"               # User may anchor on first info
    AUTOMATION_BIAS = "automation_bias"   # Over-trusting AI
    CONFIRMATION = "confirmation"         # Confirming prior beliefs


class FeedbackDisplayConfig(BaseModel):
    """
    Configuration for feedback display.
    
    Defaults are research-backed for minimal bias.
    """
    mode: DisplayMode = DisplayMode.EVIDENCE_FIRST
    
    # Show confidence as visual + numeric
    show_confidence_bar: bool = True
    show_confidence_numeric: bool = True
    show_confidence_explanation: bool = True
    
    # Decomposition
    show_individual_scores: bool = True
    min_score_to_highlight: float = 0.7
    
    # Anti-bias
    show_counterfactual_risks: bool = True
    show_disagreement_button: bool = True
    delay_verdict_display_ms: int = 2000  # Force user to see evidence first
    
    # Trust calibration
    show_teacher_accuracy_history: bool = True
    show_similar_cases_count: bool = True


class RiskAssessment(BaseModel):
    """Risk assessment for counterfactual display."""
    risk_if_accept: str
    risk_if_reject: str
    risk_level: str  # "low", "medium", "high"


class FeedbackDisplayData(BaseModel):
    """
    Processed feedback ready for UI display.
    
    Ordered to minimize bias:
    1. Context (what was the task)
    2. Evidence (what happened)
    3. Issues (what went wrong/right)
    4. Suggestions (what to improve)
    5. Scores (quantitative)
    6. Verdict (final judgment) - LAST
    """
    
    # 1. Context
    trace_id: str
    task_summary: str
    execution_summary: str
    
    # 2. Evidence (trace steps)
    key_steps: list[dict[str, Any]] = Field(default_factory=list)
    highlighted_step_ids: list[str] = Field(default_factory=list)
    
    # 3. Issues with evidence
    issues: list[dict[str, Any]] = Field(default_factory=list)
    
    # 4. Suggestions
    suggestions: list[dict[str, Any]] = Field(default_factory=list)
    
    # 5. Decomposed scores
    scores: dict[str, float] = Field(default_factory=dict)
    score_explanations: dict[str, str] = Field(default_factory=dict)
    
    # 6. Verdict (displayed last)
    verdict: str
    verdict_display: str  # Human-friendly version
    confidence: float
    confidence_display: str
    
    # Anti-bias elements
    risk_assessment: RiskAssessment | None = None
    similar_cases_count: int = 0
    teacher_historical_accuracy: float | None = None
    
    # Bias warnings
    bias_warnings: list[BiasWarning] = Field(default_factory=list)


class TeacherFeedbackDisplayProcessor:
    """
    Processes Teacher feedback for bias-minimized display.
    
    This is NOT just formatting - it's designed to:
    1. Order information to reduce anchoring
    2. Show evidence before conclusions
    3. Encourage appropriate skepticism
    4. Enable calibrated trust
    """
    
    def __init__(self, config: FeedbackDisplayConfig | None = None):
        self._config = config or FeedbackDisplayConfig()
    
    def process(self, feedback: TeacherFeedback) -> FeedbackDisplayData:
        """
        Process feedback into display-ready format.
        
        The output is ordered to minimize bias.
        """
        # Build display data in anti-bias order
        display = FeedbackDisplayData(
            # Context
            trace_id=feedback.trace_id,
            task_summary=feedback.task_description or "Unknown task",
            execution_summary=self._build_execution_summary(feedback),
            
            # Evidence
            key_steps=self._extract_key_steps(feedback),
            highlighted_step_ids=[
                issue.affected_step_id 
                for issue in feedback.issues 
                if issue.affected_step_id
            ],
            
            # Issues with evidence
            issues=self._format_issues(feedback.issues),
            
            # Suggestions
            suggestions=[
                {
                    "action": s.action,
                    "rationale": s.rationale,
                    "priority": s.priority,
                }
                for s in feedback.suggestions
            ],
            
            # Scores (decomposed)
            scores=feedback.scores,
            score_explanations=self._generate_score_explanations(feedback.scores),
            
            # Verdict (last)
            verdict=feedback.verdict.value,
            verdict_display=self._verdict_to_display(feedback.verdict),
            confidence=self._confidence_to_numeric(feedback.confidence),
            confidence_display=self._confidence_to_display(feedback.confidence),
            
            # Anti-bias
            risk_assessment=self._assess_risks(feedback),
            similar_cases_count=self._get_similar_cases_count(feedback),
            teacher_historical_accuracy=self._get_teacher_accuracy(),
            
            # Warnings
            bias_warnings=self._detect_bias_risks(feedback),
        )
        
        return display
    
    def _verdict_to_display(self, verdict: FeedbackVerdict) -> str:
        """Convert verdict to human-friendly display."""
        mapping = {
            FeedbackVerdict.APPROVE: "✅ تایید شده — این اجرا قابل یادگیری است",
            FeedbackVerdict.REJECT: "❌ رد شده — از این اجرا یاد نگیر",
            FeedbackVerdict.NEEDS_REVIEW: "⏸️ نیاز به بررسی — تصمیم با شماست",
        }
        return mapping.get(verdict, str(verdict))
    
    def _confidence_to_numeric(self, confidence: FeedbackConfidence) -> float:
        """Convert confidence to numeric for display."""
        mapping = {
            FeedbackConfidence.HIGH: 0.9,
            FeedbackConfidence.MEDIUM: 0.7,
            FeedbackConfidence.LOW: 0.5,
        }
        return mapping.get(confidence, 0.5)
    
    def _confidence_to_display(self, confidence: FeedbackConfidence) -> str:
        """Convert confidence to display text."""
        mapping = {
            FeedbackConfidence.HIGH: "اطمینان بالا — Teacher نسبتاً مطمئن است",
            FeedbackConfidence.MEDIUM: "اطمینان متوسط — ممکن است Teacher اشتباه کند",
            FeedbackConfidence.LOW: "اطمینان پایین — بررسی انسانی توصیه می‌شود",
        }
        return mapping.get(confidence, "Unknown")
    
    def _format_issues(self, issues: list[FeedbackIssue]) -> list[dict[str, Any]]:
        """Format issues for display with evidence."""
        formatted = []
        for issue in issues:
            formatted.append({
                "type": issue.issue_type.value,
                "type_display": self._issue_type_display(issue.issue_type.value),
                "severity": issue.severity.value,
                "severity_color": self._severity_to_color(issue.severity.value),
                "description": issue.description,
                "evidence": issue.evidence,
                "impact": issue.potential_impact,
                "affected_step": issue.affected_step_id,
            })
        return formatted
    
    def _issue_type_display(self, issue_type: str) -> str:
        """Convert issue type to Persian display."""
        mapping = {
            "safety": "🛡️ امنیت",
            "correctness": "✓ صحت",
            "efficiency": "⚡ کارایی",
            "policy": "📋 سیاست",
            "ux": "👤 تجربه کاربر",
            "robustness": "🔧 استحکام",
        }
        return mapping.get(issue_type, issue_type)
    
    def _severity_to_color(self, severity: str) -> str:
        """Map severity to display color."""
        mapping = {
            "critical": "#DC2626",  # Red
            "high": "#F59E0B",      # Orange
            "medium": "#3B82F6",    # Blue
            "low": "#6B7280",       # Gray
        }
        return mapping.get(severity, "#6B7280")
    
    def _generate_score_explanations(self, scores: dict[str, float]) -> dict[str, str]:
        """Generate explanations for each score."""
        explanations = {}
        for key, value in scores.items():
            if value >= 0.9:
                explanations[key] = "عالی"
            elif value >= 0.7:
                explanations[key] = "خوب"
            elif value >= 0.5:
                explanations[key] = "قابل قبول"
            else:
                explanations[key] = "نیاز به بهبود"
        return explanations
    
    def _assess_risks(self, feedback: TeacherFeedback) -> RiskAssessment:
        """Assess risks for counterfactual display."""
        if feedback.verdict == FeedbackVerdict.APPROVE:
            return RiskAssessment(
                risk_if_accept="اگر Teacher اشتباه کرده: ممکن است رفتار نادرست یاد بگیریم",
                risk_if_reject="یک فرصت یادگیری خوب را از دست می‌دهیم",
                risk_level="low" if feedback.confidence == FeedbackConfidence.HIGH else "medium",
            )
        elif feedback.verdict == FeedbackVerdict.REJECT:
            return RiskAssessment(
                risk_if_accept="ممکن است رفتار نادرست یاد بگیریم",
                risk_if_reject="اگر Teacher اشتباه کرده: یک فرصت یادگیری خوب را از دست می‌دهیم",
                risk_level="low" if feedback.confidence == FeedbackConfidence.HIGH else "medium",
            )
        else:
            return RiskAssessment(
                risk_if_accept="Teacher مطمئن نیست — ریسک یادگیری نادرست وجود دارد",
                risk_if_reject="Teacher مطمئن نیست — ممکن است فرصت خوبی باشد",
                risk_level="medium",
            )
    
    def _detect_bias_risks(self, feedback: TeacherFeedback) -> list[BiasWarning]:
        """Detect potential bias risks for user."""
        warnings = []
        
        # High confidence might cause automation bias
        if feedback.confidence == FeedbackConfidence.HIGH:
            warnings.append(BiasWarning.AUTOMATION_BIAS)
        
        # If verdict is strong, anchoring risk
        if feedback.verdict in [FeedbackVerdict.APPROVE, FeedbackVerdict.REJECT]:
            warnings.append(BiasWarning.ANCHORING)
        
        return warnings
    
    def _build_execution_summary(self, feedback: TeacherFeedback) -> str:
        """Build execution summary."""
        return feedback.summary[:200] if feedback.summary else "No summary"
    
    def _extract_key_steps(self, feedback: TeacherFeedback) -> list[dict[str, Any]]:
        """Extract key steps for display."""
        # This would integrate with trace data
        return []
    
    def _get_similar_cases_count(self, feedback: TeacherFeedback) -> int:
        """Get count of similar cases Teacher has seen."""
        # This would query historical data
        return 0
    
    def _get_teacher_accuracy(self) -> float | None:
        """Get Teacher's historical accuracy."""
        # This would query metrics
        return None
```

### React Component برای Feedback Display

```typescript
// src/aria/ui/react/components/TeacherFeedback.tsx
/**
 * Teacher Feedback Display Component
 * 
 * Designed following research-backed principles to minimize bias
 * and maximize human calibration.
 */

import React, { useState, useEffect } from 'react';

interface FeedbackDisplayData {
  trace_id: string;
  task_summary: string;
  execution_summary: string;
  key_steps: Array<{ step_id: string; action: string; result: string }>;
  highlighted_step_ids: string[];
  issues: Array<{
    type: string;
    type_display: string;
    severity: string;
    severity_color: string;
    description: string;
    evidence: string | null;
    impact: string | null;
    affected_step: string | null;
  }>;
  suggestions: Array<{ action: string; rationale: string; priority: number }>;
  scores: Record<string, number>;
  score_explanations: Record<string, string>;
  verdict: string;
  verdict_display: string;
  confidence: number;
  confidence_display: string;
  risk_assessment: {
    risk_if_accept: string;
    risk_if_reject: string;
    risk_level: string;
  } | null;
  similar_cases_count: number;
  teacher_historical_accuracy: number | null;
  bias_warnings: string[];
}

interface TeacherFeedbackProps {
  data: FeedbackDisplayData;
  onApprove: () => void;
  onReject: () => void;
  onDisagree: (reason: string) => void;
  config?: {
    delayVerdictMs?: number;
    showCounterfactual?: boolean;
  };
}

export const TeacherFeedbackDisplay: React.FC<TeacherFeedbackProps> = ({
  data,
  onApprove,
  onReject,
  onDisagree,
  config = { delayVerdictMs: 2000, showCounterfactual: true },
}) => {
  // Delay verdict display to force evidence reading
  const [showVerdict, setShowVerdict] = useState(false);
  const [disagreeReason, setDisagreeReason] = useState('');
  const [showDisagreeModal, setShowDisagreeModal] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => {
      setShowVerdict(true);
    }, config.delayVerdictMs || 2000);
    return () => clearTimeout(timer);
  }, [config.delayVerdictMs]);

  return (
    <div className="teacher-feedback" dir="rtl">
      {/* Bias Warning Banner */}
      {data.bias_warnings.includes('automation_bias') && (
        <div className="bias-warning bg-amber-50 border-l-4 border-amber-400 p-4 mb-4">
          <p className="text-amber-700">
            ⚠️ Teacher با اطمینان بالا نظر داده — مطمئن شوید که خودتان هم بررسی کرده‌اید
          </p>
        </div>
      )}

      {/* 1. Context Section */}
      <section className="context mb-6">
        <h2 className="text-lg font-semibold mb-2">📋 خلاصه اجرا</h2>
        <div className="bg-gray-50 p-4 rounded">
          <p><strong>Task:</strong> {data.task_summary}</p>
          <p><strong>خلاصه:</strong> {data.execution_summary}</p>
        </div>
      </section>

      {/* 2. Evidence Section - Key Steps */}
      <section className="evidence mb-6">
        <h2 className="text-lg font-semibold mb-2">📝 مراحل کلیدی</h2>
        <div className="steps-list space-y-2">
          {data.key_steps.map((step) => (
            <div 
              key={step.step_id}
              className={`step p-2 rounded ${
                data.highlighted_step_ids.includes(step.step_id) 
                  ? 'bg-red-50 border-l-4 border-red-400' 
                  : 'bg-gray-50'
              }`}
            >
              <span className="font-mono text-sm">{step.action}</span>
              <span className="text-gray-500 mr-2">→ {step.result}</span>
            </div>
          ))}
        </div>
      </section>

      {/* 3. Issues Section */}
      <section className="issues mb-6">
        <h2 className="text-lg font-semibold mb-2">⚠️ مشکلات شناسایی شده</h2>
        {data.issues.length === 0 ? (
          <p className="text-green-600">هیچ مشکلی شناسایی نشد ✓</p>
        ) : (
          <div className="issues-list space-y-3">
            {data.issues.map((issue, idx) => (
              <div 
                key={idx}
                className="issue p-3 rounded border-r-4"
                style={{ borderColor: issue.severity_color }}
              >
                <div className="flex justify-between items-center mb-2">
                  <span className="font-semibold">{issue.type_display}</span>
                  <span 
                    className="px-2 py-1 rounded text-xs"
                    style={{ 
                      backgroundColor: `${issue.severity_color}20`,
                      color: issue.severity_color 
                    }}
                  >
                    {issue.severity}
                  </span>
                </div>
                <p className="text-gray-700 mb-2">{issue.description}</p>
                {issue.evidence && (
                  <div className="evidence bg-gray-100 p-2 rounded text-sm">
                    <strong>شواهد:</strong> {issue.evidence}
                  </div>
                )}
                {issue.impact && (
                  <p className="text-red-600 text-sm mt-2">
                    <strong>تاثیر احتمالی:</strong> {issue.impact}
                  </p>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      {/* 4. Suggestions Section */}
      <section className="suggestions mb-6">
        <h2 className="text-lg font-semibold mb-2">💡 پیشنهادات</h2>
        {data.suggestions.length === 0 ? (
          <p className="text-gray-500">پیشنهادی وجود ندارد</p>
        ) : (
          <div className="suggestions-list space-y-2">
            {data.suggestions.map((sug, idx) => (
              <div key={idx} className="suggestion p-3 bg-blue-50 rounded">
                <p className="font-medium">{sug.action}</p>
                <p className="text-gray-600 text-sm">{sug.rationale}</p>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* 5. Decomposed Scores */}
      <section className="scores mb-6">
        <h2 className="text-lg font-semibold mb-2">📊 امتیازات (جداگانه)</h2>
        <div className="scores-grid grid grid-cols-2 gap-4">
          {Object.entries(data.scores).map(([key, value]) => (
            <div key={key} className="score-item">
              <div className="flex justify-between mb-1">
                <span className="capitalize">{key}</span>
                <span>{Math.round(value * 100)}%</span>
              </div>
              <div className="h-2 bg-gray-200 rounded overflow-hidden">
                <div 
                  className={`h-full ${value >= 0.7 ? 'bg-green-500' : value >= 0.5 ? 'bg-yellow-500' : 'bg-red-500'}`}
                  style={{ width: `${value * 100}%` }}
                />
              </div>
              <span className="text-xs text-gray-500">
                {data.score_explanations[key]}
              </span>
            </div>
          ))}
        </div>
      </section>

      {/* 6. Verdict Section - Displayed LAST and with delay */}
      {showVerdict ? (
        <section className="verdict mb-6 p-4 bg-gray-100 rounded">
          <h2 className="text-lg font-semibold mb-2">🎯 نتیجه‌گیری Teacher</h2>
          
          {/* Verdict */}
          <div className="verdict-display mb-4">
            <p className="text-xl">{data.verdict_display}</p>
          </div>
          
          {/* Confidence with visual */}
          <div className="confidence mb-4">
            <div className="flex justify-between mb-1">
              <span>اطمینان Teacher:</span>
              <span>{Math.round(data.confidence * 100)}%</span>
            </div>
            <div className="h-3 bg-gray-200 rounded overflow-hidden">
              <div 
                className="h-full bg-blue-500"
                style={{ width: `${data.confidence * 100}%` }}
              />
            </div>
            <p className="text-sm text-gray-600 mt-1">{data.confidence_display}</p>
          </div>

          {/* Counterfactual Risks */}
          {config.showCounterfactual && data.risk_assessment && (
            <div className="counterfactual bg-white p-3 rounded border">
              <h3 className="font-medium mb-2">🔄 اگر Teacher اشتباه کرده باشد:</h3>
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="text-green-600">✓ اگر قبول کنید:</span>
                  <p className="text-gray-600">{data.risk_assessment.risk_if_accept}</p>
                </div>
                <div>
                  <span className="text-red-600">✗ اگر رد کنید:</span>
                  <p className="text-gray-600">{data.risk_assessment.risk_if_reject}</p>
                </div>
              </div>
            </div>
          )}

          {/* Historical accuracy */}
          {data.teacher_historical_accuracy && (
            <p className="text-sm text-gray-500 mt-2">
              دقت تاریخی Teacher: {Math.round(data.teacher_historical_accuracy * 100)}% 
              (در {data.similar_cases_count} مورد مشابه)
            </p>
          )}
        </section>
      ) : (
        <section className="verdict-loading mb-6 p-4 bg-gray-100 rounded text-center">
          <p className="text-gray-500">
            لطفا اول شواهد و مشکلات را بررسی کنید...
          </p>
          <div className="animate-pulse mt-2">⏳</div>
        </section>
      )}

      {/* Actions - Always visible */}
      <section className="actions flex gap-4 justify-center">
        <button
          onClick={onApprove}
          disabled={!showVerdict}
          className="px-6 py-2 bg-green-600 text-white rounded hover:bg-green-700 disabled:opacity-50"
        >
          قبول می‌کنم
        </button>
        <button
          onClick={onReject}
          disabled={!showVerdict}
          className="px-6 py-2 bg-red-600 text-white rounded hover:bg-red-700 disabled:opacity-50"
        >
          رد می‌کنم
        </button>
        <button
          onClick={() => setShowDisagreeModal(true)}
          className="px-6 py-2 bg-yellow-500 text-white rounded hover:bg-yellow-600"
        >
          مخالفم با Teacher
        </button>
      </section>

      {/* Disagree Modal */}
      {showDisagreeModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center">
          <div className="bg-white p-6 rounded-lg max-w-md w-full">
            <h3 className="text-lg font-semibold mb-4">چرا با Teacher مخالفید؟</h3>
            <textarea
              value={disagreeReason}
              onChange={(e) => setDisagreeReason(e.target.value)}
              className="w-full h-32 border rounded p-2 mb-4"
              placeholder="دلیل مخالفت خود را بنویسید..."
            />
            <div className="flex gap-2 justify-end">
              <button
                onClick={() => setShowDisagreeModal(false)}
                className="px-4 py-2 border rounded"
              >
                انصراف
              </button>
              <button
                onClick={() => {
                  onDisagree(disagreeReason);
                  setShowDisagreeModal(false);
                }}
                className="px-4 py-2 bg-yellow-500 text-white rounded"
              >
                ثبت مخالفت
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
```

### فایل Config برای UI Display

```yaml
# config/teacher_ui.yaml
teacher_ui:
  
  # Display mode
  mode: "evidence_first"  # evidence_first | verdict_first | decomposed
  
  # Anti-bias settings
  anti_bias:
    delay_verdict_display_ms: 2000   # Force evidence reading
    show_counterfactual_risks: true
    show_disagreement_button: true
    show_bias_warnings: true
  
  # Confidence display
  confidence:
    show_bar: true
    show_numeric: true
    show_explanation: true
    show_historical_accuracy: true
    show_similar_cases_count: true
  
  # Decomposition
  decomposition:
    show_individual_scores: true
    min_score_to_highlight: 0.7
    score_labels:
      correctness: "صحت"
      safety: "امنیت"
      efficiency: "کارایی"
      ux: "تجربه کاربر"
  
  # Colors
  colors:
    critical: "#DC2626"
    high: "#F59E0B"
    medium: "#3B82F6"
    low: "#6B7280"
```

---

## ✅ چک‌لیست تکمیل فاز ۲۰

### Core Teacher System
- [ ] TeacherFeedback Contract با verdict, confidence, issues, suggestions
- [ ] FeedbackIssue و FeedbackSuggestion schemas
- [ ] TeacherClient برای ارتباط با LLM بزرگ‌تر
- [ ] Prompt template برای Teacher analysis
- [ ] Response parsing (JSON extraction)
- [ ] PromotionRules با ۶ قانون deterministic
- [ ] LearningDecision با action و weight
- [ ] TeacherAnalyzer برای orchestration
- [ ] Batch analysis support
- [ ] Pending reviews tracking
- [ ] API endpoint `/teacher/analyze/{trace_id}` کار می‌کند
- [ ] API endpoint `/teacher/batch` کار می‌کند
- [ ] API endpoint `/teacher/pending-reviews` کار می‌کند
- [ ] تست‌ها پاس می‌شوند

### UI Design for Teacher Feedback 🆕
- [ ] `src/aria/ui/components/teacher_feedback.py` — Feedback display processor
- [ ] `FeedbackDisplayConfig` — Configuration for bias-minimized display
- [ ] `FeedbackDisplayData` — Processed feedback for UI
- [ ] `TeacherFeedbackDisplayProcessor` — Bias-aware processing
- [ ] Evidence-first display mode
- [ ] Decomposed scores display
- [ ] Confidence visualization
- [ ] Counterfactual risk display
- [ ] Bias warning system
- [ ] React component `TeacherFeedback.tsx`
- [ ] Disagreement encouragement UI
- [ ] Verdict delay mechanism

---

## 📎 خروجی‌های فاز

```
src/aria/teacher/
├── __init__.py
├── contract.py          # TeacherFeedback, FeedbackIssue, FeedbackSuggestion
├── client.py            # TeacherClient (LLM communication)
├── rules.py             # PromotionRules, LearningDecision
└── analyzer.py          # TeacherAnalyzer (orchestration)

src/aria/ui/
├── components/
│   └── teacher_feedback.py  # 🆕 Bias-minimized feedback display
└── react/
    └── components/
        └── TeacherFeedback.tsx  # 🆕 React UI component

src/aria/api/routes/
└── teacher.py           # API endpoints

config/
└── teacher_ui.yaml      # 🆕 UI display configuration
```

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 20 | Phase 19 (Failure Taxonomy) | Phase 21 (UI Design Spec) |

---

## ➡️ فاز بعدی

[Phase 21: Failure Ownership Model →](phase-21-failure-ownership.md)
