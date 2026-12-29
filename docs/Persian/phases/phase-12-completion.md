---
title: "Phase 12: Core Completion + Event Bus Abstraction"
version: v2
date: "2026-02-05"
status: pending
priority: high
depends_on: ["phase-11"]
enables: ["phase-13", "phase-15"]
---

# فاز ۱۲: Core Completion + Event Bus Abstraction

## 🎯 هدف فاز

تکمیل بخش‌های ناقص در کامپوننت‌های اصلی **و** پیاده‌سازی Event Bus Abstraction:

### ۱. تکمیل کامپوننت‌های هسته
- **Brain:** اضافه کردن `trace_id`، `execution_history`، Policy/Skill expansion فعال
- **Hand:** پیاده‌سازی `UIRefResolver`، اضافه کردن PyWinAuto
- **Learning:** الگوریتم 3+ trace مشابه، Pattern-based policy learning
- **Schemas:** تکمیل `vision_bbox`، `error_handlers`، `priority`

### ۲. 🆕 Event Bus Abstraction
- **جداسازی interface از پیاده‌سازی** — کد به interface وابسته است نه implementation
- **چند پیاده‌سازی:** InMemory (تست)، Redis Streams (تولید)، Kafka (آینده)
- **قرارداد publish/subscribe یکپارچه**
- **تضمین delivery و ordering**

> ⚠️ **وضعیت فعلی:** کامپوننت‌ها کار می‌کنند اما برخی ویژگی‌های مهم ندارند. Event system فعلی tightly coupled است.

## 📋 پیش‌نیازها و Setup

### چک‌لیست قبل از شروع

```bash
# ✅ فاز ۱۰ و ۱۱ تکمیل شده باشند
python -c "from aria.core.safety import get_safety_gate; print('Safety OK')"
python -c "from aria.core.brain import Brain; print('Brain OK')"
python -c "from aria.core.hand import get_hand; print('Hand OK')"
python -c "from aria.core.learning import get_learning_engine; print('Learning OK')"
```

### فایل‌های اصلی که تغییر می‌کنند

```
WorkFinder/
├── src/aria/
│   ├── core/
│   │   ├── brain/
│   │   │   ├── state.py            # + trace_id, execution_history
│   │   │   ├── graph.py            # + policy/skill expansion
│   │   │   └── nodes/
│   │   │       └── planner.py      # + active policy evaluation
│   │   ├── hand/
│   │   │   ├── uiref_resolver.py   # ← جدید
│   │   │   └── capability.py       # به‌روزرسانی
│   │   ├── eye/
│   │   │   └── uiref.py            # + vision_bbox
│   │   └── learning/
│   │       ├── skill_extractor.py  # + trace similarity
│   │       └── policy_learner.py   # + pattern learning
│   ├── adapters/
│   │   └── desktop/
│   │       └── adapter.py          # + PyWinAuto
│   └── models/
│       └── schemas/                # ← جدید (اختیاری)
└── config/
```

## 🔗 پروژه‌های مرجع این فاز

| پروژه | نوع | کاربرد |
|-------|-----|--------|
| **LangGraph** | 📖 Reference | State management patterns |
| **Stagehand** | 💡 Idea | Self-healing UIRef patterns |
| **pywinauto** | 📥 pip install | Windows desktop automation |

---

## گام ۱: تکمیل AgentState در Brain

### توضیح
اضافه کردن فیلدهای `trace_id` و `execution_history` که در مستندات خواسته شده اما پیاده‌سازی نشده.

### کارها
1. اضافه کردن `trace_id` به AgentState
2. اضافه کردن `execution_history` با مدل ExecutionRecord
3. به‌روزرسانی `create_initial_state`

### پرامپت Codex

```
Complete AgentState in src/aria/core/brain/state.py:

Reference: Docs/contracts-and-schemas.md section ExecutionState Schema

The current AgentState is missing:
1. trace_id - for correlating events across the trace
2. execution_history - list of all executed steps with results

```python
# Add these models and update AgentState:

from uuid import uuid4
from datetime import datetime
from typing import TypedDict, Annotated, Sequence, Any
from pydantic import BaseModel, Field

# NEW: ExecutionRecord model
class ExecutionRecord(BaseModel):
    """Record of a single step execution."""
    step_id: str
    capability: str
    parameters: dict[str, Any]
    started_at: datetime
    completed_at: datetime | None = None
    success: bool | None = None
    result: dict[str, Any] | None = None
    error: str | None = None
    retry_count: int = 0
    duration_ms: int | None = None
    
    # Safety info
    safety_decision: str | None = None
    risk_level: str | None = None
    
    # Observation info
    screenshot_ref: str | None = None
    observation_ref: str | None = None
    
    def mark_completed(
        self,
        success: bool,
        result: dict | None = None,
        error: str | None = None
    ) -> None:
        """Mark this execution as completed."""
        self.completed_at = datetime.utcnow()
        self.success = success
        self.result = result
        self.error = error
        
        if self.started_at and self.completed_at:
            self.duration_ms = int(
                (self.completed_at - self.started_at).total_seconds() * 1000
            )


# UPDATE: AgentState TypedDict
class AgentState(TypedDict):
    """
    Main state for ARIA agent.
    
    This is passed through the LangGraph and updated at each node.
    """
    # Session info
    session_id: str
    user_id: str
    domain: str  # job_apply, cursor, desktop
    
    # NEW: Trace ID for event correlation
    trace_id: str  # Unique ID for this execution trace
    
    # Task info
    goal: str
    task_status: TaskStatus
    
    # Plan
    plan: Plan | None
    
    # Observations
    current_observation: dict[str, Any] | None  # Latest from Eye
    observations_history: Annotated[Sequence[dict], add_messages]
    
    # NEW: Execution History
    execution_history: list[ExecutionRecord]  # All executed steps
    
    # Memory context
    memory_context: dict[str, Any] | None
    
    # HITL
    hitl_request: HITLRequest | None
    hitl_response: dict[str, Any] | None
    
    # Execution (current)
    last_action: dict[str, Any] | None
    last_result: dict[str, Any] | None
    
    # Error handling
    error: str | None
    retry_count: int
    
    # Metadata
    start_time: datetime
    last_update: datetime
    
    # NEW: Metrics
    total_steps_executed: int
    successful_steps: int
    failed_steps: int
    human_interventions: int


# UPDATE: create_initial_state function
def create_initial_state(
    session_id: str,
    user_id: str,
    goal: str,
    domain: str
) -> AgentState:
    """Create initial state for new task."""
    now = datetime.utcnow()
    
    return AgentState(
        session_id=session_id,
        user_id=user_id,
        domain=domain,
        goal=goal,
        
        # NEW: Generate trace_id
        trace_id=str(uuid4()),
        
        task_status=TaskStatus.PENDING,
        plan=None,
        current_observation=None,
        observations_history=[],
        
        # NEW: Initialize execution history
        execution_history=[],
        
        memory_context=None,
        hitl_request=None,
        hitl_response=None,
        last_action=None,
        last_result=None,
        error=None,
        retry_count=0,
        start_time=now,
        last_update=now,
        
        # NEW: Initialize metrics
        total_steps_executed=0,
        successful_steps=0,
        failed_steps=0,
        human_interventions=0,
    )


# Helper function to add execution record
def record_execution(
    state: AgentState,
    step_id: str,
    capability: str,
    parameters: dict
) -> ExecutionRecord:
    """Create and add execution record to state."""
    record = ExecutionRecord(
        step_id=step_id,
        capability=capability,
        parameters=parameters,
        started_at=datetime.utcnow()
    )
    state["execution_history"].append(record)
    state["total_steps_executed"] += 1
    return record
```

Also update src/aria/core/brain/nodes/executor.py to use execution_history:

```python
# In ExecutorNode.__call__, add recording:

from aria.core.brain.state import record_execution

async def __call__(self, state: AgentState) -> dict:
    plan = state["plan"]
    step = plan.current_step
    
    # Record execution start
    execution_record = record_execution(
        state,
        step_id=step.step_id,
        capability=step.capability,
        parameters=step.parameters
    )
    
    # ... existing execution code ...
    
    # After execution, update record
    execution_record.mark_completed(
        success=result.success,
        result=result.data,
        error=result.error
    )
    
    # Update metrics
    if result.success:
        state["successful_steps"] += 1
    else:
        state["failed_steps"] += 1
    
    # ... rest of existing code ...
```
```

---

## گام ۲: پیاده‌سازی Policy Evaluation فعال

### توضیح
در حال حاضر policies فقط در prompt قرار می‌گیرند. باید ارزیابی فعال policies قبل از اجرا پیاده‌سازی شود.

### کارها
1. PolicyEvaluator class
2. یکپارچه‌سازی در ExecutorNode
3. Policy actions (require_human, block, retry, etc.)

### پرامپت Codex

```
Implement active Policy Evaluation in src/aria/core/brain/policy_evaluator.py:

Reference: Docs/contracts-and-schemas.md section Policy Schema

Currently, policies are only included in prompts. We need active evaluation
that can block, require human confirmation, or modify actions.

```python
"""
Policy Evaluator for ARIA Brain.

Actively evaluates policies before action execution.
"""

from typing import Any, NamedTuple
from enum import Enum
from datetime import datetime

from aria.core.memory import SemanticMemory
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class PolicyAction(str, Enum):
    """Actions a policy can trigger."""
    ALLOW = "allow"              # Proceed normally
    REQUIRE_HUMAN = "require_human"  # Need human confirmation
    BLOCK = "block"              # Don't execute
    RETRY_DIFFERENT = "retry_different"  # Try different approach
    USE_SKILL = "use_skill"      # Use a specific skill instead
    ADD_CONSTRAINT = "add_constraint"  # Add constraint to execution


class PolicyMatch(NamedTuple):
    """Result of a policy match."""
    policy_id: str
    policy_name: str
    priority: int
    action: PolicyAction
    action_params: dict[str, Any]
    reason: str
    confidence: float


class PolicyEvaluator:
    """
    Evaluate policies before action execution.
    
    Policies are evaluated in priority order (high to low).
    First matching policy determines the action.
    """
    
    def __init__(self):
        self.semantic_memory = SemanticMemory()
        self._policy_cache: dict[str, list[dict]] = {}
        self._cache_ttl = 300  # 5 minutes
        self._cache_time: datetime | None = None
    
    async def evaluate(
        self,
        capability: str,
        parameters: dict[str, Any],
        context: dict[str, Any]
    ) -> PolicyMatch | None:
        """
        Evaluate all applicable policies for an action.
        
        Args:
            capability: The capability to execute
            parameters: Capability parameters
            context: Execution context (domain, page_type, etc.)
        
        Returns:
            PolicyMatch if a policy matches, None if no policies apply
        """
        # Get applicable policies
        policies = await self._get_policies(
            domain=context.get("domain"),
            capability=capability
        )
        
        if not policies:
            return None
        
        # Sort by priority (descending)
        policies = sorted(
            policies,
            key=lambda p: p.get("priority", 0),
            reverse=True
        )
        
        # Evaluate each policy
        for policy in policies:
            match = self._evaluate_policy(policy, capability, parameters, context)
            if match:
                logger.info(
                    "Policy matched",
                    policy_id=match.policy_id,
                    action=match.action.value,
                    capability=capability
                )
                return match
        
        return None
    
    async def _get_policies(
        self,
        domain: str | None,
        capability: str
    ) -> list[dict]:
        """Get policies applicable to domain/capability."""
        # Check cache
        cache_key = f"{domain or 'global'}:{capability}"
        
        if self._cache_time and (datetime.utcnow() - self._cache_time).seconds < self._cache_ttl:
            if cache_key in self._policy_cache:
                return self._policy_cache[cache_key]
        
        # Query semantic memory
        policies = []
        
        # Get global policies
        global_policies = await self.semantic_memory.get_policies(
            scope="global",
            capability=capability
        )
        policies.extend(global_policies)
        
        # Get domain-specific policies
        if domain:
            domain_policies = await self.semantic_memory.get_policies(
                scope=domain,
                capability=capability
            )
            policies.extend(domain_policies)
        
        # Cache results
        self._policy_cache[cache_key] = policies
        self._cache_time = datetime.utcnow()
        
        return policies
    
    def _evaluate_policy(
        self,
        policy: dict,
        capability: str,
        parameters: dict,
        context: dict
    ) -> PolicyMatch | None:
        """Evaluate single policy against context."""
        conditions = policy.get("conditions", [])
        
        # Check all conditions (AND logic)
        for condition in conditions:
            if not self._check_condition(condition, capability, parameters, context):
                return None
        
        # All conditions passed, policy matches
        action_str = policy.get("action", "allow")
        
        try:
            action = PolicyAction(action_str)
        except ValueError:
            action = PolicyAction.ALLOW
        
        return PolicyMatch(
            policy_id=policy.get("policy_id", "unknown"),
            policy_name=policy.get("name", "Unnamed Policy"),
            priority=policy.get("priority", 0),
            action=action,
            action_params=policy.get("action_params", {}),
            reason=policy.get("reason", "Policy condition matched"),
            confidence=policy.get("confidence", 1.0)
        )
    
    def _check_condition(
        self,
        condition: dict,
        capability: str,
        parameters: dict,
        context: dict
    ) -> bool:
        """Check if a single condition is met."""
        condition_type = condition.get("type")
        
        if condition_type == "capability_match":
            pattern = condition.get("pattern", "")
            return self._matches_pattern(capability, pattern)
        
        elif condition_type == "domain_match":
            domains = condition.get("domains", [])
            return context.get("domain") in domains
        
        elif condition_type == "parameter_contains":
            key = condition.get("key")
            value = condition.get("value")
            return key in parameters and value in str(parameters[key])
        
        elif condition_type == "context_equals":
            key = condition.get("key")
            value = condition.get("value")
            return context.get(key) == value
        
        elif condition_type == "risk_level":
            levels = condition.get("levels", [])
            return context.get("risk_level") in levels
        
        elif condition_type == "time_of_day":
            # Check if current time is in range
            from datetime import datetime
            now = datetime.now().hour
            start = condition.get("start_hour", 0)
            end = condition.get("end_hour", 24)
            return start <= now < end
        
        elif condition_type == "retry_count":
            max_retries = condition.get("max", 3)
            return context.get("retry_count", 0) >= max_retries
        
        # Unknown condition type - don't match
        return False
    
    def _matches_pattern(self, value: str, pattern: str) -> bool:
        """Check if value matches pattern (supports wildcards)."""
        import fnmatch
        return fnmatch.fnmatch(value, pattern)
    
    def clear_cache(self) -> None:
        """Clear policy cache."""
        self._policy_cache.clear()
        self._cache_time = None


# Singleton
_policy_evaluator: PolicyEvaluator | None = None


def get_policy_evaluator() -> PolicyEvaluator:
    """Get policy evaluator singleton."""
    global _policy_evaluator
    if _policy_evaluator is None:
        _policy_evaluator = PolicyEvaluator()
    return _policy_evaluator
```

Then integrate into src/aria/core/brain/nodes/executor.py:

```python
# Add import
from aria.core.brain.policy_evaluator import get_policy_evaluator, PolicyAction

# In ExecutorNode.__call__, add policy evaluation before execution:

async def __call__(self, state: AgentState) -> dict:
    plan = state["plan"]
    step = plan.current_step
    
    # Evaluate policies
    policy_evaluator = get_policy_evaluator()
    policy_match = await policy_evaluator.evaluate(
        capability=step.capability,
        parameters=step.parameters,
        context={
            "domain": state["domain"],
            "session_id": state["session_id"],
            "retry_count": step.retries,
            "risk_level": state.get("current_risk_level"),
        }
    )
    
    if policy_match:
        if policy_match.action == PolicyAction.BLOCK:
            step.status = StepStatus.SKIPPED
            step.error = f"Blocked by policy: {policy_match.reason}"
            plan.current_step_index += 1
            return {
                "plan": plan,
                "last_result": {"blocked_by_policy": policy_match.policy_id}
            }
        
        elif policy_match.action == PolicyAction.REQUIRE_HUMAN:
            return {
                "task_status": TaskStatus.WAITING_HUMAN,
                "hitl_request": HITLRequest(
                    request_id=str(uuid4()),
                    reason="policy_requires_human",
                    context={
                        "policy_id": policy_match.policy_id,
                        "policy_reason": policy_match.reason,
                        "capability": step.capability,
                        "parameters": step.parameters,
                    }
                )
            }
        
        elif policy_match.action == PolicyAction.USE_SKILL:
            skill_id = policy_match.action_params.get("skill_id")
            # TODO: Expand skill and execute
            pass
    
    # Continue with normal execution...
```
```

---

## گام ۳: پیاده‌سازی UIRefResolver

### توضیح
پیاده‌سازی resolver که locatorها را به ترتیب confidence امتحان می‌کند.

### کارها
1. UIRefResolver class
2. Multi-locator strategy
3. یکپارچه‌سازی با BrowserAdapter

### پرامپت Codex

```
Create UIRefResolver in src/aria/core/hand/uiref_resolver.py:

Reference: Docs/contracts-and-schemas.md section UIRef Schema
Reference: Stagehand self-healing patterns

The UIRef contains multiple locators with confidence scores.
The resolver should try them in order of confidence.

```python
"""
UIRef Resolver for ARIA Hand.

Resolves UIRefs to actual elements using multi-locator strategy.
Tries locators in order of confidence until one succeeds.
"""

from typing import Any, NamedTuple
from datetime import datetime

from aria.core.eye.uiref import UIRef, Locator, LocatorType
from aria.core.memory import SemanticMemory
from aria.utils.logging import get_logger
from aria.utils.events import EventEmitter, EventType

logger = get_logger(__name__)


class ResolveResult(NamedTuple):
    """Result of UIRef resolution."""
    success: bool
    element: Any | None  # Playwright element or coordinates
    locator_used: Locator | None
    all_tried: list[tuple[Locator, str]]  # (locator, error_or_success)
    resolution_time_ms: int


class UIRefResolver:
    """
    Resolve UIRefs to actual UI elements.
    
    Strategy:
    1. Sort locators by confidence (descending)
    2. Apply decay factor based on last success time
    3. Try each locator until one succeeds
    4. Update confidence based on result
    """
    
    def __init__(
        self,
        confidence_decay_days: int = 7,
        min_confidence: float = 0.1
    ):
        self.confidence_decay_days = confidence_decay_days
        self.min_confidence = min_confidence
        self.semantic_memory = SemanticMemory()
    
    async def resolve(
        self,
        uiref: UIRef | str,
        browser_page: Any,  # Playwright Page
        timeout_ms: int = 5000
    ) -> ResolveResult:
        """
        Resolve UIRef to element.
        
        Args:
            uiref: UIRef object or uiref_id string
            browser_page: Playwright page object
            timeout_ms: Timeout for each locator attempt
        
        Returns:
            ResolveResult with element if found
        """
        start_time = datetime.utcnow()
        
        # Load UIRef if string
        if isinstance(uiref, str):
            uiref_data = await self.semantic_memory.get_uiref(uiref)
            if not uiref_data:
                return ResolveResult(
                    success=False,
                    element=None,
                    locator_used=None,
                    all_tried=[],
                    resolution_time_ms=0
                )
            uiref = UIRef(**uiref_data)
        
        # Filter and sort locators
        active_locators = self._get_sorted_locators(uiref)
        
        if not active_locators:
            logger.warning(
                "No active locators for UIRef",
                uiref_id=uiref.uiref_id
            )
            return ResolveResult(
                success=False,
                element=None,
                locator_used=None,
                all_tried=[],
                resolution_time_ms=self._elapsed_ms(start_time)
            )
        
        # Try each locator
        tried = []
        
        for locator in active_locators:
            try:
                element = await self._try_locator(
                    browser_page,
                    locator,
                    timeout_ms
                )
                
                if element:
                    tried.append((locator, "success"))
                    
                    # Update locator confidence (success)
                    await self._update_confidence(uiref, locator, success=True)
                    
                    logger.info(
                        "UIRef resolved",
                        uiref_id=uiref.uiref_id,
                        locator_type=locator.type.value,
                        attempts=len(tried)
                    )
                    
                    return ResolveResult(
                        success=True,
                        element=element,
                        locator_used=locator,
                        all_tried=tried,
                        resolution_time_ms=self._elapsed_ms(start_time)
                    )
                else:
                    tried.append((locator, "not_found"))
                    
            except Exception as e:
                tried.append((locator, str(e)))
                logger.debug(
                    "Locator failed",
                    locator_type=locator.type.value,
                    error=str(e)
                )
        
        # All locators failed - update confidence for all
        for locator, _ in tried:
            await self._update_confidence(uiref, locator, success=False)
        
        logger.warning(
            "UIRef resolution failed",
            uiref_id=uiref.uiref_id,
            attempted=len(tried)
        )
        
        # Emit failure event for learning
        await EventEmitter.emit(
            EventType.HAND_EXECUTION_FAILED,
            {
                "error_type": "uiref_resolution_failed",
                "uiref_id": uiref.uiref_id,
                "attempted_locators": [
                    {"type": l.type.value, "result": r}
                    for l, r in tried
                ]
            }
        )
        
        return ResolveResult(
            success=False,
            element=None,
            locator_used=None,
            all_tried=tried,
            resolution_time_ms=self._elapsed_ms(start_time)
        )
    
    def _get_sorted_locators(self, uiref: UIRef) -> list[Locator]:
        """Get locators sorted by effective confidence."""
        now = datetime.utcnow()
        
        def effective_confidence(locator: Locator) -> float:
            base = locator.confidence
            
            # Apply decay based on last success
            if locator.last_success:
                try:
                    last = datetime.fromisoformat(locator.last_success)
                    days_since = (now - last).days
                    decay = max(0.5, 1 - (days_since / self.confidence_decay_days * 0.5))
                    base *= decay
                except:
                    pass
            
            return base
        
        # Filter out low confidence
        active = [
            l for l in uiref.locators
            if l.confidence >= self.min_confidence
        ]
        
        # Sort by effective confidence
        return sorted(active, key=effective_confidence, reverse=True)
    
    async def _try_locator(
        self,
        page: Any,
        locator: Locator,
        timeout_ms: int
    ) -> Any | None:
        """Try a single locator and return element if found."""
        try:
            if locator.type == LocatorType.CSS:
                element = page.locator(locator.value)
                await element.wait_for(timeout=timeout_ms, state="visible")
                return element
            
            elif locator.type == LocatorType.XPATH:
                element = page.locator(f"xpath={locator.value}")
                await element.wait_for(timeout=timeout_ms, state="visible")
                return element
            
            elif locator.type == LocatorType.TEXT:
                element = page.get_by_text(locator.value)
                await element.wait_for(timeout=timeout_ms, state="visible")
                return element
            
            elif locator.type == LocatorType.ROLE:
                # Parse role:name format
                parts = locator.value.split(":", 1)
                role = parts[0]
                name = parts[1] if len(parts) > 1 else None
                
                element = page.get_by_role(role, name=name)
                await element.wait_for(timeout=timeout_ms, state="visible")
                return element
            
            elif locator.type == LocatorType.ARIA_LABEL:
                element = page.get_by_label(locator.value)
                await element.wait_for(timeout=timeout_ms, state="visible")
                return element
            
            elif locator.type == LocatorType.VISION_BBOX:
                # Vision-based locator returns coordinates
                # Parse bbox format: "x,y,width,height"
                parts = locator.value.split(",")
                if len(parts) == 4:
                    x, y, w, h = map(int, parts)
                    return {
                        "type": "coordinates",
                        "x": x + w // 2,
                        "y": y + h // 2,
                        "bbox": {"x": x, "y": y, "width": w, "height": h}
                    }
                return None
            
            else:
                logger.warning(f"Unknown locator type: {locator.type}")
                return None
                
        except Exception as e:
            return None
    
    async def _update_confidence(
        self,
        uiref: UIRef,
        locator: Locator,
        success: bool
    ) -> None:
        """Update locator confidence based on result."""
        for l in uiref.locators:
            if l.type == locator.type and l.value == locator.value:
                if success:
                    l.confidence = min(1.0, l.confidence + 0.05)
                    l.last_success = datetime.utcnow().isoformat()
                else:
                    l.confidence = max(self.min_confidence, l.confidence - 0.1)
                break
        
        # Save updated UIRef
        await self.semantic_memory.add_uiref(
            uiref.uiref_id,
            uiref.model_dump(),
            uiref.description
        )
    
    def _elapsed_ms(self, start: datetime) -> int:
        """Calculate elapsed milliseconds."""
        return int((datetime.utcnow() - start).total_seconds() * 1000)


# Singleton
_uiref_resolver: UIRefResolver | None = None


def get_uiref_resolver() -> UIRefResolver:
    """Get UIRef resolver singleton."""
    global _uiref_resolver
    if _uiref_resolver is None:
        _uiref_resolver = UIRefResolver()
    return _uiref_resolver
```

Then integrate into src/aria/adapters/browser/adapter.py:

```python
# Add import
from aria.core.hand.uiref_resolver import get_uiref_resolver

# In BrowserAdapter, add method:

async def execute_with_uiref(
    self,
    capability: str,
    uiref_id: str,
    parameters: dict,
    context: dict
) -> CapabilityResult:
    """Execute capability using UIRef for element location."""
    
    resolver = get_uiref_resolver()
    
    # Resolve UIRef to element
    result = await resolver.resolve(
        uiref=uiref_id,
        browser_page=self._page,
        timeout_ms=parameters.get("timeout_ms", 5000)
    )
    
    if not result.success:
        return CapabilityResult(
            success=False,
            error=f"Failed to resolve UIRef: {uiref_id}",
            data={
                "uiref_id": uiref_id,
                "attempted_locators": [
                    {"type": l.type.value, "result": r}
                    for l, r in result.all_tried
                ]
            }
        )
    
    # Use resolved element
    element = result.element
    
    if capability == "web.click":
        if isinstance(element, dict) and element.get("type") == "coordinates":
            # Vision-based coordinates
            await self._page.mouse.click(element["x"], element["y"])
        else:
            await element.click()
        return CapabilityResult(success=True)
    
    elif capability == "web.fill":
        value = parameters.get("value", "")
        await element.fill(value)
        return CapabilityResult(success=True)
    
    # ... other capabilities
    
    return CapabilityResult(
        success=False,
        error=f"Unknown capability: {capability}"
    )
```
```

---

## گام ۴: اضافه کردن PyWinAuto به DesktopAdapter

### توضیح
در حال حاضر فقط از PyAutoGUI استفاده می‌شود. PyWinAuto برای Windows automation پیشرفته‌تر لازم است.

### کارها
1. اضافه کردن PyWinAuto support
2. Window management
3. UI Automation integration

### پرامپت Codex

```
Add PyWinAuto support to src/aria/adapters/desktop/adapter.py:

Reference: pywinauto documentation

Currently only PyAutoGUI is used. Add PyWinAuto for:
- Window management
- UI element inspection
- Accessibility-based automation

```python
# Add to imports
import platform

# Conditional import for Windows
if platform.system() == "Windows":
    try:
        from pywinauto import Application, Desktop
        from pywinauto.findwindows import ElementNotFoundError
        from pywinauto.controls.uiawrapper import UIAWrapper
        PYWINAUTO_AVAILABLE = True
    except ImportError:
        PYWINAUTO_AVAILABLE = False
else:
    PYWINAUTO_AVAILABLE = False

# Update DesktopAdapter class:

class DesktopAdapter(CapabilityAdapter):
    """
    Desktop automation adapter.
    
    Uses:
    - PyAutoGUI for cross-platform mouse/keyboard
    - PyWinAuto for Windows-specific UI automation
    """
    
    def __init__(self):
        super().__init__()
        self._pywinauto_app: Application | None = None
        self._active_window: UIAWrapper | None = None
    
    async def execute(
        self,
        capability: str,
        parameters: dict,
        context: dict
    ) -> CapabilityResult:
        """Execute desktop capability."""
        
        # Window management (PyWinAuto)
        if capability.startswith("desktop.window."):
            if not PYWINAUTO_AVAILABLE:
                return CapabilityResult(
                    success=False,
                    error="PyWinAuto not available (Windows only)"
                )
            return await self._execute_window_capability(capability, parameters)
        
        # UI element interaction (PyWinAuto)
        if capability.startswith("desktop.ui."):
            if not PYWINAUTO_AVAILABLE:
                return CapabilityResult(
                    success=False,
                    error="PyWinAuto not available (Windows only)"
                )
            return await self._execute_ui_capability(capability, parameters)
        
        # Basic input (PyAutoGUI - existing)
        return await self._execute_input_capability(capability, parameters)
    
    async def _execute_window_capability(
        self,
        capability: str,
        parameters: dict
    ) -> CapabilityResult:
        """Execute window management capability using PyWinAuto."""
        
        if capability == "desktop.window.find":
            title = parameters.get("title")
            class_name = parameters.get("class_name")
            
            try:
                if title:
                    app = Application(backend="uia").connect(title_re=f".*{title}.*")
                elif class_name:
                    app = Application(backend="uia").connect(class_name=class_name)
                else:
                    return CapabilityResult(
                        success=False,
                        error="Must specify title or class_name"
                    )
                
                self._pywinauto_app = app
                self._active_window = app.top_window()
                
                return CapabilityResult(
                    success=True,
                    data={
                        "window_title": self._active_window.window_text(),
                        "window_handle": self._active_window.handle
                    }
                )
                
            except ElementNotFoundError:
                return CapabilityResult(
                    success=False,
                    error=f"Window not found: {title or class_name}"
                )
        
        elif capability == "desktop.window.focus":
            if not self._active_window:
                return CapabilityResult(
                    success=False,
                    error="No active window. Call window.find first."
                )
            
            try:
                self._active_window.set_focus()
                return CapabilityResult(success=True)
            except Exception as e:
                return CapabilityResult(success=False, error=str(e))
        
        elif capability == "desktop.window.maximize":
            if not self._active_window:
                return CapabilityResult(
                    success=False,
                    error="No active window"
                )
            
            self._active_window.maximize()
            return CapabilityResult(success=True)
        
        elif capability == "desktop.window.minimize":
            if not self._active_window:
                return CapabilityResult(
                    success=False,
                    error="No active window"
                )
            
            self._active_window.minimize()
            return CapabilityResult(success=True)
        
        elif capability == "desktop.window.close":
            if not self._active_window:
                return CapabilityResult(
                    success=False,
                    error="No active window"
                )
            
            self._active_window.close()
            self._active_window = None
            return CapabilityResult(success=True)
        
        elif capability == "desktop.window.list":
            windows = Desktop(backend="uia").windows()
            
            return CapabilityResult(
                success=True,
                data={
                    "windows": [
                        {
                            "title": w.window_text(),
                            "handle": w.handle,
                            "visible": w.is_visible(),
                        }
                        for w in windows
                        if w.is_visible()
                    ]
                }
            )
        
        return CapabilityResult(
            success=False,
            error=f"Unknown window capability: {capability}"
        )
    
    async def _execute_ui_capability(
        self,
        capability: str,
        parameters: dict
    ) -> CapabilityResult:
        """Execute UI element capability using PyWinAuto."""
        
        if not self._active_window:
            return CapabilityResult(
                success=False,
                error="No active window. Call window.find first."
            )
        
        if capability == "desktop.ui.find_element":
            # Find element by various criteria
            auto_id = parameters.get("automation_id")
            control_type = parameters.get("control_type")
            name = parameters.get("name")
            
            try:
                criteria = {}
                if auto_id:
                    criteria["auto_id"] = auto_id
                if control_type:
                    criteria["control_type"] = control_type
                if name:
                    criteria["title"] = name
                
                element = self._active_window.child_window(**criteria)
                element.wait("visible", timeout=5)
                
                return CapabilityResult(
                    success=True,
                    data={
                        "element_name": element.window_text(),
                        "control_type": element.element_info.control_type,
                        "rectangle": element.rectangle()._asdict(),
                    }
                )
                
            except Exception as e:
                return CapabilityResult(
                    success=False,
                    error=f"Element not found: {str(e)}"
                )
        
        elif capability == "desktop.ui.click_element":
            auto_id = parameters.get("automation_id")
            name = parameters.get("name")
            
            try:
                criteria = {}
                if auto_id:
                    criteria["auto_id"] = auto_id
                if name:
                    criteria["title"] = name
                
                element = self._active_window.child_window(**criteria)
                element.click_input()
                
                return CapabilityResult(success=True)
                
            except Exception as e:
                return CapabilityResult(
                    success=False,
                    error=str(e)
                )
        
        elif capability == "desktop.ui.type_in_element":
            auto_id = parameters.get("automation_id")
            name = parameters.get("name")
            text = parameters.get("text", "")
            
            try:
                criteria = {}
                if auto_id:
                    criteria["auto_id"] = auto_id
                if name:
                    criteria["title"] = name
                
                element = self._active_window.child_window(**criteria)
                element.type_keys(text, with_spaces=True)
                
                return CapabilityResult(success=True)
                
            except Exception as e:
                return CapabilityResult(
                    success=False,
                    error=str(e)
                )
        
        elif capability == "desktop.ui.get_tree":
            # Get UI element tree for inspection
            try:
                def element_to_dict(element, depth=0, max_depth=3):
                    if depth > max_depth:
                        return None
                    
                    return {
                        "name": element.window_text(),
                        "control_type": element.element_info.control_type,
                        "automation_id": element.element_info.automation_id,
                        "children": [
                            element_to_dict(c, depth + 1, max_depth)
                            for c in element.children()
                        ] if depth < max_depth else []
                    }
                
                tree = element_to_dict(self._active_window)
                
                return CapabilityResult(
                    success=True,
                    data={"ui_tree": tree}
                )
                
            except Exception as e:
                return CapabilityResult(
                    success=False,
                    error=str(e)
                )
        
        return CapabilityResult(
            success=False,
            error=f"Unknown UI capability: {capability}"
        )
    
    async def _execute_input_capability(
        self,
        capability: str,
        parameters: dict
    ) -> CapabilityResult:
        """Execute basic input capability using PyAutoGUI (existing code)."""
        import pyautogui
        
        if capability == "desktop.click":
            x = parameters.get("x")
            y = parameters.get("y")
            button = parameters.get("button", "left")
            
            if x is not None and y is not None:
                pyautogui.click(x, y, button=button)
            else:
                pyautogui.click(button=button)
            
            return CapabilityResult(success=True)
        
        elif capability == "desktop.type":
            text = parameters.get("text", "")
            interval = parameters.get("interval", 0.05)
            
            pyautogui.write(text, interval=interval)
            return CapabilityResult(success=True)
        
        elif capability == "desktop.hotkey":
            keys = parameters.get("keys", [])
            pyautogui.hotkey(*keys)
            return CapabilityResult(success=True)
        
        elif capability == "desktop.screenshot":
            import io
            import base64
            
            screenshot = pyautogui.screenshot()
            buffer = io.BytesIO()
            screenshot.save(buffer, format="PNG")
            
            return CapabilityResult(
                success=True,
                data={
                    "image_base64": base64.b64encode(buffer.getvalue()).decode(),
                    "width": screenshot.width,
                    "height": screenshot.height
                }
            )
        
        elif capability == "desktop.move_mouse":
            x = parameters.get("x")
            y = parameters.get("y")
            duration = parameters.get("duration", 0.5)
            
            pyautogui.moveTo(x, y, duration=duration)
            return CapabilityResult(success=True)
        
        return CapabilityResult(
            success=False,
            error=f"Unknown input capability: {capability}"
        )
```
```

---

## گام ۵: تکمیل الگوریتم Trace Similarity در Learning

### توضیح
پیاده‌سازی کامل الگوریتم تشخیص 3+ trace مشابه برای استخراج skill.

### کارها
1. Trace signature computation
2. Similarity comparison
3. Pattern extraction from multiple traces

### پرامپت Codex

```
Complete trace similarity algorithm in src/aria/core/learning/skill_extractor.py:

Reference: Docs/learning-loop.md section 4.1

Currently, skills are extracted from single traces.
We need to wait for 3+ similar traces before extraction.

Add/update these methods:

```python
import hashlib
from collections import defaultdict
from datetime import datetime, timedelta

class SkillExtractor:
    def __init__(self):
        # ... existing init ...
        
        # Trace storage for similarity detection
        self._trace_store: dict[str, list[dict]] = defaultdict(list)
        self._trace_signatures: dict[str, str] = {}
        self._min_similar_traces = 3
        self._trace_retention_days = 30
    
    async def on_execution_event(self, event: EventEnvelope) -> None:
        """Handle execution events - collect into traces."""
        session_id = event.session_id
        
        # Collect events by session
        if session_id not in self._pending_traces:
            self._pending_traces[session_id] = []
        
        self._pending_traces[session_id].append(event)
        
        # Check if session completed
        if event.event_type == EventType.SESSION_ENDED:
            final_status = event.payload.get("final_status")
            
            if final_status == "completed":
                # Process completed trace
                await self._process_completed_trace(session_id)
    
    async def _process_completed_trace(self, session_id: str) -> None:
        """Process a completed trace for skill extraction."""
        events = self._pending_traces.pop(session_id, [])
        
        if len(events) < 3:  # Too short
            return
        
        # Build trace summary
        trace = self._build_trace_summary(events)
        
        # Compute signature
        signature = self._compute_trace_signature(trace)
        
        # Store trace
        self._trace_signatures[session_id] = signature
        self._trace_store[signature].append({
            "session_id": session_id,
            "trace": trace,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Check if we have enough similar traces
        similar_count = len(self._trace_store[signature])
        
        logger.info(
            "Trace stored for similarity",
            session_id=session_id,
            signature=signature[:8],
            similar_count=similar_count
        )
        
        if similar_count >= self._min_similar_traces:
            # Extract skill from similar traces
            skill = await self._extract_from_similar_traces(signature)
            
            if skill:
                # Clear stored traces for this signature
                self._trace_store[signature] = []
    
    def _compute_trace_signature(self, trace: dict) -> str:
        """
        Compute signature for trace comparison.
        
        Signature is based on:
        - Domain
        - Normalized goal (values replaced with placeholders)
        - Capability sequence
        """
        # Normalize goal
        goal = self._normalize_goal(trace.get("goal", ""))
        
        # Get capability sequence
        capabilities = [
            action.get("capability", "")
            for action in trace.get("actions", [])
        ]
        
        # Build signature parts
        parts = [
            trace.get("domain", ""),
            goal,
            "|".join(capabilities)
        ]
        
        # Hash for comparison
        sig_string = "::".join(parts)
        return hashlib.sha256(sig_string.encode()).hexdigest()[:16]
    
    def _normalize_goal(self, goal: str) -> str:
        """
        Normalize goal by replacing specific values with placeholders.
        
        "Apply to Software Engineer at Google" → "apply to JOB_TITLE at COMPANY"
        """
        import re
        
        normalized = goal.lower()
        
        # Replace URLs
        normalized = re.sub(r'https?://[^\s]+', 'URL', normalized)
        
        # Replace numbers
        normalized = re.sub(r'\d+', 'N', normalized)
        
        # Replace quoted strings
        normalized = re.sub(r'"[^"]*"', '"VALUE"', normalized)
        normalized = re.sub(r"'[^']*'", "'VALUE'", normalized)
        
        # Replace email-like patterns
        normalized = re.sub(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+', 'EMAIL', normalized)
        
        return normalized.strip()
    
    async def _extract_from_similar_traces(self, signature: str) -> Skill | None:
        """
        Extract skill from multiple similar traces.
        
        Analyzes common patterns and generalizes parameters.
        """
        stored = self._trace_store.get(signature, [])
        
        if len(stored) < self._min_similar_traces:
            return None
        
        traces = [s["trace"] for s in stored]
        
        logger.info(
            f"Extracting skill from {len(traces)} similar traces",
            signature=signature[:8]
        )
        
        # Find common action sequence
        common_actions = self._find_common_sequence(traces)
        
        if not common_actions:
            logger.warning("No common action sequence found")
            return None
        
        # Detect variable parameters
        parameters = self._detect_parameters(traces, common_actions)
        
        # Use LLM to generate skill definition
        skill_def = await self._generate_skill_definition(
            traces=traces,
            common_actions=common_actions,
            parameters=parameters
        )
        
        if not skill_def:
            return None
        
        # Create and save skill
        skill = Skill(
            skill_id=skill_def.get("skill_id", f"skill_{signature[:8]}"),
            name=skill_def.get("name", "Learned Skill"),
            description=skill_def.get("description", ""),
            domain=traces[0].get("domain", "general"),
            trigger=skill_def.get("trigger", ""),
            steps=skill_def.get("steps", common_actions),
            parameters=parameters
        )
        
        await self._save_skill(skill)
        
        return skill
    
    def _find_common_sequence(self, traces: list[dict]) -> list[dict]:
        """Find the common action sequence across all traces."""
        if not traces:
            return []
        
        # Get action sequences
        sequences = [
            [a.get("capability") for a in t.get("actions", [])]
            for t in traces
        ]
        
        # Find longest common subsequence
        common = sequences[0]
        
        for seq in sequences[1:]:
            common = self._lcs(common, seq)
        
        # Build action templates from common sequence
        actions = []
        for cap in common:
            # Find all instances of this capability across traces
            instances = []
            for trace in traces:
                for action in trace.get("actions", []):
                    if action.get("capability") == cap:
                        instances.append(action)
                        break
            
            # Create template (common parameters)
            if instances:
                actions.append({
                    "capability": cap,
                    "parameters_template": self._merge_parameters(instances)
                })
        
        return actions
    
    def _lcs(self, seq1: list, seq2: list) -> list:
        """Longest Common Subsequence."""
        m, n = len(seq1), len(seq2)
        dp = [[0] * (n + 1) for _ in range(m + 1)]
        
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if seq1[i-1] == seq2[j-1]:
                    dp[i][j] = dp[i-1][j-1] + 1
                else:
                    dp[i][j] = max(dp[i-1][j], dp[i][j-1])
        
        # Reconstruct LCS
        result = []
        i, j = m, n
        while i > 0 and j > 0:
            if seq1[i-1] == seq2[j-1]:
                result.append(seq1[i-1])
                i -= 1
                j -= 1
            elif dp[i-1][j] > dp[i][j-1]:
                i -= 1
            else:
                j -= 1
        
        return result[::-1]
    
    def _merge_parameters(self, instances: list[dict]) -> dict:
        """Merge parameters from multiple instances, detecting variables."""
        if not instances:
            return {}
        
        # Get all parameter keys
        all_keys = set()
        for inst in instances:
            all_keys.update(inst.get("parameters", {}).keys())
        
        merged = {}
        for key in all_keys:
            values = [
                inst.get("parameters", {}).get(key)
                for inst in instances
                if key in inst.get("parameters", {})
            ]
            
            # Check if all values are the same
            unique_values = set(str(v) for v in values)
            
            if len(unique_values) == 1:
                # Constant value
                merged[key] = values[0]
            else:
                # Variable - use placeholder
                merged[key] = f"${{{key}}}"
        
        return merged
    
    def _detect_parameters(
        self,
        traces: list[dict],
        common_actions: list[dict]
    ) -> list[str]:
        """Detect which values vary across traces (parameters)."""
        parameters = set()
        
        for action in common_actions:
            params = action.get("parameters_template", {})
            for key, value in params.items():
                if isinstance(value, str) and value.startswith("${"):
                    parameters.add(key)
        
        return list(parameters)
    
    async def _generate_skill_definition(
        self,
        traces: list[dict],
        common_actions: list[dict],
        parameters: list[str]
    ) -> dict | None:
        """Use LLM to generate skill definition."""
        prompt = f"""Analyze these {len(traces)} similar execution traces and create a reusable skill definition.

Common action sequence:
{common_actions}

Variable parameters detected:
{parameters}

Sample goals from traces:
{[t.get('goal', '') for t in traces[:3]]}

Create a skill definition with:
1. A clear, descriptive name
2. A description of what the skill does
3. A trigger phrase (when to use this skill)
4. The generalized steps

Output JSON:
{{
    "skill_id": "domain.action_name",
    "name": "Human-readable name",
    "description": "What this skill does",
    "trigger": "When user says X or wants to Y",
    "steps": [...],  // Use the common_actions with templates
    "parameters": [...]
}}
"""
        
        response = await self.llm.generate(
            [Message(role="user", content=prompt)],
            role=ModelRole.BRAIN,
            temperature=0.3
        )
        
        try:
            import json
            return json.loads(response.content)
        except:
            logger.warning("Failed to parse skill definition")
            return None
    
    def cleanup_old_traces(self) -> int:
        """Remove traces older than retention period."""
        cutoff = datetime.utcnow() - timedelta(days=self._trace_retention_days)
        removed = 0
        
        for signature in list(self._trace_store.keys()):
            self._trace_store[signature] = [
                t for t in self._trace_store[signature]
                if datetime.fromisoformat(t["timestamp"]) > cutoff
            ]
            
            if not self._trace_store[signature]:
                del self._trace_store[signature]
                removed += 1
        
        return removed
```
```

---

---

## گام ۶: 🆕 Event Bus Abstraction Layer

### توضیح

یکی از مهم‌ترین اصول معماری ARIA **جداسازی interface از پیاده‌سازی** در سیستم event است. این تضمین می‌کند که:
- تست‌ها می‌توانند از InMemory bus استفاده کنند (سریع، بدون وابستگی)
- تولید می‌تواند از Redis Streams استفاده کند (persistent، distributed)
- آینده می‌تواند به Kafka مهاجرت کند (بدون تغییر کد)

### اصول معماری

```
┌─────────────────────────────────────────────────────────┐
│                    Application Code                      │
│   (Brain, Hand, Eye, Learning, Observability)           │
└─────────────────────────┬───────────────────────────────┘
                          │ depends on
                          ▼
┌─────────────────────────────────────────────────────────┐
│               EventBus Interface (ABC)                   │
│   publish(topic, event) / subscribe(topic, handler)     │
└─────────────────────────┬───────────────────────────────┘
                          │ implemented by
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
    ┌──────────┐    ┌──────────┐    ┌──────────┐
    │ InMemory │    │  Redis   │    │  Kafka   │
    │   Bus    │    │ Streams  │    │ (future) │
    └──────────┘    └──────────┘    └──────────┘
```

### کارها
1. تعریف `EventBus` abstract interface
2. پیاده‌سازی `InMemoryEventBus`
3. پیاده‌سازی `RedisStreamsEventBus`
4. Factory pattern برای انتخاب implementation
5. تضمین message ordering و delivery guarantees
6. Dead letter queue برای failed events

### پرامپت Codex

```
Create Event Bus Abstraction Layer in src/aria/events/bus/:

Reference: Enterprise Integration Patterns - Event-Driven Architecture
Reference: Redis Streams documentation

The current event system is tightly coupled. Create an abstraction
that allows swapping implementations without code changes.

Key Requirements:
1. Topic-based publish/subscribe
2. Event ordering guarantees (per-topic)
3. At-least-once delivery
4. Dead letter queue for failures
5. Backpressure handling
6. Graceful shutdown

```python
# src/aria/events/bus/__init__.py
"""
Event Bus Abstraction for ARIA.

Provides a unified interface for event publishing and subscription
with multiple backend implementations.
"""

from .interface import EventBus, EventEnvelope, DeliveryGuarantee
from .inmemory import InMemoryEventBus
from .redis_streams import RedisStreamsEventBus
from .factory import create_event_bus, EventBusConfig

__all__ = [
    "EventBus",
    "EventEnvelope", 
    "DeliveryGuarantee",
    "InMemoryEventBus",
    "RedisStreamsEventBus",
    "create_event_bus",
    "EventBusConfig",
]
```

```python
# src/aria/events/bus/interface.py
"""
Event Bus Interface - All implementations must follow this contract.
"""

from abc import ABC, abstractmethod
from typing import Any, Callable, Awaitable, TypeVar
from enum import Enum
from datetime import datetime
from pydantic import BaseModel, Field
from uuid import uuid4


class DeliveryGuarantee(str, Enum):
    """Event delivery guarantees."""
    AT_MOST_ONCE = "at_most_once"    # Fire and forget
    AT_LEAST_ONCE = "at_least_once"  # Retry until ack
    EXACTLY_ONCE = "exactly_once"     # Deduplication (expensive)


class EventEnvelope(BaseModel):
    """
    Standard envelope for all events.
    
    Every event is wrapped in this envelope before publishing.
    """
    # Identity
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    event_type: str
    
    # Routing
    topic: str
    partition_key: str | None = None  # For ordering within partition
    
    # Timing
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    scheduled_at: datetime | None = None  # For delayed delivery
    
    # Payload
    payload: dict[str, Any]
    
    # Metadata
    source: str  # Component that emitted (brain, hand, eye, etc.)
    trace_id: str | None = None  # For correlation
    session_id: str | None = None
    user_id: str | None = None
    
    # Delivery
    delivery_guarantee: DeliveryGuarantee = DeliveryGuarantee.AT_LEAST_ONCE
    retry_count: int = 0
    max_retries: int = 3
    
    # Schema
    schema_version: str = "1.0"


# Type alias for event handlers
EventHandler = Callable[[EventEnvelope], Awaitable[None]]


class SubscriptionHandle:
    """Handle returned when subscribing, used to unsubscribe."""
    
    def __init__(self, topic: str, handler_id: str):
        self.topic = topic
        self.handler_id = handler_id
        self._unsubscribe: Callable[[], Awaitable[None]] | None = None
    
    async def unsubscribe(self) -> None:
        """Unsubscribe this handler."""
        if self._unsubscribe:
            await self._unsubscribe()


class EventBus(ABC):
    """
    Abstract Event Bus Interface.
    
    All event bus implementations must implement this interface.
    This ensures code doesn't depend on specific implementations.
    """
    
    @abstractmethod
    async def start(self) -> None:
        """
        Start the event bus.
        
        Called once at application startup.
        Establishes connections, creates topics if needed.
        """
        pass
    
    @abstractmethod
    async def stop(self, timeout_seconds: float = 30.0) -> None:
        """
        Stop the event bus gracefully.
        
        - Stop accepting new events
        - Wait for in-flight events to complete (up to timeout)
        - Close connections
        """
        pass
    
    @abstractmethod
    async def publish(
        self,
        topic: str,
        event_type: str,
        payload: dict[str, Any],
        *,
        source: str,
        trace_id: str | None = None,
        session_id: str | None = None,
        user_id: str | None = None,
        partition_key: str | None = None,
        delivery_guarantee: DeliveryGuarantee = DeliveryGuarantee.AT_LEAST_ONCE,
        scheduled_at: datetime | None = None,
    ) -> str:
        """
        Publish an event to a topic.
        
        Args:
            topic: Target topic (e.g., "aria.execution", "aria.learning")
            event_type: Type of event (e.g., "step_completed", "skill_learned")
            payload: Event data
            source: Publishing component
            trace_id: Correlation ID for tracing
            session_id: Session ID if applicable
            user_id: User ID if applicable
            partition_key: Key for ordering (events with same key ordered)
            delivery_guarantee: Delivery semantics
            scheduled_at: For delayed delivery
        
        Returns:
            Event ID (for correlation/tracking)
        
        Raises:
            EventBusNotStartedError: If bus not started
            PublishTimeoutError: If publish times out
        """
        pass
    
    @abstractmethod
    async def subscribe(
        self,
        topic: str,
        handler: EventHandler,
        *,
        group: str | None = None,
        filter_event_types: list[str] | None = None,
    ) -> SubscriptionHandle:
        """
        Subscribe to events on a topic.
        
        Args:
            topic: Topic to subscribe to
            handler: Async function called for each event
            group: Consumer group (for load balancing)
            filter_event_types: Only receive these event types
        
        Returns:
            SubscriptionHandle for unsubscribing
        """
        pass
    
    @abstractmethod
    async def ack(self, event_id: str) -> None:
        """
        Acknowledge successful processing of an event.
        
        For AT_LEAST_ONCE delivery, unacked events will be redelivered.
        """
        pass
    
    @abstractmethod
    async def nack(
        self,
        event_id: str,
        *,
        requeue: bool = True,
        delay_seconds: float = 0,
    ) -> None:
        """
        Negative acknowledge - event processing failed.
        
        Args:
            event_id: Event that failed
            requeue: If True, event will be redelivered (up to max_retries)
            delay_seconds: Wait before redelivery
        """
        pass
    
    @abstractmethod
    async def get_dead_letters(
        self,
        topic: str,
        limit: int = 100,
    ) -> list[EventEnvelope]:
        """
        Get events that exceeded max retries.
        
        These events failed repeatedly and need manual intervention.
        """
        pass
    
    @property
    @abstractmethod
    def is_running(self) -> bool:
        """Whether the event bus is running."""
        pass
    
    @property
    @abstractmethod
    def metrics(self) -> dict[str, Any]:
        """
        Get event bus metrics.
        
        Returns:
            {
                "published_total": int,
                "delivered_total": int,
                "failed_total": int,
                "dead_letter_count": int,
                "pending_count": int,
                "topics": {
                    "topic_name": {
                        "published": int,
                        "subscribers": int,
                        "lag": int,
                    }
                }
            }
        """
        pass


class EventBusError(Exception):
    """Base exception for event bus errors."""
    pass


class EventBusNotStartedError(EventBusError):
    """Raised when trying to use bus before starting."""
    pass


class PublishTimeoutError(EventBusError):
    """Raised when publish operation times out."""
    pass


class SubscriptionError(EventBusError):
    """Raised when subscription fails."""
    pass
```

```python
# src/aria/events/bus/inmemory.py
"""
In-Memory Event Bus Implementation.

Used for:
- Unit tests
- Local development
- Single-process deployments

NOT suitable for:
- Production with multiple processes
- Persistent events (events lost on restart)
"""

import asyncio
from collections import defaultdict
from datetime import datetime
from typing import Any
from uuid import uuid4

from aria.utils.logging import get_logger
from .interface import (
    EventBus,
    EventEnvelope,
    EventHandler,
    SubscriptionHandle,
    DeliveryGuarantee,
    EventBusNotStartedError,
)

logger = get_logger(__name__)


class InMemoryEventBus(EventBus):
    """
    In-memory event bus for testing and single-process use.
    
    Features:
    - Async event delivery
    - Topic-based routing
    - Event type filtering
    - Retry with backoff
    - Dead letter queue
    """
    
    def __init__(
        self,
        max_queue_size: int = 10000,
        default_timeout: float = 30.0,
    ):
        self._max_queue_size = max_queue_size
        self._default_timeout = default_timeout
        
        # State
        self._running = False
        self._subscribers: dict[str, list[tuple[str, EventHandler, list[str] | None]]] = defaultdict(list)
        self._pending: dict[str, EventEnvelope] = {}
        self._dead_letters: dict[str, list[EventEnvelope]] = defaultdict(list)
        
        # Metrics
        self._published_total = 0
        self._delivered_total = 0
        self._failed_total = 0
        
        # Processing
        self._queue: asyncio.Queue[EventEnvelope] | None = None
        self._processor_task: asyncio.Task | None = None
    
    async def start(self) -> None:
        """Start the event bus."""
        if self._running:
            return
        
        self._queue = asyncio.Queue(maxsize=self._max_queue_size)
        self._processor_task = asyncio.create_task(self._process_events())
        self._running = True
        
        logger.info("InMemoryEventBus started")
    
    async def stop(self, timeout_seconds: float = 30.0) -> None:
        """Stop the event bus gracefully."""
        if not self._running:
            return
        
        self._running = False
        
        # Wait for queue to drain
        if self._queue and not self._queue.empty():
            try:
                await asyncio.wait_for(
                    self._queue.join(),
                    timeout=timeout_seconds
                )
            except asyncio.TimeoutError:
                logger.warning(
                    f"Event bus shutdown timed out, {self._queue.qsize()} events pending"
                )
        
        # Cancel processor
        if self._processor_task:
            self._processor_task.cancel()
            try:
                await self._processor_task
            except asyncio.CancelledError:
                pass
        
        logger.info("InMemoryEventBus stopped")
    
    async def publish(
        self,
        topic: str,
        event_type: str,
        payload: dict[str, Any],
        *,
        source: str,
        trace_id: str | None = None,
        session_id: str | None = None,
        user_id: str | None = None,
        partition_key: str | None = None,
        delivery_guarantee: DeliveryGuarantee = DeliveryGuarantee.AT_LEAST_ONCE,
        scheduled_at: datetime | None = None,
    ) -> str:
        """Publish an event."""
        if not self._running:
            raise EventBusNotStartedError("Event bus not started")
        
        envelope = EventEnvelope(
            event_type=event_type,
            topic=topic,
            partition_key=partition_key,
            payload=payload,
            source=source,
            trace_id=trace_id,
            session_id=session_id,
            user_id=user_id,
            delivery_guarantee=delivery_guarantee,
            scheduled_at=scheduled_at,
        )
        
        # Handle scheduled events
        if scheduled_at and scheduled_at > datetime.utcnow():
            delay = (scheduled_at - datetime.utcnow()).total_seconds()
            asyncio.create_task(self._delayed_publish(envelope, delay))
            return envelope.event_id
        
        # Queue for processing
        await self._queue.put(envelope)
        self._published_total += 1
        
        logger.debug(
            "Event published",
            event_id=envelope.event_id,
            topic=topic,
            event_type=event_type,
        )
        
        return envelope.event_id
    
    async def _delayed_publish(self, envelope: EventEnvelope, delay: float) -> None:
        """Publish event after delay."""
        await asyncio.sleep(delay)
        if self._running and self._queue:
            await self._queue.put(envelope)
            self._published_total += 1
    
    async def subscribe(
        self,
        topic: str,
        handler: EventHandler,
        *,
        group: str | None = None,
        filter_event_types: list[str] | None = None,
    ) -> SubscriptionHandle:
        """Subscribe to a topic."""
        handler_id = str(uuid4())
        
        self._subscribers[topic].append((handler_id, handler, filter_event_types))
        
        handle = SubscriptionHandle(topic, handler_id)
        handle._unsubscribe = lambda: self._unsubscribe(topic, handler_id)
        
        logger.debug(
            "Subscribed to topic",
            topic=topic,
            handler_id=handler_id,
            filter=filter_event_types,
        )
        
        return handle
    
    async def _unsubscribe(self, topic: str, handler_id: str) -> None:
        """Remove a subscription."""
        self._subscribers[topic] = [
            (hid, h, f) for hid, h, f in self._subscribers[topic]
            if hid != handler_id
        ]
    
    async def ack(self, event_id: str) -> None:
        """Acknowledge event processing."""
        if event_id in self._pending:
            del self._pending[event_id]
            self._delivered_total += 1
    
    async def nack(
        self,
        event_id: str,
        *,
        requeue: bool = True,
        delay_seconds: float = 0,
    ) -> None:
        """Negative acknowledge."""
        envelope = self._pending.pop(event_id, None)
        
        if not envelope:
            return
        
        if not requeue or envelope.retry_count >= envelope.max_retries:
            # Move to dead letter queue
            self._dead_letters[envelope.topic].append(envelope)
            self._failed_total += 1
            logger.warning(
                "Event moved to dead letter queue",
                event_id=event_id,
                topic=envelope.topic,
                retries=envelope.retry_count,
            )
            return
        
        # Increment retry count and requeue
        envelope.retry_count += 1
        
        if delay_seconds > 0:
            asyncio.create_task(self._delayed_publish(envelope, delay_seconds))
        else:
            await self._queue.put(envelope)
    
    async def get_dead_letters(
        self,
        topic: str,
        limit: int = 100,
    ) -> list[EventEnvelope]:
        """Get dead letter events."""
        return self._dead_letters.get(topic, [])[:limit]
    
    async def _process_events(self) -> None:
        """Background task to process events."""
        while self._running:
            try:
                envelope = await asyncio.wait_for(
                    self._queue.get(),
                    timeout=1.0
                )
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break
            
            try:
                await self._deliver_event(envelope)
            except Exception as e:
                logger.error(
                    "Error delivering event",
                    event_id=envelope.event_id,
                    error=str(e),
                )
                await self.nack(envelope.event_id, delay_seconds=1.0)
            finally:
                self._queue.task_done()
    
    async def _deliver_event(self, envelope: EventEnvelope) -> None:
        """Deliver event to all matching subscribers."""
        subscribers = self._subscribers.get(envelope.topic, [])
        
        if not subscribers:
            # No subscribers - auto-ack for AT_LEAST_ONCE
            if envelope.delivery_guarantee == DeliveryGuarantee.AT_LEAST_ONCE:
                self._delivered_total += 1
            return
        
        # Track pending for AT_LEAST_ONCE
        if envelope.delivery_guarantee == DeliveryGuarantee.AT_LEAST_ONCE:
            self._pending[envelope.event_id] = envelope
        
        # Deliver to all matching subscribers
        for handler_id, handler, filter_types in subscribers:
            # Check filter
            if filter_types and envelope.event_type not in filter_types:
                continue
            
            try:
                await handler(envelope)
                
                # Auto-ack for AT_MOST_ONCE
                if envelope.delivery_guarantee == DeliveryGuarantee.AT_MOST_ONCE:
                    self._delivered_total += 1
                    
            except Exception as e:
                logger.error(
                    "Handler error",
                    handler_id=handler_id,
                    event_id=envelope.event_id,
                    error=str(e),
                )
    
    @property
    def is_running(self) -> bool:
        return self._running
    
    @property
    def metrics(self) -> dict[str, Any]:
        return {
            "published_total": self._published_total,
            "delivered_total": self._delivered_total,
            "failed_total": self._failed_total,
            "dead_letter_count": sum(len(dl) for dl in self._dead_letters.values()),
            "pending_count": len(self._pending),
            "queue_size": self._queue.qsize() if self._queue else 0,
            "topics": {
                topic: {
                    "subscribers": len(subs),
                }
                for topic, subs in self._subscribers.items()
            }
        }
```

```python
# src/aria/events/bus/redis_streams.py
"""
Redis Streams Event Bus Implementation.

Used for:
- Production deployments
- Multi-process setups
- Persistent events

Features:
- Persistent storage
- Consumer groups for load balancing
- Automatic message acknowledgment
- Dead letter handling via pending entries
"""

import asyncio
import json
from datetime import datetime
from typing import Any
from uuid import uuid4

import redis.asyncio as redis
from redis.exceptions import ResponseError

from aria.utils.logging import get_logger
from .interface import (
    EventBus,
    EventEnvelope,
    EventHandler,
    SubscriptionHandle,
    DeliveryGuarantee,
    EventBusNotStartedError,
)

logger = get_logger(__name__)


class RedisStreamsEventBus(EventBus):
    """
    Redis Streams-based event bus for production use.
    
    Features:
    - Persistent events (survive restarts)
    - Consumer groups (load balancing)
    - Automatic pending message handling
    - Stream trimming (prevent unbounded growth)
    """
    
    def __init__(
        self,
        redis_url: str = "redis://localhost:6379",
        consumer_name: str | None = None,
        max_stream_length: int = 100000,
        claim_pending_after_ms: int = 60000,
    ):
        self._redis_url = redis_url
        self._consumer_name = consumer_name or f"consumer-{uuid4().hex[:8]}"
        self._max_stream_length = max_stream_length
        self._claim_pending_after_ms = claim_pending_after_ms
        
        # State
        self._running = False
        self._redis: redis.Redis | None = None
        self._subscribers: dict[str, list[tuple[str, EventHandler, str, list[str] | None]]] = {}
        self._consumer_tasks: list[asyncio.Task] = []
        
        # Metrics
        self._published_total = 0
        self._delivered_total = 0
        self._failed_total = 0
    
    async def start(self) -> None:
        """Start the event bus."""
        if self._running:
            return
        
        self._redis = redis.from_url(self._redis_url, decode_responses=True)
        
        # Test connection
        await self._redis.ping()
        
        self._running = True
        logger.info("RedisStreamsEventBus started", redis_url=self._redis_url)
    
    async def stop(self, timeout_seconds: float = 30.0) -> None:
        """Stop the event bus gracefully."""
        if not self._running:
            return
        
        self._running = False
        
        # Cancel consumer tasks
        for task in self._consumer_tasks:
            task.cancel()
        
        if self._consumer_tasks:
            await asyncio.gather(*self._consumer_tasks, return_exceptions=True)
        
        # Close Redis connection
        if self._redis:
            await self._redis.close()
        
        logger.info("RedisStreamsEventBus stopped")
    
    async def publish(
        self,
        topic: str,
        event_type: str,
        payload: dict[str, Any],
        *,
        source: str,
        trace_id: str | None = None,
        session_id: str | None = None,
        user_id: str | None = None,
        partition_key: str | None = None,
        delivery_guarantee: DeliveryGuarantee = DeliveryGuarantee.AT_LEAST_ONCE,
        scheduled_at: datetime | None = None,
    ) -> str:
        """Publish event to Redis Stream."""
        if not self._running or not self._redis:
            raise EventBusNotStartedError("Event bus not started")
        
        envelope = EventEnvelope(
            event_type=event_type,
            topic=topic,
            partition_key=partition_key,
            payload=payload,
            source=source,
            trace_id=trace_id,
            session_id=session_id,
            user_id=user_id,
            delivery_guarantee=delivery_guarantee,
            scheduled_at=scheduled_at,
        )
        
        # Handle scheduled events
        if scheduled_at and scheduled_at > datetime.utcnow():
            delay = (scheduled_at - datetime.utcnow()).total_seconds()
            # Store in sorted set for scheduled delivery
            await self._redis.zadd(
                f"aria:scheduled:{topic}",
                {envelope.model_dump_json(): scheduled_at.timestamp()}
            )
            return envelope.event_id
        
        # Publish to stream
        stream_key = f"aria:stream:{topic}"
        
        await self._redis.xadd(
            stream_key,
            {"data": envelope.model_dump_json()},
            maxlen=self._max_stream_length,
            approximate=True,
        )
        
        self._published_total += 1
        
        logger.debug(
            "Event published to Redis",
            event_id=envelope.event_id,
            topic=topic,
            stream=stream_key,
        )
        
        return envelope.event_id
    
    async def subscribe(
        self,
        topic: str,
        handler: EventHandler,
        *,
        group: str | None = None,
        filter_event_types: list[str] | None = None,
    ) -> SubscriptionHandle:
        """Subscribe to Redis Stream."""
        if not self._running or not self._redis:
            raise EventBusNotStartedError("Event bus not started")
        
        stream_key = f"aria:stream:{topic}"
        group_name = group or f"aria-{topic}"
        handler_id = str(uuid4())
        
        # Create consumer group if needed
        try:
            await self._redis.xgroup_create(
                stream_key,
                group_name,
                id="0",
                mkstream=True,
            )
        except ResponseError as e:
            if "BUSYGROUP" not in str(e):
                raise
        
        # Store subscription
        if topic not in self._subscribers:
            self._subscribers[topic] = []
        
        self._subscribers[topic].append(
            (handler_id, handler, group_name, filter_event_types)
        )
        
        # Start consumer task
        task = asyncio.create_task(
            self._consume_stream(stream_key, group_name, handler_id, handler, filter_event_types)
        )
        self._consumer_tasks.append(task)
        
        handle = SubscriptionHandle(topic, handler_id)
        handle._unsubscribe = lambda: self._unsubscribe(topic, handler_id, task)
        
        logger.info(
            "Subscribed to Redis Stream",
            topic=topic,
            group=group_name,
            consumer=self._consumer_name,
        )
        
        return handle
    
    async def _unsubscribe(
        self,
        topic: str,
        handler_id: str,
        task: asyncio.Task
    ) -> None:
        """Remove subscription."""
        if topic in self._subscribers:
            self._subscribers[topic] = [
                s for s in self._subscribers[topic]
                if s[0] != handler_id
            ]
        
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
    
    async def _consume_stream(
        self,
        stream_key: str,
        group_name: str,
        handler_id: str,
        handler: EventHandler,
        filter_types: list[str] | None,
    ) -> None:
        """Consumer loop for a stream."""
        while self._running:
            try:
                # First, claim any pending messages that have been idle too long
                await self._claim_pending_messages(
                    stream_key, group_name, handler, filter_types
                )
                
                # Read new messages
                messages = await self._redis.xreadgroup(
                    group_name,
                    self._consumer_name,
                    {stream_key: ">"},
                    count=10,
                    block=1000,
                )
                
                for stream, entries in messages:
                    for entry_id, data in entries:
                        try:
                            envelope = EventEnvelope.model_validate_json(data["data"])
                            
                            # Check filter
                            if filter_types and envelope.event_type not in filter_types:
                                await self._redis.xack(stream_key, group_name, entry_id)
                                continue
                            
                            # Call handler
                            await handler(envelope)
                            
                            # Acknowledge
                            await self._redis.xack(stream_key, group_name, entry_id)
                            self._delivered_total += 1
                            
                        except Exception as e:
                            logger.error(
                                "Handler error",
                                stream=stream_key,
                                entry_id=entry_id,
                                error=str(e),
                            )
                            # Message stays pending for retry
                            
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Consumer error", error=str(e))
                await asyncio.sleep(1)
    
    async def _claim_pending_messages(
        self,
        stream_key: str,
        group_name: str,
        handler: EventHandler,
        filter_types: list[str] | None,
    ) -> None:
        """Claim and process messages that have been pending too long."""
        try:
            # Get pending entries
            pending = await self._redis.xpending_range(
                stream_key,
                group_name,
                min="-",
                max="+",
                count=10,
            )
            
            for entry in pending:
                entry_id = entry["message_id"]
                idle_time = entry["time_since_delivered"]
                delivery_count = entry["times_delivered"]
                
                # Claim if idle too long
                if idle_time > self._claim_pending_after_ms:
                    claimed = await self._redis.xclaim(
                        stream_key,
                        group_name,
                        self._consumer_name,
                        self._claim_pending_after_ms,
                        [entry_id],
                    )
                    
                    for msg_id, data in claimed:
                        if delivery_count > 3:
                            # Move to dead letter
                            await self._redis.xadd(
                                f"{stream_key}:dead",
                                data,
                            )
                            await self._redis.xack(stream_key, group_name, msg_id)
                            self._failed_total += 1
                            continue
                        
                        # Try to process
                        try:
                            envelope = EventEnvelope.model_validate_json(data["data"])
                            
                            if filter_types and envelope.event_type not in filter_types:
                                await self._redis.xack(stream_key, group_name, msg_id)
                                continue
                            
                            await handler(envelope)
                            await self._redis.xack(stream_key, group_name, msg_id)
                            self._delivered_total += 1
                            
                        except Exception as e:
                            logger.warning(
                                "Retry failed",
                                entry_id=msg_id,
                                attempt=delivery_count,
                                error=str(e),
                            )
                            
        except Exception as e:
            logger.error("Error claiming pending", error=str(e))
    
    async def ack(self, event_id: str) -> None:
        """Manual ack (usually automatic)."""
        pass  # Handled in consumer loop
    
    async def nack(
        self,
        event_id: str,
        *,
        requeue: bool = True,
        delay_seconds: float = 0,
    ) -> None:
        """Nack not directly supported - message stays pending."""
        pass
    
    async def get_dead_letters(
        self,
        topic: str,
        limit: int = 100,
    ) -> list[EventEnvelope]:
        """Get dead letter events."""
        if not self._redis:
            return []
        
        stream_key = f"aria:stream:{topic}:dead"
        
        messages = await self._redis.xrange(stream_key, count=limit)
        
        result = []
        for msg_id, data in messages:
            try:
                envelope = EventEnvelope.model_validate_json(data["data"])
                result.append(envelope)
            except:
                pass
        
        return result
    
    @property
    def is_running(self) -> bool:
        return self._running
    
    @property
    def metrics(self) -> dict[str, Any]:
        return {
            "published_total": self._published_total,
            "delivered_total": self._delivered_total,
            "failed_total": self._failed_total,
            "consumer_name": self._consumer_name,
            "active_subscriptions": sum(len(s) for s in self._subscribers.values()),
        }
```

```python
# src/aria/events/bus/factory.py
"""
Event Bus Factory - Creates the appropriate implementation.
"""

from typing import Literal
from pydantic import BaseModel
from pydantic_settings import BaseSettings

from .interface import EventBus
from .inmemory import InMemoryEventBus
from .redis_streams import RedisStreamsEventBus


class EventBusConfig(BaseSettings):
    """Event bus configuration from environment."""
    
    # Which implementation to use
    EVENTBUS_TYPE: Literal["inmemory", "redis"] = "inmemory"
    
    # Redis settings
    REDIS_URL: str = "redis://localhost:6379"
    EVENTBUS_CONSUMER_NAME: str | None = None
    EVENTBUS_MAX_STREAM_LENGTH: int = 100000
    
    # InMemory settings
    EVENTBUS_MAX_QUEUE_SIZE: int = 10000
    
    class Config:
        env_prefix = ""


def create_event_bus(config: EventBusConfig | None = None) -> EventBus:
    """
    Create event bus based on configuration.
    
    Usage:
        # From environment
        bus = create_event_bus()
        
        # Explicit config
        config = EventBusConfig(EVENTBUS_TYPE="redis")
        bus = create_event_bus(config)
    """
    if config is None:
        config = EventBusConfig()
    
    if config.EVENTBUS_TYPE == "redis":
        return RedisStreamsEventBus(
            redis_url=config.REDIS_URL,
            consumer_name=config.EVENTBUS_CONSUMER_NAME,
            max_stream_length=config.EVENTBUS_MAX_STREAM_LENGTH,
        )
    else:
        return InMemoryEventBus(
            max_queue_size=config.EVENTBUS_MAX_QUEUE_SIZE,
        )


# Global singleton
_event_bus: EventBus | None = None


async def get_event_bus() -> EventBus:
    """
    Get the global event bus instance.
    
    Creates and starts bus on first call.
    """
    global _event_bus
    
    if _event_bus is None:
        _event_bus = create_event_bus()
        await _event_bus.start()
    
    return _event_bus


async def shutdown_event_bus() -> None:
    """Shutdown the global event bus."""
    global _event_bus
    
    if _event_bus:
        await _event_bus.stop()
        _event_bus = None
```

Also update existing code to use the new abstraction:

```python
# Update src/aria/utils/events.py to use EventBus

from aria.events.bus import get_event_bus, EventEnvelope

class EventEmitter:
    """Updated to use EventBus abstraction."""
    
    @staticmethod
    async def emit(
        event_type: str,
        payload: dict,
        *,
        source: str = "unknown",
        trace_id: str | None = None,
        session_id: str | None = None,
    ) -> str:
        """Emit an event through the event bus."""
        bus = await get_event_bus()
        
        # Determine topic from event type
        topic = EventEmitter._event_type_to_topic(event_type)
        
        return await bus.publish(
            topic=topic,
            event_type=event_type,
            payload=payload,
            source=source,
            trace_id=trace_id,
            session_id=session_id,
        )
    
    @staticmethod
    def _event_type_to_topic(event_type: str) -> str:
        """Map event type to topic."""
        if event_type.startswith("brain."):
            return "aria.brain"
        elif event_type.startswith("hand."):
            return "aria.hand"
        elif event_type.startswith("eye."):
            return "aria.eye"
        elif event_type.startswith("learning."):
            return "aria.learning"
        elif event_type.startswith("safety."):
            return "aria.safety"
        else:
            return "aria.general"
```
```

---

## گام ۷: تست Event Bus

### پرامپت Codex

```
Create tests for Event Bus in tests/unit/events/test_event_bus.py:

```python
"""Tests for Event Bus implementations."""

import asyncio
import pytest
from datetime import datetime, timedelta

from aria.events.bus import (
    InMemoryEventBus,
    EventEnvelope,
    DeliveryGuarantee,
)


@pytest.fixture
async def event_bus():
    """Create and start an in-memory event bus."""
    bus = InMemoryEventBus()
    await bus.start()
    yield bus
    await bus.stop()


class TestInMemoryEventBus:
    """Tests for InMemoryEventBus."""
    
    async def test_publish_and_subscribe(self, event_bus):
        """Test basic publish/subscribe flow."""
        received = []
        
        async def handler(event: EventEnvelope):
            received.append(event)
            await event_bus.ack(event.event_id)
        
        await event_bus.subscribe("test-topic", handler)
        
        event_id = await event_bus.publish(
            topic="test-topic",
            event_type="test.event",
            payload={"key": "value"},
            source="test",
        )
        
        # Wait for delivery
        await asyncio.sleep(0.1)
        
        assert len(received) == 1
        assert received[0].event_id == event_id
        assert received[0].payload == {"key": "value"}
    
    async def test_event_type_filtering(self, event_bus):
        """Test filtering by event type."""
        received = []
        
        async def handler(event: EventEnvelope):
            received.append(event)
            await event_bus.ack(event.event_id)
        
        await event_bus.subscribe(
            "test-topic",
            handler,
            filter_event_types=["wanted.event"]
        )
        
        # Publish unwanted event
        await event_bus.publish(
            topic="test-topic",
            event_type="unwanted.event",
            payload={},
            source="test",
        )
        
        # Publish wanted event
        await event_bus.publish(
            topic="test-topic",
            event_type="wanted.event",
            payload={"data": "important"},
            source="test",
        )
        
        await asyncio.sleep(0.1)
        
        assert len(received) == 1
        assert received[0].event_type == "wanted.event"
    
    async def test_retry_on_nack(self, event_bus):
        """Test that nacked events are retried."""
        attempts = []
        
        async def handler(event: EventEnvelope):
            attempts.append(event.retry_count)
            if event.retry_count < 2:
                await event_bus.nack(event.event_id, delay_seconds=0.05)
            else:
                await event_bus.ack(event.event_id)
        
        await event_bus.subscribe("test-topic", handler)
        
        await event_bus.publish(
            topic="test-topic",
            event_type="test.retry",
            payload={},
            source="test",
        )
        
        await asyncio.sleep(0.5)
        
        assert attempts == [0, 1, 2]
    
    async def test_dead_letter_after_max_retries(self, event_bus):
        """Test that events go to DLQ after max retries."""
        async def failing_handler(event: EventEnvelope):
            await event_bus.nack(event.event_id, delay_seconds=0)
        
        await event_bus.subscribe("test-topic", failing_handler)
        
        await event_bus.publish(
            topic="test-topic",
            event_type="test.fail",
            payload={"will": "fail"},
            source="test",
            delivery_guarantee=DeliveryGuarantee.AT_LEAST_ONCE,
        )
        
        # Wait for retries
        await asyncio.sleep(0.5)
        
        dead_letters = await event_bus.get_dead_letters("test-topic")
        assert len(dead_letters) == 1
        assert dead_letters[0].payload == {"will": "fail"}
    
    async def test_metrics(self, event_bus):
        """Test metrics tracking."""
        async def handler(event: EventEnvelope):
            await event_bus.ack(event.event_id)
        
        await event_bus.subscribe("metrics-topic", handler)
        
        for i in range(5):
            await event_bus.publish(
                topic="metrics-topic",
                event_type="test.metric",
                payload={"i": i},
                source="test",
            )
        
        await asyncio.sleep(0.2)
        
        metrics = event_bus.metrics
        assert metrics["published_total"] == 5
        assert metrics["delivered_total"] == 5
    
    async def test_graceful_shutdown(self, event_bus):
        """Test that shutdown waits for pending events."""
        processed = []
        
        async def slow_handler(event: EventEnvelope):
            await asyncio.sleep(0.1)
            processed.append(event.event_id)
            await event_bus.ack(event.event_id)
        
        await event_bus.subscribe("slow-topic", slow_handler)
        
        # Publish multiple events
        for i in range(3):
            await event_bus.publish(
                topic="slow-topic",
                event_type="test.slow",
                payload={"i": i},
                source="test",
            )
        
        # Stop should wait for processing
        await event_bus.stop(timeout_seconds=5.0)
        
        assert len(processed) == 3
```
```

---

## 🆕 بخش ۸: Graceful Degradation — کاهش تدریجی در خطا

### 🎯 هدف این بخش

وقتی یک dependency از دسترس خارج می‌شود (Redis، Ollama، API)، سیستم نباید **crash** کند. باید:
- به حالت **degraded** برود
- عملکرد اصلی را **حفظ کند**
- کاربر را **مطلع کند**
- خودکار **بازیابی شود**

### اصول Graceful Degradation

```
┌─────────────────────────────────────────────────────────────────┐
│              Graceful Degradation Principles                     │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  1️⃣ HARD → SOFT DEPENDENCIES                                     │
│     ❌ if not redis: crash                                        │
│     ✅ if not redis: use_memory_fallback                          │
│                                                                   │
│  2️⃣ FAULT ISOLATION                                              │
│     یک سرویس معیوب نباید کل سیستم را خراب کند                   │
│                                                                   │
│  3️⃣ PARTIAL FUNCTIONALITY                                        │
│     بهتر است 70% کار کند تا 0%                                  │
│                                                                   │
│  4️⃣ TRANSPARENT STATUS                                           │
│     کاربر باید بداند سیستم در حالت محدود است                    │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

### گام ۹: Circuit Breaker Pattern

```
┌─────────────────────────────────────────────────────────────────┐
│                 Circuit Breaker States                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────┐     failures > threshold     ┌──────────┐         │
│  │  CLOSED  │ ──────────────────────────► │   OPEN   │         │
│  │ (normal) │                              │ (reject) │         │
│  └──────────┘                              └──────────┘         │
│       ▲                                          │               │
│       │                                     timeout              │
│       │      success                             ▼               │
│       │ ◄──────────────────────────────  ┌───────────┐          │
│       └──────────────────────────────── │ HALF-OPEN │          │
│                                          │  (test)   │          │
│                                          └───────────┘          │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

#### پرامپت Codex برای Circuit Breaker

```
Create Circuit Breaker in src/aria/core/resilience/circuit_breaker.py:

```python
# src/aria/core/resilience/__init__.py
"""
Resilience patterns for ARIA.

Implements:
- Circuit Breaker: Fail fast when service is down
- Retry: Retry with exponential backoff
- Bulkhead: Isolate critical services
- Fallback: Provide alternatives when service fails
"""

from .circuit_breaker import (
    CircuitBreaker,
    CircuitState,
    CircuitBreakerConfig,
    get_circuit_breaker,
)
from .retry import RetryPolicy, retry_with_backoff
from .fallback import FallbackRegistry, get_fallback

__all__ = [
    "CircuitBreaker",
    "CircuitState",
    "CircuitBreakerConfig",
    "get_circuit_breaker",
    "RetryPolicy",
    "retry_with_backoff",
    "FallbackRegistry",
    "get_fallback",
]
```

```python
# src/aria/core/resilience/circuit_breaker.py
"""
Circuit Breaker Pattern Implementation.

Prevents cascading failures by failing fast when a service is down.
"""

from enum import Enum
from datetime import datetime, timedelta
from typing import Any, Callable, TypeVar
from functools import wraps
import asyncio
from pydantic import BaseModel, Field

from aria.utils.logging import get_logger

logger = get_logger(__name__)

T = TypeVar("T")


class CircuitState(str, Enum):
    """Circuit breaker states."""
    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Failing fast
    HALF_OPEN = "half_open"  # Testing recovery


class CircuitBreakerConfig(BaseModel):
    """Configuration for circuit breaker."""
    # Failure threshold to open circuit
    failure_threshold: int = 5
    
    # Success threshold to close circuit from half-open
    success_threshold: int = 2
    
    # Time to wait before testing recovery
    recovery_timeout_seconds: float = 30.0
    
    # Whether to count timeout as failure
    timeout_as_failure: bool = True
    
    # Exceptions that should trip the circuit
    trip_exceptions: list[str] = Field(
        default_factory=lambda: [
            "ConnectionError",
            "TimeoutError",
            "ServiceUnavailable",
        ]
    )


class CircuitBreakerStats(BaseModel):
    """Statistics for circuit breaker."""
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    rejected_calls: int = 0  # Calls rejected while OPEN
    
    # Current state
    state: CircuitState = CircuitState.CLOSED
    consecutive_failures: int = 0
    consecutive_successes: int = 0
    
    # Timestamps
    last_failure_at: datetime | None = None
    last_success_at: datetime | None = None
    last_state_change_at: datetime | None = None
    
    # Recovery
    recovery_attempts: int = 0


class CircuitBreaker:
    """
    Circuit breaker for protecting against cascading failures.
    
    Usage:
        breaker = CircuitBreaker("redis")
        
        async def call_redis():
            async with breaker:
                return await redis.get("key")
    """
    
    def __init__(
        self,
        name: str,
        config: CircuitBreakerConfig | None = None
    ):
        self.name = name
        self.config = config or CircuitBreakerConfig()
        self.stats = CircuitBreakerStats()
        self._lock = asyncio.Lock()
        self._state_listeners: list[Callable] = []
    
    @property
    def state(self) -> CircuitState:
        return self.stats.state
    
    @property
    def is_closed(self) -> bool:
        return self.state == CircuitState.CLOSED
    
    @property
    def is_open(self) -> bool:
        return self.state == CircuitState.OPEN
    
    async def __aenter__(self) -> "CircuitBreaker":
        """Context manager entry - check if call is allowed."""
        await self._before_call()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> bool:
        """Context manager exit - record result."""
        if exc_type is None:
            await self._record_success()
        else:
            await self._record_failure(exc_val)
        return False  # Don't suppress exceptions
    
    async def call(
        self,
        func: Callable[..., T],
        *args,
        **kwargs
    ) -> T:
        """
        Execute a function through the circuit breaker.
        """
        await self._before_call()
        
        try:
            result = await func(*args, **kwargs)
            await self._record_success()
            return result
        except Exception as e:
            await self._record_failure(e)
            raise
    
    async def _before_call(self) -> None:
        """Check if call should proceed."""
        async with self._lock:
            # Check for recovery timeout
            if self.state == CircuitState.OPEN:
                if self._should_attempt_recovery():
                    self._transition_to(CircuitState.HALF_OPEN)
                else:
                    self.stats.rejected_calls += 1
                    logger.debug(f"Circuit {self.name} is OPEN - rejecting call")
                    raise CircuitOpenError(
                        f"Circuit breaker {self.name} is OPEN"
                    )
            
            self.stats.total_calls += 1
    
    async def _record_success(self) -> None:
        """Record a successful call."""
        async with self._lock:
            self.stats.successful_calls += 1
            self.stats.consecutive_failures = 0
            self.stats.consecutive_successes += 1
            self.stats.last_success_at = datetime.utcnow()
            
            if self.state == CircuitState.HALF_OPEN:
                if self.stats.consecutive_successes >= self.config.success_threshold:
                    self._transition_to(CircuitState.CLOSED)
                    logger.info(f"Circuit {self.name} recovered - now CLOSED")
    
    async def _record_failure(self, error: Exception) -> None:
        """Record a failed call."""
        async with self._lock:
            # Check if this error should trip the circuit
            error_type = type(error).__name__
            if error_type not in self.config.trip_exceptions:
                return
            
            self.stats.failed_calls += 1
            self.stats.consecutive_successes = 0
            self.stats.consecutive_failures += 1
            self.stats.last_failure_at = datetime.utcnow()
            
            if self.state == CircuitState.HALF_OPEN:
                # Any failure in half-open returns to open
                self._transition_to(CircuitState.OPEN)
                self.stats.recovery_attempts += 1
                logger.warning(
                    f"Circuit {self.name} recovery failed - back to OPEN"
                )
            elif self.state == CircuitState.CLOSED:
                if self.stats.consecutive_failures >= self.config.failure_threshold:
                    self._transition_to(CircuitState.OPEN)
                    logger.warning(
                        f"Circuit {self.name} opened after "
                        f"{self.stats.consecutive_failures} failures"
                    )
    
    def _should_attempt_recovery(self) -> bool:
        """Check if enough time has passed to attempt recovery."""
        if self.stats.last_state_change_at is None:
            return True
        
        elapsed = datetime.utcnow() - self.stats.last_state_change_at
        return elapsed.total_seconds() >= self.config.recovery_timeout_seconds
    
    def _transition_to(self, new_state: CircuitState) -> None:
        """Transition to a new state."""
        old_state = self.stats.state
        self.stats.state = new_state
        self.stats.last_state_change_at = datetime.utcnow()
        
        if new_state == CircuitState.CLOSED:
            self.stats.consecutive_failures = 0
        elif new_state == CircuitState.HALF_OPEN:
            self.stats.consecutive_successes = 0
        
        # Notify listeners
        for listener in self._state_listeners:
            try:
                listener(self.name, old_state, new_state)
            except Exception as e:
                logger.error(f"State listener error: {e}")
    
    def add_state_listener(
        self,
        listener: Callable[[str, CircuitState, CircuitState], None]
    ) -> None:
        """Add a listener for state changes."""
        self._state_listeners.append(listener)
    
    def force_open(self) -> None:
        """Force circuit to open state (for testing/maintenance)."""
        self._transition_to(CircuitState.OPEN)
    
    def force_close(self) -> None:
        """Force circuit to closed state."""
        self._transition_to(CircuitState.CLOSED)
    
    def get_stats(self) -> dict[str, Any]:
        """Get current statistics."""
        return {
            "name": self.name,
            "state": self.state.value,
            "total_calls": self.stats.total_calls,
            "successful": self.stats.successful_calls,
            "failed": self.stats.failed_calls,
            "rejected": self.stats.rejected_calls,
            "consecutive_failures": self.stats.consecutive_failures,
            "recovery_attempts": self.stats.recovery_attempts,
        }


class CircuitOpenError(Exception):
    """Raised when circuit is open."""
    pass


# Global circuit breaker registry
_breakers: dict[str, CircuitBreaker] = {}


def get_circuit_breaker(
    name: str,
    config: CircuitBreakerConfig | None = None
) -> CircuitBreaker:
    """Get or create a circuit breaker."""
    if name not in _breakers:
        _breakers[name] = CircuitBreaker(name, config)
    return _breakers[name]


def circuit_breaker(name: str):
    """Decorator to wrap a function with circuit breaker."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            breaker = get_circuit_breaker(name)
            return await breaker.call(func, *args, **kwargs)
        return wrapper
    return decorator
```

### گام ۱۰: Fallback Registry

```
Create Fallback system in src/aria/core/resilience/fallback.py:

```python
# src/aria/core/resilience/fallback.py
"""
Fallback Registry for Graceful Degradation.

When a service fails, provides alternative implementations.
"""

from enum import Enum
from typing import Any, Callable, TypeVar
from datetime import datetime
from pydantic import BaseModel, Field

from aria.utils.logging import get_logger

logger = get_logger(__name__)

T = TypeVar("T")


class FallbackType(str, Enum):
    """Types of fallback strategies."""
    CACHE = "cache"  # Return cached value
    DEFAULT = "default"  # Return default value
    ALTERNATIVE = "alternative"  # Use alternative service
    GRACEFUL = "graceful"  # Return partial result
    QUEUE = "queue"  # Queue for later processing


class FallbackResult(BaseModel):
    """Result from fallback execution."""
    success: bool
    value: Any = None
    fallback_type: FallbackType | None = None
    original_error: str | None = None
    degraded: bool = False  # True if result is degraded
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class FallbackConfig(BaseModel):
    """Configuration for a fallback."""
    service_name: str
    fallback_type: FallbackType
    enabled: bool = True
    
    # For CACHE type
    cache_ttl_seconds: int = 300
    
    # For DEFAULT type
    default_value: Any = None
    
    # For QUEUE type
    queue_name: str | None = None
    max_queue_size: int = 1000


class FallbackRegistry:
    """
    Registry for fallback handlers.
    
    Usage:
        registry = FallbackRegistry()
        
        # Register fallback for Redis
        registry.register(
            "redis",
            FallbackType.CACHE,
            handler=memory_cache_handler
        )
        
        # Use fallback when Redis fails
        result = await registry.execute("redis", original_func, *args)
    """
    
    def __init__(self):
        self._handlers: dict[str, tuple[FallbackConfig, Callable]] = {}
        self._cache: dict[str, tuple[Any, datetime]] = {}
        self._stats: dict[str, dict[str, int]] = {}
    
    def register(
        self,
        service_name: str,
        fallback_type: FallbackType,
        handler: Callable | None = None,
        config: FallbackConfig | None = None,
    ) -> None:
        """Register a fallback handler for a service."""
        config = config or FallbackConfig(
            service_name=service_name,
            fallback_type=fallback_type,
        )
        
        self._handlers[service_name] = (config, handler)
        self._stats[service_name] = {
            "invocations": 0,
            "successes": 0,
            "failures": 0,
        }
        
        logger.info(
            f"Registered fallback for {service_name}: {fallback_type}"
        )
    
    async def execute(
        self,
        service_name: str,
        primary_func: Callable[..., T],
        *args,
        cache_key: str | None = None,
        **kwargs
    ) -> FallbackResult:
        """
        Execute with fallback support.
        
        First tries the primary function, falls back on failure.
        """
        # Try primary function
        try:
            result = await primary_func(*args, **kwargs)
            
            # Cache successful results for later fallback
            if cache_key and service_name in self._handlers:
                config, _ = self._handlers[service_name]
                if config.fallback_type == FallbackType.CACHE:
                    self._cache[cache_key] = (result, datetime.utcnow())
            
            return FallbackResult(success=True, value=result)
        
        except Exception as e:
            logger.warning(
                f"Primary call failed for {service_name}: {e}"
            )
            
            # Execute fallback
            return await self._execute_fallback(
                service_name,
                str(e),
                cache_key,
                *args,
                **kwargs
            )
    
    async def _execute_fallback(
        self,
        service_name: str,
        original_error: str,
        cache_key: str | None,
        *args,
        **kwargs
    ) -> FallbackResult:
        """Execute the fallback handler."""
        if service_name not in self._handlers:
            return FallbackResult(
                success=False,
                original_error=original_error,
            )
        
        config, handler = self._handlers[service_name]
        self._stats[service_name]["invocations"] += 1
        
        if not config.enabled:
            return FallbackResult(
                success=False,
                original_error=original_error,
            )
        
        try:
            if config.fallback_type == FallbackType.CACHE:
                value = await self._cache_fallback(cache_key, config)
            elif config.fallback_type == FallbackType.DEFAULT:
                value = config.default_value
            elif config.fallback_type == FallbackType.ALTERNATIVE:
                value = await handler(*args, **kwargs) if handler else None
            elif config.fallback_type == FallbackType.GRACEFUL:
                value = await handler(*args, **kwargs) if handler else {}
            elif config.fallback_type == FallbackType.QUEUE:
                value = await self._queue_fallback(config, args, kwargs)
            else:
                value = None
            
            self._stats[service_name]["successes"] += 1
            
            return FallbackResult(
                success=True,
                value=value,
                fallback_type=config.fallback_type,
                original_error=original_error,
                degraded=True,  # Mark as degraded
            )
        
        except Exception as e:
            self._stats[service_name]["failures"] += 1
            logger.error(f"Fallback also failed for {service_name}: {e}")
            
            return FallbackResult(
                success=False,
                original_error=original_error,
            )
    
    async def _cache_fallback(
        self,
        cache_key: str | None,
        config: FallbackConfig
    ) -> Any:
        """Return cached value if available and not expired."""
        if not cache_key or cache_key not in self._cache:
            raise ValueError("No cached value available")
        
        value, cached_at = self._cache[cache_key]
        age = (datetime.utcnow() - cached_at).total_seconds()
        
        if age > config.cache_ttl_seconds:
            del self._cache[cache_key]
            raise ValueError("Cached value expired")
        
        logger.info(f"Returning cached value (age: {age:.0f}s)")
        return value
    
    async def _queue_fallback(
        self,
        config: FallbackConfig,
        args: tuple,
        kwargs: dict
    ) -> dict:
        """Queue request for later processing."""
        # In real implementation, this would write to a persistent queue
        logger.info(f"Queued request for {config.service_name}")
        
        return {
            "queued": True,
            "queue": config.queue_name or f"{config.service_name}_queue",
            "message": "Request queued for later processing",
        }
    
    def get_stats(self, service_name: str | None = None) -> dict:
        """Get fallback statistics."""
        if service_name:
            return self._stats.get(service_name, {})
        return self._stats


_registry: FallbackRegistry | None = None


def get_fallback() -> FallbackRegistry:
    global _registry
    if _registry is None:
        _registry = FallbackRegistry()
    return _registry
```

---

## 🆕 بخش ۹: Self-Healing & Auto-Recovery — خود‌درمانی

### 🎯 هدف این بخش

وقتی یک component خراب می‌شود، سیستم باید **خودکار** آن را تشخیص داده و بازیابی کند، بدون نیاز به دخالت انسان.

### Self-Healing Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                 Self-Healing Architecture                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────┐     ┌──────────┐     ┌──────────┐                 │
│  │ Monitor  │ ──► │ Detect   │ ──► │ Diagnose │                 │
│  │ Health   │     │ Anomaly  │     │ Issue    │                 │
│  └──────────┘     └──────────┘     └──────────┘                 │
│                                          │                       │
│       ┌──────────────────────────────────┘                       │
│       ▼                                                          │
│  ┌──────────┐     ┌──────────┐     ┌──────────┐                 │
│  │ Select   │ ──► │ Execute  │ ──► │ Verify   │                 │
│  │ Remedy   │     │ Recovery │     │ Health   │                 │
│  └──────────┘     └──────────┘     └──────────┘                 │
│                                          │                       │
│                                          ▼                       │
│                                    ┌──────────┐                  │
│                                    │ Log &    │                  │
│                                    │ Learn    │                  │
│                                    └──────────┘                  │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

### گام ۱۱: Health Monitor

```
Create Health Monitor in src/aria/core/resilience/health.py:

```python
# src/aria/core/resilience/health.py
"""
Health Monitoring and Self-Healing.

Features:
- Periodic health checks
- Anomaly detection
- Automatic recovery actions
"""

from enum import Enum
from datetime import datetime, timedelta
from typing import Any, Callable
import asyncio
from pydantic import BaseModel, Field
from uuid import uuid4

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class HealthStatus(str, Enum):
    """Health status levels."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class ComponentType(str, Enum):
    """Types of monitored components."""
    SERVICE = "service"  # External service (Redis, Ollama)
    PROCESS = "process"  # Background process
    RESOURCE = "resource"  # System resource (memory, disk)
    MODEL = "model"  # ML model
    CONNECTION = "connection"  # Network connection


class HealthCheckResult(BaseModel):
    """Result of a health check."""
    check_id: str = Field(default_factory=lambda: str(uuid4()))
    component_name: str
    component_type: ComponentType
    
    # Status
    status: HealthStatus
    checked_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Details
    latency_ms: float | None = None
    error: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)
    
    # Metrics
    success_rate: float | None = None  # Last N checks
    avg_latency_ms: float | None = None


class RecoveryAction(str, Enum):
    """Types of recovery actions."""
    RESTART = "restart"
    RECONNECT = "reconnect"
    CLEAR_CACHE = "clear_cache"
    FALLBACK = "fallback"
    ALERT = "alert"
    SCALE_UP = "scale_up"
    SCALE_DOWN = "scale_down"


class RecoveryPlan(BaseModel):
    """Plan for recovering a component."""
    component_name: str
    actions: list[RecoveryAction]
    max_attempts: int = 3
    backoff_seconds: float = 5.0
    escalate_after_failures: int = 2


class RecoveryAttempt(BaseModel):
    """Record of a recovery attempt."""
    attempt_id: str = Field(default_factory=lambda: str(uuid4()))
    component_name: str
    action: RecoveryAction
    
    # Timing
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    
    # Result
    success: bool = False
    error: str | None = None


class HealthMonitor:
    """
    Monitors component health and triggers recovery.
    
    Features:
    - Periodic health checks
    - Configurable recovery actions
    - Automatic escalation
    """
    
    def __init__(self, check_interval_seconds: float = 30.0):
        self._check_interval = check_interval_seconds
        self._running = False
        self._task: asyncio.Task | None = None
        
        # Health check functions
        self._checks: dict[str, Callable[[], HealthCheckResult]] = {}
        
        # Recovery plans
        self._recovery_plans: dict[str, RecoveryPlan] = {}
        
        # Recovery handlers
        self._recovery_handlers: dict[RecoveryAction, Callable] = {}
        
        # Status tracking
        self._status: dict[str, HealthStatus] = {}
        self._history: dict[str, list[HealthCheckResult]] = {}
        self._recovery_attempts: list[RecoveryAttempt] = []
        
        # Consecutive failures
        self._consecutive_failures: dict[str, int] = {}
    
    def register_check(
        self,
        name: str,
        component_type: ComponentType,
        check_func: Callable[[], HealthCheckResult],
        recovery_plan: RecoveryPlan | None = None
    ) -> None:
        """Register a health check."""
        self._checks[name] = check_func
        self._history[name] = []
        self._consecutive_failures[name] = 0
        self._status[name] = HealthStatus.UNKNOWN
        
        if recovery_plan:
            self._recovery_plans[name] = recovery_plan
        
        logger.info(f"Registered health check: {name}")
    
    def register_recovery_handler(
        self,
        action: RecoveryAction,
        handler: Callable[[str], bool]
    ) -> None:
        """Register a recovery handler."""
        self._recovery_handlers[action] = handler
    
    async def start(self) -> None:
        """Start the health monitor."""
        if self._running:
            return
        
        self._running = True
        self._task = asyncio.create_task(self._monitor_loop())
        logger.info("Health monitor started")
    
    async def stop(self) -> None:
        """Stop the health monitor."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Health monitor stopped")
    
    async def _monitor_loop(self) -> None:
        """Main monitoring loop."""
        while self._running:
            try:
                await self._run_all_checks()
                await asyncio.sleep(self._check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Health monitor error: {e}")
                await asyncio.sleep(self._check_interval)
    
    async def _run_all_checks(self) -> None:
        """Run all registered health checks."""
        for name, check_func in self._checks.items():
            try:
                result = await self._run_check(name, check_func)
                await self._process_result(name, result)
            except Exception as e:
                logger.error(f"Check {name} failed: {e}")
                await self._process_result(
                    name,
                    HealthCheckResult(
                        component_name=name,
                        component_type=ComponentType.SERVICE,
                        status=HealthStatus.UNKNOWN,
                        error=str(e),
                    )
                )
    
    async def _run_check(
        self,
        name: str,
        check_func: Callable
    ) -> HealthCheckResult:
        """Run a single health check."""
        start = datetime.utcnow()
        
        try:
            if asyncio.iscoroutinefunction(check_func):
                result = await check_func()
            else:
                result = check_func()
            
            # Add latency
            result.latency_ms = (
                datetime.utcnow() - start
            ).total_seconds() * 1000
            
            return result
        
        except Exception as e:
            return HealthCheckResult(
                component_name=name,
                component_type=ComponentType.SERVICE,
                status=HealthStatus.UNHEALTHY,
                error=str(e),
                latency_ms=(datetime.utcnow() - start).total_seconds() * 1000,
            )
    
    async def _process_result(
        self,
        name: str,
        result: HealthCheckResult
    ) -> None:
        """Process a health check result."""
        # Store result
        self._history[name].append(result)
        if len(self._history[name]) > 100:
            self._history[name].pop(0)
        
        # Update status
        old_status = self._status.get(name, HealthStatus.UNKNOWN)
        self._status[name] = result.status
        
        # Track consecutive failures
        if result.status == HealthStatus.UNHEALTHY:
            self._consecutive_failures[name] = (
                self._consecutive_failures.get(name, 0) + 1
            )
        else:
            self._consecutive_failures[name] = 0
        
        # Log status change
        if old_status != result.status:
            log_level = (
                logger.warning if result.status == HealthStatus.UNHEALTHY
                else logger.info
            )
            log_level(
                f"Health status changed: {name} {old_status} -> {result.status}"
            )
        
        # Trigger recovery if needed
        if result.status == HealthStatus.UNHEALTHY:
            await self._trigger_recovery(name)
    
    async def _trigger_recovery(self, name: str) -> None:
        """Trigger recovery actions for a component."""
        plan = self._recovery_plans.get(name)
        if not plan:
            logger.warning(f"No recovery plan for {name}")
            return
        
        failures = self._consecutive_failures.get(name, 0)
        
        # Check if we should attempt recovery
        if failures > plan.max_attempts:
            logger.error(
                f"Max recovery attempts ({plan.max_attempts}) exceeded for {name}"
            )
            
            # Escalate
            if failures > plan.escalate_after_failures:
                await self._escalate(name)
            return
        
        # Execute recovery actions
        for action in plan.actions:
            success = await self._execute_recovery(name, action)
            if success:
                logger.info(f"Recovery successful for {name} via {action}")
                self._consecutive_failures[name] = 0
                return
            
            # Backoff between actions
            await asyncio.sleep(plan.backoff_seconds)
        
        logger.warning(f"All recovery actions failed for {name}")
    
    async def _execute_recovery(
        self,
        name: str,
        action: RecoveryAction
    ) -> bool:
        """Execute a single recovery action."""
        handler = self._recovery_handlers.get(action)
        if not handler:
            logger.warning(f"No handler for recovery action: {action}")
            return False
        
        attempt = RecoveryAttempt(
            component_name=name,
            action=action,
        )
        
        try:
            logger.info(f"Executing recovery: {name} - {action}")
            
            if asyncio.iscoroutinefunction(handler):
                success = await handler(name)
            else:
                success = handler(name)
            
            attempt.success = success
            attempt.completed_at = datetime.utcnow()
            
            return success
        
        except Exception as e:
            logger.error(f"Recovery action {action} failed: {e}")
            attempt.success = False
            attempt.error = str(e)
            attempt.completed_at = datetime.utcnow()
            return False
        
        finally:
            self._recovery_attempts.append(attempt)
    
    async def _escalate(self, name: str) -> None:
        """Escalate when automatic recovery fails."""
        logger.critical(
            f"ESCALATION: Component {name} cannot be recovered automatically"
        )
        
        # In production: send alert to ops team
        # await send_pagerduty_alert(...)
    
    def get_status(self, name: str | None = None) -> dict[str, HealthStatus]:
        """Get current health status."""
        if name:
            return {name: self._status.get(name, HealthStatus.UNKNOWN)}
        return self._status.copy()
    
    def get_overall_status(self) -> HealthStatus:
        """Get overall system health."""
        statuses = list(self._status.values())
        
        if not statuses:
            return HealthStatus.UNKNOWN
        
        if any(s == HealthStatus.UNHEALTHY for s in statuses):
            return HealthStatus.UNHEALTHY
        
        if any(s == HealthStatus.DEGRADED for s in statuses):
            return HealthStatus.DEGRADED
        
        if all(s == HealthStatus.HEALTHY for s in statuses):
            return HealthStatus.HEALTHY
        
        return HealthStatus.UNKNOWN


# Singleton
_monitor: HealthMonitor | None = None


async def get_health_monitor() -> HealthMonitor:
    global _monitor
    if _monitor is None:
        _monitor = HealthMonitor()
    return _monitor
```

### گام ۱۲: Built-in Health Checks

```
Create built-in health checks in src/aria/core/resilience/checks.py:

```python
# src/aria/core/resilience/checks.py
"""
Built-in health checks for common ARIA components.
"""

from datetime import datetime
from typing import Any

from aria.core.resilience.health import (
    HealthCheckResult,
    HealthStatus,
    ComponentType,
)
from aria.utils.logging import get_logger

logger = get_logger(__name__)


async def check_redis() -> HealthCheckResult:
    """Health check for Redis."""
    try:
        from aria.adapters.redis import get_redis_client
        
        client = await get_redis_client()
        start = datetime.utcnow()
        await client.ping()
        latency = (datetime.utcnow() - start).total_seconds() * 1000
        
        return HealthCheckResult(
            component_name="redis",
            component_type=ComponentType.SERVICE,
            status=HealthStatus.HEALTHY,
            latency_ms=latency,
        )
    
    except Exception as e:
        return HealthCheckResult(
            component_name="redis",
            component_type=ComponentType.SERVICE,
            status=HealthStatus.UNHEALTHY,
            error=str(e),
        )


async def check_ollama() -> HealthCheckResult:
    """Health check for Ollama LLM service."""
    try:
        import httpx
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            start = datetime.utcnow()
            response = await client.get("http://localhost:11434/api/tags")
            latency = (datetime.utcnow() - start).total_seconds() * 1000
            
            if response.status_code == 200:
                return HealthCheckResult(
                    component_name="ollama",
                    component_type=ComponentType.SERVICE,
                    status=HealthStatus.HEALTHY,
                    latency_ms=latency,
                    details={"models": len(response.json().get("models", []))},
                )
            else:
                return HealthCheckResult(
                    component_name="ollama",
                    component_type=ComponentType.SERVICE,
                    status=HealthStatus.UNHEALTHY,
                    error=f"HTTP {response.status_code}",
                )
    
    except Exception as e:
        return HealthCheckResult(
            component_name="ollama",
            component_type=ComponentType.SERVICE,
            status=HealthStatus.UNHEALTHY,
            error=str(e),
        )


async def check_memory() -> HealthCheckResult:
    """Health check for system memory."""
    try:
        import psutil
        
        memory = psutil.virtual_memory()
        used_percent = memory.percent
        
        # Determine status based on usage
        if used_percent > 95:
            status = HealthStatus.UNHEALTHY
        elif used_percent > 85:
            status = HealthStatus.DEGRADED
        else:
            status = HealthStatus.HEALTHY
        
        return HealthCheckResult(
            component_name="memory",
            component_type=ComponentType.RESOURCE,
            status=status,
            details={
                "used_percent": used_percent,
                "available_gb": round(memory.available / (1024**3), 2),
                "total_gb": round(memory.total / (1024**3), 2),
            },
        )
    
    except Exception as e:
        return HealthCheckResult(
            component_name="memory",
            component_type=ComponentType.RESOURCE,
            status=HealthStatus.UNKNOWN,
            error=str(e),
        )


async def check_disk() -> HealthCheckResult:
    """Health check for disk space."""
    try:
        import psutil
        
        disk = psutil.disk_usage("/")
        used_percent = disk.percent
        
        if used_percent > 95:
            status = HealthStatus.UNHEALTHY
        elif used_percent > 85:
            status = HealthStatus.DEGRADED
        else:
            status = HealthStatus.HEALTHY
        
        return HealthCheckResult(
            component_name="disk",
            component_type=ComponentType.RESOURCE,
            status=status,
            details={
                "used_percent": used_percent,
                "free_gb": round(disk.free / (1024**3), 2),
                "total_gb": round(disk.total / (1024**3), 2),
            },
        )
    
    except Exception as e:
        return HealthCheckResult(
            component_name="disk",
            component_type=ComponentType.RESOURCE,
            status=HealthStatus.UNKNOWN,
            error=str(e),
        )


async def check_gpu() -> HealthCheckResult:
    """Health check for GPU (if available)."""
    try:
        import torch
        
        if not torch.cuda.is_available():
            return HealthCheckResult(
                component_name="gpu",
                component_type=ComponentType.RESOURCE,
                status=HealthStatus.HEALTHY,
                details={"available": False, "reason": "No GPU detected"},
            )
        
        gpu_count = torch.cuda.device_count()
        gpu_memory = []
        
        for i in range(gpu_count):
            props = torch.cuda.get_device_properties(i)
            allocated = torch.cuda.memory_allocated(i)
            total = props.total_memory
            used_percent = (allocated / total) * 100
            
            gpu_memory.append({
                "device": i,
                "name": props.name,
                "used_percent": round(used_percent, 1),
                "allocated_gb": round(allocated / (1024**3), 2),
                "total_gb": round(total / (1024**3), 2),
            })
        
        # Check if any GPU is overloaded
        max_used = max(g["used_percent"] for g in gpu_memory)
        
        if max_used > 95:
            status = HealthStatus.UNHEALTHY
        elif max_used > 85:
            status = HealthStatus.DEGRADED
        else:
            status = HealthStatus.HEALTHY
        
        return HealthCheckResult(
            component_name="gpu",
            component_type=ComponentType.RESOURCE,
            status=status,
            details={"gpus": gpu_memory},
        )
    
    except ImportError:
        return HealthCheckResult(
            component_name="gpu",
            component_type=ComponentType.RESOURCE,
            status=HealthStatus.HEALTHY,
            details={"available": False, "reason": "torch not installed"},
        )
    
    except Exception as e:
        return HealthCheckResult(
            component_name="gpu",
            component_type=ComponentType.RESOURCE,
            status=HealthStatus.UNKNOWN,
            error=str(e),
        )
```

### 🆕 گام ۱۳: State Checkpointing (نقطه بازیابی)

#### چرا مهم است؟

```
┌─────────────────────────────────────────────────────────────────────────┐
│              State Checkpointing Principle                               │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ❌ بدون Checkpointing:                                                   │
│     "اینترنت ۵ ثانیه رفت، ۱۰ دقیقه کار کاربر از بین رفت"               │
│                                                                           │
│  ✅ با Checkpointing:                                                     │
│     Task همیشه resume می‌شود، نه restart                                │
│                                                                           │
│  Checkpoint = Snapshot of:                                                │
│  • Brain state                                                           │
│  • Current step                                                          │
│  • Pending actions                                                       │
│  • Intermediate results                                                  │
│                                                                           │
└─────────────────────────────────────────────────────────────────────────┘
```

#### پرامپت Codex برای State Checkpointing

```
Create State Checkpointing in src/aria/core/resilience/checkpoint.py:

```python
# src/aria/core/resilience/checkpoint.py
"""
State Checkpointing for ARIA.

Enables task resume without restart.
"""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field
from uuid import uuid4
import json
import pickle
from pathlib import Path

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class CheckpointTrigger(str, Enum):
    """When to create checkpoints."""
    TIME_BASED = "time_based"  # Every N seconds
    STEP_BASED = "step_based"  # Before/after each step
    EVENT_BASED = "event_based"  # On specific events
    MANUAL = "manual"  # User requested


class Checkpoint(BaseModel):
    """A state checkpoint."""
    checkpoint_id: str = Field(default_factory=lambda: str(uuid4()))
    task_id: str
    session_id: str
    
    # Trigger
    trigger: CheckpointTrigger
    
    # Timing
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # State (serialized)
    brain_state_ref: str | None = None  # Reference to stored state
    current_step: int = 0
    total_steps: int | None = None
    
    # Context
    last_action: dict[str, Any] | None = None
    pending_actions: list[dict[str, Any]] = Field(default_factory=list)
    
    # Results
    completed_actions: list[str] = Field(default_factory=list)
    partial_results: dict[str, Any] = Field(default_factory=dict)
    
    # Metadata
    checkpoint_size_bytes: int = 0


class CheckpointManager:
    """
    Manages state checkpoints for task recovery.
    
    Strategy:
    1. Time-based: Every N seconds
    2. Step-based: Before/after critical steps
    3. Event-based: On specific events (before external calls)
    """
    
    def __init__(
        self,
        storage_path: str = "data/checkpoints",
        interval_seconds: float = 30.0,
        max_checkpoints_per_task: int = 10
    ):
        self._storage_path = Path(storage_path)
        self._storage_path.mkdir(parents=True, exist_ok=True)
        self._interval = interval_seconds
        self._max_per_task = max_checkpoints_per_task
        
        # Active checkpoints per task
        self._checkpoints: dict[str, list[Checkpoint]] = {}
    
    async def create_checkpoint(
        self,
        task_id: str,
        session_id: str,
        brain_state: dict[str, Any],
        current_step: int,
        trigger: CheckpointTrigger = CheckpointTrigger.TIME_BASED,
        **kwargs
    ) -> Checkpoint:
        """
        Create a state checkpoint.
        
        Args:
            task_id: Task identifier
            session_id: Session identifier
            brain_state: Current Brain state to checkpoint
            current_step: Current step number
            trigger: What triggered this checkpoint
            **kwargs: Additional state to save
        """
        # Serialize brain state
        state_ref = await self._store_state(task_id, brain_state)
        state_size = len(json.dumps(brain_state, default=str))
        
        checkpoint = Checkpoint(
            task_id=task_id,
            session_id=session_id,
            trigger=trigger,
            brain_state_ref=state_ref,
            current_step=current_step,
            total_steps=kwargs.get("total_steps"),
            last_action=kwargs.get("last_action"),
            pending_actions=kwargs.get("pending_actions", []),
            completed_actions=kwargs.get("completed_actions", []),
            partial_results=kwargs.get("partial_results", {}),
            checkpoint_size_bytes=state_size,
        )
        
        # Store checkpoint
        if task_id not in self._checkpoints:
            self._checkpoints[task_id] = []
        
        self._checkpoints[task_id].append(checkpoint)
        
        # Prune old checkpoints
        if len(self._checkpoints[task_id]) > self._max_per_task:
            old = self._checkpoints[task_id].pop(0)
            await self._delete_state(old.brain_state_ref)
        
        # Persist checkpoint metadata
        await self._persist_checkpoint(checkpoint)
        
        logger.info(
            f"Checkpoint created: {task_id}",
            extra={
                "checkpoint_id": checkpoint.checkpoint_id,
                "step": current_step,
                "trigger": trigger,
            }
        )
        
        return checkpoint
    
    async def restore_checkpoint(
        self,
        task_id: str,
        checkpoint_id: str | None = None
    ) -> tuple[Checkpoint, dict[str, Any]] | None:
        """
        Restore from a checkpoint.
        
        If checkpoint_id is None, restores from latest.
        
        Returns (checkpoint, brain_state) or None if not found.
        """
        checkpoints = self._checkpoints.get(task_id, [])
        
        if not checkpoints:
            # Try loading from disk
            checkpoints = await self._load_checkpoints(task_id)
            if not checkpoints:
                return None
        
        if checkpoint_id:
            checkpoint = next(
                (c for c in checkpoints if c.checkpoint_id == checkpoint_id),
                None
            )
        else:
            checkpoint = checkpoints[-1]  # Latest
        
        if not checkpoint:
            return None
        
        # Load brain state
        brain_state = await self._load_state(checkpoint.brain_state_ref)
        
        logger.info(
            f"Restored checkpoint: {task_id}",
            extra={
                "checkpoint_id": checkpoint.checkpoint_id,
                "step": checkpoint.current_step,
            }
        )
        
        return checkpoint, brain_state
    
    async def cleanup_task(self, task_id: str) -> int:
        """Clean up all checkpoints for a task."""
        checkpoints = self._checkpoints.pop(task_id, [])
        
        for cp in checkpoints:
            await self._delete_state(cp.brain_state_ref)
        
        # Clean up files
        task_dir = self._storage_path / task_id
        if task_dir.exists():
            import shutil
            shutil.rmtree(task_dir)
        
        return len(checkpoints)
    
    async def _store_state(
        self,
        task_id: str,
        state: dict[str, Any]
    ) -> str:
        """Store state to disk."""
        state_id = str(uuid4())[:8]
        state_ref = f"{task_id}/{state_id}"
        
        task_dir = self._storage_path / task_id
        task_dir.mkdir(parents=True, exist_ok=True)
        
        state_path = task_dir / f"{state_id}.json"
        with open(state_path, "w") as f:
            json.dump(state, f, default=str)
        
        return state_ref
    
    async def _load_state(self, state_ref: str) -> dict[str, Any]:
        """Load state from disk."""
        state_path = self._storage_path / f"{state_ref}.json"
        
        with open(state_path) as f:
            return json.load(f)
    
    async def _delete_state(self, state_ref: str | None) -> None:
        """Delete state from disk."""
        if not state_ref:
            return
        
        state_path = self._storage_path / f"{state_ref}.json"
        if state_path.exists():
            state_path.unlink()
    
    async def _persist_checkpoint(self, checkpoint: Checkpoint) -> None:
        """Persist checkpoint metadata."""
        task_dir = self._storage_path / checkpoint.task_id
        task_dir.mkdir(parents=True, exist_ok=True)
        
        cp_path = task_dir / f"checkpoint_{checkpoint.checkpoint_id}.json"
        with open(cp_path, "w") as f:
            json.dump(checkpoint.model_dump(mode="json"), f, indent=2, default=str)
    
    async def _load_checkpoints(self, task_id: str) -> list[Checkpoint]:
        """Load checkpoints from disk."""
        task_dir = self._storage_path / task_id
        if not task_dir.exists():
            return []
        
        checkpoints = []
        for cp_file in task_dir.glob("checkpoint_*.json"):
            with open(cp_file) as f:
                data = json.load(f)
                checkpoints.append(Checkpoint(**data))
        
        return sorted(checkpoints, key=lambda c: c.created_at)


_manager: CheckpointManager | None = None


async def get_checkpoint_manager() -> CheckpointManager:
    global _manager
    if _manager is None:
        _manager = CheckpointManager()
    return _manager
```

---

### 🆕 گام ۱۴: Offline Queue (صف آفلاین)

#### چرا مهم است؟

```
┌─────────────────────────────────────────────────────────────────────────┐
│              Offline Queue Principle                                     │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  وقتی اینترنت قطع می‌شود:                                                │
│                                                                           │
│  ❌ بدون Offline Queue:                                                   │
│     Task فوری fail می‌شود                                                │
│     داده از دست می‌رود                                                   │
│                                                                           │
│  ✅ با Offline Queue:                                                     │
│     Task ها صف می‌شوند                                                   │
│     State قابل تغییر باقی می‌ماند                                        │
│     بعد از reconnect اجرا می‌شوند                                        │
│                                                                           │
│  📌 Offline ≠ Failure                                                    │
│     Offline = Delayed Execution                                          │
│                                                                           │
└─────────────────────────────────────────────────────────────────────────┘
```

#### پرامپت Codex برای Offline Queue

```
Create Offline Queue in src/aria/core/resilience/offline_queue.py:

```python
# src/aria/core/resilience/offline_queue.py
"""
Offline Queue for ARIA.

Queues actions when network is unavailable.
Executes when connection is restored.
"""

from enum import Enum
from datetime import datetime, timedelta
from typing import Any, Callable
from pydantic import BaseModel, Field
from uuid import uuid4
import json
import asyncio
from pathlib import Path
from collections import deque

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class QueuePriority(str, Enum):
    """Priority levels for queued items."""
    CRITICAL = "critical"  # Must execute ASAP
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


class QueuedAction(BaseModel):
    """An action queued for later execution."""
    action_id: str = Field(default_factory=lambda: str(uuid4()))
    
    # Action details
    action_type: str
    capability: str
    parameters: dict[str, Any]
    
    # Context
    task_id: str
    session_id: str
    
    # Priority
    priority: QueuePriority = QueuePriority.NORMAL
    
    # Timing
    queued_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime | None = None  # Optional expiration
    
    # Retry
    max_retries: int = 3
    retry_count: int = 0
    
    # Status
    status: str = "pending"  # pending, executing, completed, failed, expired


class OfflineQueue:
    """
    Manages actions that cannot be executed immediately.
    
    Features:
    - Priority-based ordering
    - Persistence to disk
    - Automatic retry on reconnection
    - Expiration handling
    """
    
    def __init__(
        self,
        storage_path: str = "data/offline_queue",
        max_queue_size: int = 1000
    ):
        self._storage_path = Path(storage_path)
        self._storage_path.mkdir(parents=True, exist_ok=True)
        self._max_size = max_queue_size
        
        # Queues by priority
        self._queues: dict[QueuePriority, deque[QueuedAction]] = {
            QueuePriority.CRITICAL: deque(),
            QueuePriority.HIGH: deque(),
            QueuePriority.NORMAL: deque(),
            QueuePriority.LOW: deque(),
        }
        
        # Execution handlers
        self._handlers: dict[str, Callable] = {}
        
        # State
        self._is_online = True
        self._processing = False
        
        # Load persisted queue
        self._load_from_disk()
    
    def register_handler(
        self,
        action_type: str,
        handler: Callable[[QueuedAction], bool]
    ) -> None:
        """Register a handler for an action type."""
        self._handlers[action_type] = handler
    
    async def enqueue(
        self,
        action_type: str,
        capability: str,
        parameters: dict[str, Any],
        task_id: str,
        session_id: str,
        priority: QueuePriority = QueuePriority.NORMAL,
        ttl_minutes: int | None = None
    ) -> QueuedAction:
        """
        Add an action to the offline queue.
        
        Args:
            action_type: Type of action
            capability: Capability to execute
            parameters: Action parameters
            task_id: Associated task
            session_id: Associated session
            priority: Execution priority
            ttl_minutes: Optional time-to-live
            
        Returns:
            Queued action
        """
        # Check queue size
        total_size = sum(len(q) for q in self._queues.values())
        if total_size >= self._max_size:
            # Remove oldest low-priority item
            for prio in reversed(list(QueuePriority)):
                if self._queues[prio]:
                    removed = self._queues[prio].popleft()
                    logger.warning(
                        f"Queue full, removed: {removed.action_id}"
                    )
                    break
        
        action = QueuedAction(
            action_type=action_type,
            capability=capability,
            parameters=parameters,
            task_id=task_id,
            session_id=session_id,
            priority=priority,
            expires_at=(
                datetime.utcnow() + timedelta(minutes=ttl_minutes)
                if ttl_minutes else None
            ),
        )
        
        self._queues[priority].append(action)
        await self._persist_action(action)
        
        logger.info(
            f"Queued action: {action.action_id}",
            extra={
                "type": action_type,
                "priority": priority,
                "task": task_id,
            }
        )
        
        return action
    
    async def process_queue(self) -> int:
        """
        Process queued actions when online.
        
        Returns number of actions processed.
        """
        if not self._is_online or self._processing:
            return 0
        
        self._processing = True
        processed = 0
        
        try:
            # Process in priority order
            for priority in QueuePriority:
                while self._queues[priority] and self._is_online:
                    action = self._queues[priority][0]
                    
                    # Check expiration
                    if action.expires_at and datetime.utcnow() > action.expires_at:
                        self._queues[priority].popleft()
                        action.status = "expired"
                        await self._remove_action(action)
                        logger.warning(f"Action expired: {action.action_id}")
                        continue
                    
                    # Execute
                    success = await self._execute_action(action)
                    
                    if success:
                        self._queues[priority].popleft()
                        action.status = "completed"
                        await self._remove_action(action)
                        processed += 1
                    else:
                        action.retry_count += 1
                        if action.retry_count >= action.max_retries:
                            self._queues[priority].popleft()
                            action.status = "failed"
                            await self._remove_action(action)
                            logger.error(
                                f"Action failed after {action.max_retries} retries: "
                                f"{action.action_id}"
                            )
                        else:
                            # Move to back of queue
                            self._queues[priority].popleft()
                            self._queues[priority].append(action)
                            await self._persist_action(action)
                        break  # Wait before retry
                    
                    # Small delay between actions
                    await asyncio.sleep(0.1)
        
        finally:
            self._processing = False
        
        return processed
    
    async def _execute_action(self, action: QueuedAction) -> bool:
        """Execute a single action."""
        handler = self._handlers.get(action.action_type)
        if not handler:
            logger.error(f"No handler for action type: {action.action_type}")
            return False
        
        try:
            action.status = "executing"
            
            if asyncio.iscoroutinefunction(handler):
                result = await handler(action)
            else:
                result = handler(action)
            
            return bool(result)
        
        except Exception as e:
            logger.error(f"Action execution error: {e}")
            return False
    
    def set_online(self, is_online: bool) -> None:
        """Set online/offline status."""
        was_offline = not self._is_online
        self._is_online = is_online
        
        if is_online and was_offline:
            logger.info("Connection restored, processing queue...")
            asyncio.create_task(self.process_queue())
    
    def get_queue_stats(self) -> dict[str, Any]:
        """Get queue statistics."""
        return {
            "is_online": self._is_online,
            "total_queued": sum(len(q) for q in self._queues.values()),
            "by_priority": {
                p.value: len(self._queues[p]) for p in QueuePriority
            },
            "is_processing": self._processing,
        }
    
    async def _persist_action(self, action: QueuedAction) -> None:
        """Persist action to disk."""
        action_path = self._storage_path / f"{action.action_id}.json"
        with open(action_path, "w") as f:
            json.dump(action.model_dump(mode="json"), f, default=str)
    
    async def _remove_action(self, action: QueuedAction) -> None:
        """Remove action from disk."""
        action_path = self._storage_path / f"{action.action_id}.json"
        if action_path.exists():
            action_path.unlink()
    
    def _load_from_disk(self) -> None:
        """Load persisted queue from disk."""
        for action_file in self._storage_path.glob("*.json"):
            try:
                with open(action_file) as f:
                    data = json.load(f)
                action = QueuedAction(**data)
                if action.status == "pending":
                    self._queues[action.priority].append(action)
            except Exception as e:
                logger.error(f"Failed to load action: {e}")


_queue: OfflineQueue | None = None


def get_offline_queue() -> OfflineQueue:
    global _queue
    if _queue is None:
        _queue = OfflineQueue()
    return _queue
```

---

### گام ۱۵: Resilience Configuration

```yaml
# config/resilience.yaml
resilience:
  # Circuit Breakers
  circuit_breakers:
    redis:
      failure_threshold: 5
      success_threshold: 2
      recovery_timeout_seconds: 30
    
    ollama:
      failure_threshold: 3
      success_threshold: 2
      recovery_timeout_seconds: 60
    
    external_api:
      failure_threshold: 10
      success_threshold: 3
      recovery_timeout_seconds: 120
  
  # Fallbacks
  fallbacks:
    redis:
      type: "cache"
      cache_ttl_seconds: 300
    
    ollama:
      type: "alternative"
      alternative_service: "openai"
    
    job_portal:
      type: "queue"
      queue_name: "job_apply_queue"
      max_queue_size: 1000
  
  # Health Monitoring
  health:
    enabled: true
    check_interval_seconds: 30
    
    checks:
      - name: "redis"
        type: "service"
        recovery_plan:
          actions: ["reconnect", "restart"]
          max_attempts: 3
          backoff_seconds: 5
      
      - name: "ollama"
        type: "service"
        recovery_plan:
          actions: ["restart", "fallback"]
          max_attempts: 2
          backoff_seconds: 10
      
      - name: "memory"
        type: "resource"
        recovery_plan:
          actions: ["clear_cache", "alert"]
          max_attempts: 2
      
      - name: "disk"
        type: "resource"
        recovery_plan:
          actions: ["alert"]
          max_attempts: 1
    
    # Escalation
    escalation:
      after_failures: 3
      notify:
        - "log"
        # - "slack"
        # - "pagerduty"
  
  # Retry Policy
  retry:
    default:
      max_attempts: 3
      base_delay_seconds: 1.0
      max_delay_seconds: 30.0
      exponential_base: 2
      jitter: true
    
    llm_calls:
      max_attempts: 2
      base_delay_seconds: 2.0
      max_delay_seconds: 10.0

  # 🆕 State Checkpointing
  checkpointing:
    enabled: true
    
    # Checkpoint triggers
    triggers:
      time_based:
        enabled: true
        interval_seconds: 30
      
      event_based:
        enabled: true
        events:
          - "task_step_completed"
          - "critical_action_before"
          - "critical_action_after"
          - "llm_response_received"
          - "external_api_called"
    
    # Storage tiers (priority order)
    storage:
      primary:
        type: "memory"
        max_checkpoints: 10
      
      secondary:
        type: "disk"
        path: "~/.aria/checkpoints"
        max_size_mb: 500
        cleanup_after_days: 7
      
      persistent:
        type: "encrypted_disk"
        path: "~/.aria/checkpoints/persistent"
        encryption_key_ref: "checkpoint_key"
        max_size_mb: 1000
    
    # What to checkpoint
    include:
      - "brain_state"
      - "task_progress"
      - "action_history"
      - "llm_context"
      - "ui_state"
    
    # Recovery settings
    recovery:
      auto_restore: true
      restore_strategy: "latest_valid"  # latest_valid | closest_to_failure | manual
      validate_before_restore: true

  # 🆕 Offline Queue
  offline_queue:
    enabled: true
    
    # Storage
    storage:
      type: "sqlite"
      path: "~/.aria/offline_queue.db"
      max_size_mb: 100
    
    # Queue settings
    queue:
      max_pending_actions: 500
      priority_levels: ["critical", "high", "normal", "low"]
      default_priority: "normal"
      
      # Action expiry
      expiry:
        enabled: true
        default_ttl_hours: 24
        per_type:
          job_apply: 48  # hours
          form_submit: 12
          email_send: 6
    
    # Connectivity detection
    connectivity:
      check_interval_seconds: 10
      check_endpoints:
        - "https://www.google.com"
        - "https://api.linkedin.com"
      required_success: 1  # at least one must succeed
    
    # Resume behavior
    resume:
      auto_resume: true
      batch_size: 5
      delay_between_batch_seconds: 2
      retry_failed: true
      max_retries_per_action: 3
    
    # Notifications
    notifications:
      on_offline: true
      on_online: true
      on_queue_full: true
      on_action_expired: true

  # 🆕 Watchdog Process
  watchdog:
    enabled: true
    
    # Heartbeat monitoring
    heartbeat:
      interval_seconds: 5
      timeout_seconds: 30
      missed_threshold: 3  # consecutive misses before restart
    
    # Process monitoring
    process:
      check_interval_seconds: 10
      auto_restart: true
      max_restarts_per_hour: 5
      restart_delay_seconds: 5
      
    # Hang detection
    hang_detection:
      enabled: true
      no_progress_timeout_seconds: 120
      # Events that count as "progress"
      progress_events:
        - "task_step_completed"
        - "llm_response_received"
        - "action_executed"
        - "user_interaction"
  
  # 🆕 Memory Management
  memory:
    # Leak detection
    leak_detection:
      enabled: true
      check_interval_seconds: 60
      baseline_sample_count: 5
      growth_threshold_percent: 20  # alert if memory grows > 20%
      critical_threshold_mb: 2048
      
    # Pressure handling
    pressure:
      warning_threshold_percent: 70
      critical_threshold_percent: 85
      actions_on_warning:
        - "clear_caches"
        - "unload_unused_models"
      actions_on_critical:
        - "gc_collect"
        - "dump_memory_snapshot"
        - "alert"
  
  # 🆕 GPU/VRAM Management
  gpu:
    enabled: true
    
    # OOM prevention
    oom_prevention:
      enabled: true
      vram_threshold_percent: 85
      actions_before_oom:
        - "clear_cuda_cache"
        - "unload_inactive_models"
        - "reduce_batch_size"
    
    # OOM recovery
    oom_recovery:
      enabled: true
      max_retries: 3
      retry_strategy: "exponential_backoff"
      fallback_to_cpu: true
      reduce_context_on_retry: true
      context_reduction_percent: 25
    
    # Monitoring
    monitoring:
      check_interval_seconds: 10
      log_utilization: true
      alert_on_high_utilization: true
      high_utilization_threshold_percent: 90
```

---

### 🆕 گام ۱۶: Watchdog Process (نگهبان فرآیند)

#### چرا این بحرانی است؟

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            Watchdog Process                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  مشکل:                                                                      │
│    • ARIA crash می‌کنه → کاربر باید manual restart کنه                      │
│    • ARIA hang می‌کنه → هیچ error نیست، فقط کار نمی‌کنه                     │
│    • Memory leak → بعد چند ساعت OOM kill                                   │
│                                                                             │
│  Watchdog چیه?                                                              │
│    یک process مستقل که:                                                     │
│    1. Heartbeat از ARIA می‌گیره                                             │
│    2. اگه heartbeat قطع شد → restart                                        │
│    3. اگه memory زیاد شد → alert + action                                   │
│    4. اگه progress نبود (hang) → kill + restart                            │
│                                                                             │
│  چرا باید separate process باشه؟                                           │
│    • اگه main process crash کنه، watchdog زنده می‌مونه                      │
│    • می‌تونه از بیرون ARIA رو monitor کنه                                   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### پرامپت Codex برای Watchdog Process

```
Create Watchdog Process in src/aria/core/resilience/watchdog.py:

Goal:
Independent watchdog process that monitors ARIA health and auto-restarts on failure.

Requirements:
1. WatchdogConfig:
   - heartbeat_interval_seconds
   - heartbeat_timeout_seconds
   - max_restarts_per_hour
   - restart_delay_seconds

2. HeartbeatMonitor:
   - register_heartbeat() → called by ARIA main process
   - is_alive() → check if heartbeats are coming
   - get_last_heartbeat() → timestamp
   - get_missed_count() → consecutive missed heartbeats

3. ProcessSupervisor:
   - start_process(command) → launch ARIA
   - stop_process(graceful=True) → shutdown
   - restart_process() → stop + start
   - is_running() → check process state
   - get_exit_code() → if crashed

4. HangDetector:
   - register_progress(event_type) → ARIA calls this
   - check_hang() → True if no progress for too long
   - get_last_progress() → timestamp

5. WatchdogDaemon:
   - Main loop that:
     a. Checks heartbeat
     b. Checks for hangs
     c. Checks memory/resource usage
     d. Takes action (restart, alert) if needed
   - Runs as separate process (multiprocessing or subprocess)
   - Survives ARIA crashes

6. IPC (Inter-Process Communication):
   - Heartbeat via shared memory or socket
   - Commands (restart, shutdown) via socket
   - Status queries

7. Logging:
   - Separate log file for watchdog
   - Log all restarts with reason
   - Alert on repeated crashes

Context:
- Python 3.11+, multiprocessing
- Must be independent of ARIA main process
- Windows + Linux compatible
- Low overhead (minimal resource usage)

Code style:
- Defensive programming
- Handle all edge cases
- Clear error messages
```

```python
# src/aria/core/resilience/watchdog.py
"""
Watchdog Process for ARIA.

Independent supervisor that monitors ARIA health and auto-restarts on failure.
"""

from __future__ import annotations

import logging
import multiprocessing as mp
import os
import signal
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from multiprocessing import shared_memory
from pathlib import Path
from typing import Callable
import subprocess
import struct
import threading

# Separate logger for watchdog
logger = logging.getLogger("aria.watchdog")


class ProcessState(str, Enum):
    """State of the monitored process."""
    
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    CRASHED = "crashed"
    HUNG = "hung"


@dataclass
class WatchdogConfig:
    """Watchdog configuration."""
    
    # Heartbeat settings
    heartbeat_interval_seconds: float = 5.0
    heartbeat_timeout_seconds: float = 30.0
    missed_heartbeat_threshold: int = 3
    
    # Restart settings
    max_restarts_per_hour: int = 5
    restart_delay_seconds: float = 5.0
    graceful_shutdown_timeout: float = 10.0
    
    # Hang detection
    hang_detection_enabled: bool = True
    no_progress_timeout_seconds: float = 120.0
    
    # Memory limits
    memory_limit_mb: int | None = None
    
    # Paths
    log_file: Path = Path("logs/watchdog.log")
    pid_file: Path = Path("aria.pid")


@dataclass
class HeartbeatData:
    """Shared heartbeat data structure."""
    
    timestamp: float = 0.0
    progress_timestamp: float = 0.0
    memory_usage_mb: float = 0.0
    state: str = "unknown"


class SharedHeartbeat:
    """
    Shared memory heartbeat for IPC.
    
    Layout (40 bytes):
    - timestamp: double (8 bytes)
    - progress_timestamp: double (8 bytes)
    - memory_usage_mb: double (8 bytes)
    - state: 16 bytes string
    """
    
    STRUCT_FORMAT = "ddd16s"
    STRUCT_SIZE = struct.calcsize(STRUCT_FORMAT)
    SHM_NAME = "aria_watchdog_heartbeat"
    
    def __init__(self, create: bool = False) -> None:
        self._shm: shared_memory.SharedMemory | None = None
        self._create = create
    
    def connect(self) -> bool:
        """Connect to or create shared memory."""
        try:
            if self._create:
                try:
                    # Try to unlink existing
                    shm = shared_memory.SharedMemory(name=self.SHM_NAME)
                    shm.close()
                    shm.unlink()
                except FileNotFoundError:
                    pass
                
                self._shm = shared_memory.SharedMemory(
                    name=self.SHM_NAME,
                    create=True,
                    size=self.STRUCT_SIZE
                )
            else:
                self._shm = shared_memory.SharedMemory(name=self.SHM_NAME)
            return True
        except Exception as e:
            logger.error(f"Failed to connect to shared memory: {e}")
            return False
    
    def write(self, data: HeartbeatData) -> None:
        """Write heartbeat data."""
        if not self._shm:
            return
        
        packed = struct.pack(
            self.STRUCT_FORMAT,
            data.timestamp,
            data.progress_timestamp,
            data.memory_usage_mb,
            data.state.encode()[:16].ljust(16, b'\x00')
        )
        self._shm.buf[:self.STRUCT_SIZE] = packed
    
    def read(self) -> HeartbeatData:
        """Read heartbeat data."""
        if not self._shm:
            return HeartbeatData()
        
        packed = bytes(self._shm.buf[:self.STRUCT_SIZE])
        timestamp, progress, memory, state_bytes = struct.unpack(
            self.STRUCT_FORMAT, packed
        )
        
        return HeartbeatData(
            timestamp=timestamp,
            progress_timestamp=progress,
            memory_usage_mb=memory,
            state=state_bytes.rstrip(b'\x00').decode()
        )
    
    def close(self) -> None:
        """Close shared memory."""
        if self._shm:
            self._shm.close()
            if self._create:
                try:
                    self._shm.unlink()
                except Exception:
                    pass


class HeartbeatSender:
    """
    Heartbeat sender for ARIA main process.
    
    Usage in ARIA:
        sender = HeartbeatSender()
        sender.start()
        
        # Call when progress is made:
        sender.register_progress()
    """
    
    def __init__(self, interval: float = 5.0) -> None:
        self._interval = interval
        self._shm = SharedHeartbeat(create=False)
        self._running = False
        self._thread: threading.Thread | None = None
        self._last_progress = time.time()
    
    def start(self) -> bool:
        """Start heartbeat sender."""
        if not self._shm.connect():
            logger.warning("Watchdog not running, heartbeat disabled")
            return False
        
        self._running = True
        self._thread = threading.Thread(target=self._send_loop, daemon=True)
        self._thread.start()
        return True
    
    def stop(self) -> None:
        """Stop heartbeat sender."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
    
    def register_progress(self) -> None:
        """Register that progress was made."""
        self._last_progress = time.time()
    
    def _send_loop(self) -> None:
        """Send heartbeats periodically."""
        import psutil
        
        while self._running:
            try:
                process = psutil.Process()
                memory_mb = process.memory_info().rss / (1024 * 1024)
                
                self._shm.write(HeartbeatData(
                    timestamp=time.time(),
                    progress_timestamp=self._last_progress,
                    memory_usage_mb=memory_mb,
                    state="running"
                ))
            except Exception as e:
                logger.debug(f"Heartbeat send error: {e}")
            
            time.sleep(self._interval)


class ProcessSupervisor:
    """Supervises the ARIA process."""
    
    def __init__(self, config: WatchdogConfig) -> None:
        self._config = config
        self._process: subprocess.Popen | None = None
        self._state = ProcessState.STOPPED
        self._restart_times: list[datetime] = []
    
    @property
    def state(self) -> ProcessState:
        """Get current process state."""
        return self._state
    
    def start_process(self, command: list[str]) -> bool:
        """Start the ARIA process."""
        if self._state == ProcessState.RUNNING:
            return True
        
        try:
            self._state = ProcessState.STARTING
            logger.info(f"Starting ARIA: {' '.join(command)}")
            
            self._process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True,  # Own process group
            )
            
            # Write PID file
            self._config.pid_file.write_text(str(self._process.pid))
            
            self._state = ProcessState.RUNNING
            logger.info(f"ARIA started with PID {self._process.pid}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start ARIA: {e}")
            self._state = ProcessState.STOPPED
            return False
    
    def stop_process(self, graceful: bool = True) -> bool:
        """Stop the ARIA process."""
        if self._process is None:
            self._state = ProcessState.STOPPED
            return True
        
        self._state = ProcessState.STOPPING
        
        try:
            if graceful:
                # Try graceful shutdown first
                self._process.terminate()
                try:
                    self._process.wait(timeout=self._config.graceful_shutdown_timeout)
                except subprocess.TimeoutExpired:
                    logger.warning("Graceful shutdown timed out, killing")
                    self._process.kill()
            else:
                self._process.kill()
            
            self._process.wait()
            self._state = ProcessState.STOPPED
            
            # Remove PID file
            try:
                self._config.pid_file.unlink()
            except Exception:
                pass
            
            logger.info("ARIA stopped")
            return True
            
        except Exception as e:
            logger.error(f"Failed to stop ARIA: {e}")
            return False
    
    def restart_process(self, command: list[str]) -> bool:
        """Restart the ARIA process."""
        # Check restart limit
        now = datetime.utcnow()
        hour_ago = now - timedelta(hours=1)
        self._restart_times = [t for t in self._restart_times if t > hour_ago]
        
        if len(self._restart_times) >= self._config.max_restarts_per_hour:
            logger.error(f"Restart limit reached ({self._config.max_restarts_per_hour}/hour)")
            return False
        
        self._restart_times.append(now)
        
        logger.info("Restarting ARIA...")
        self.stop_process(graceful=True)
        time.sleep(self._config.restart_delay_seconds)
        return self.start_process(command)
    
    def is_running(self) -> bool:
        """Check if process is running."""
        if self._process is None:
            return False
        
        poll = self._process.poll()
        if poll is not None:
            self._state = ProcessState.CRASHED
            return False
        return True
    
    def get_exit_code(self) -> int | None:
        """Get exit code if crashed."""
        if self._process is None:
            return None
        return self._process.poll()


class WatchdogDaemon:
    """
    Main watchdog daemon.
    
    Runs as independent process monitoring ARIA.
    """
    
    def __init__(
        self,
        config: WatchdogConfig,
        aria_command: list[str],
    ) -> None:
        self._config = config
        self._aria_command = aria_command
        self._supervisor = ProcessSupervisor(config)
        self._shm = SharedHeartbeat(create=True)
        self._running = False
    
    def run(self) -> None:
        """Main daemon loop."""
        # Setup logging
        logging.basicConfig(
            filename=str(self._config.log_file),
            level=logging.INFO,
            format="%(asctime)s - %(levelname)s - %(message)s"
        )
        
        # Setup signal handlers
        signal.signal(signal.SIGTERM, self._handle_shutdown)
        signal.signal(signal.SIGINT, self._handle_shutdown)
        
        logger.info("Watchdog daemon starting...")
        
        if not self._shm.connect():
            logger.error("Failed to create shared memory")
            return
        
        self._running = True
        
        # Start ARIA
        if not self._supervisor.start_process(self._aria_command):
            logger.error("Failed to start ARIA initially")
            return
        
        # Main monitoring loop
        last_heartbeat = time.time()
        missed_heartbeats = 0
        
        while self._running:
            try:
                time.sleep(self._config.heartbeat_interval_seconds)
                
                # Check process is alive
                if not self._supervisor.is_running():
                    exit_code = self._supervisor.get_exit_code()
                    logger.warning(f"ARIA crashed with exit code {exit_code}")
                    self._supervisor.restart_process(self._aria_command)
                    continue
                
                # Read heartbeat
                heartbeat = self._shm.read()
                
                # Check heartbeat freshness
                if heartbeat.timestamp > last_heartbeat:
                    last_heartbeat = heartbeat.timestamp
                    missed_heartbeats = 0
                else:
                    missed_heartbeats += 1
                    logger.warning(f"Missed heartbeat #{missed_heartbeats}")
                
                # Too many missed heartbeats
                if missed_heartbeats >= self._config.missed_heartbeat_threshold:
                    logger.error("Too many missed heartbeats, restarting ARIA")
                    self._supervisor.restart_process(self._aria_command)
                    missed_heartbeats = 0
                    continue
                
                # Check for hang (no progress)
                if self._config.hang_detection_enabled:
                    progress_age = time.time() - heartbeat.progress_timestamp
                    if progress_age > self._config.no_progress_timeout_seconds:
                        logger.error(f"No progress for {progress_age:.0f}s, restarting ARIA")
                        self._supervisor.state = ProcessState.HUNG
                        self._supervisor.restart_process(self._aria_command)
                        continue
                
                # Check memory
                if self._config.memory_limit_mb:
                    if heartbeat.memory_usage_mb > self._config.memory_limit_mb:
                        logger.error(f"Memory limit exceeded ({heartbeat.memory_usage_mb:.0f}MB), restarting")
                        self._supervisor.restart_process(self._aria_command)
                        continue
                
            except Exception as e:
                logger.error(f"Watchdog error: {e}")
        
        # Cleanup
        self._supervisor.stop_process()
        self._shm.close()
        logger.info("Watchdog daemon stopped")
    
    def _handle_shutdown(self, signum, frame) -> None:
        """Handle shutdown signal."""
        logger.info(f"Received signal {signum}, shutting down...")
        self._running = False


def start_watchdog(aria_command: list[str], config: WatchdogConfig | None = None) -> None:
    """Start watchdog as daemon process."""
    config = config or WatchdogConfig()
    daemon = WatchdogDaemon(config, aria_command)
    daemon.run()


# For ARIA to use
_heartbeat_sender: HeartbeatSender | None = None


def init_heartbeat() -> bool:
    """Initialize heartbeat sender in ARIA."""
    global _heartbeat_sender
    _heartbeat_sender = HeartbeatSender()
    return _heartbeat_sender.start()


def register_progress() -> None:
    """Register progress event."""
    if _heartbeat_sender:
        _heartbeat_sender.register_progress()
```

---

### 🆕 گام ۱۸.۵: External Watchdog Integration (یکپارچه‌سازی Watchdog خارجی)

#### چرا این مهم است؟

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    External Watchdog Integration                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ❌ فقط Internal Watchdog:                                                 │
│     - اگر ARIA process tree crash کند، watchdog هم می‌میرد                  │
│     - برای production deployment کافی نیست                                │
│                                                                             │
│  ✅ با External Watchdog:                                                  │
│     - systemd service (Linux)                                               │
│     - Kubernetes liveness/readiness probes                                 │
│     - Docker healthcheck                                                    │
│     - Independent از ARIA process                                           │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### پرامپت Codex برای External Watchdog Integration

```
Create external watchdog integration files:

Goal:
Integrate ARIA watchdog with systemd, Kubernetes, and Docker for production deployment.

Requirements:
1. systemd Service File:
   - aria.service with watchdog support
   - Restart policy
   - Health check script
   - Logging configuration

2. Kubernetes Deployment:
   - Liveness probe (HTTP /health endpoint)
   - Readiness probe (HTTP /ready endpoint)
   - Startup probe
   - Resource limits
   - Health check script

3. Docker Healthcheck:
   - HEALTHCHECK instruction
   - Health check script
   - Interval, timeout, retries

4. Health Check Endpoints:
   - GET /health → liveness (is process alive?)
   - GET /ready → readiness (can accept requests?)
   - GET /health/detailed → detailed health status

Context:
- Production deployment
- System-level monitoring
- Independent of ARIA internal watchdog
- Standard deployment patterns

Code style:
- Shell scripts
- YAML configs
- Clear error codes
- Logging
```

```bash
# scripts/systemd/aria.service
[Unit]
Description=ARIA AI Agent
After=network.target

[Service]
Type=notify
ExecStart=/usr/local/bin/aria start
ExecReload=/bin/kill -HUP $MAINPID
Restart=always
RestartSec=10
WatchdogSec=30
NotifyAccess=all

[Install]
WantedBy=multi-user.target
```

```yaml
# k8s/aria-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: aria
spec:
  replicas: 1
  template:
    spec:
      containers:
      - name: aria
        image: aria:latest
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 5
        startupProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 0
          periodSeconds: 5
          timeoutSeconds: 3
          failureThreshold: 30
```

```dockerfile
# Dockerfile (excerpt)
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1
```

```python
# src/aria/api/routes/health.py
"""
Health check endpoints for external watchdog integration.
"""

from fastapi import APIRouter, status
from pydantic import BaseModel

router = APIRouter(prefix="/health", tags=["health"])


class HealthStatus(BaseModel):
    """Health status response."""
    status: str  # "healthy", "degraded", "unhealthy"
    timestamp: str
    version: str
    checks: dict[str, bool]


@router.get("", status_code=status.HTTP_200_OK)
async def health_check() -> HealthStatus:
    """Liveness probe - is the process alive?"""
    # Check if main process is running
    return HealthStatus(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        version="1.0.0",
        checks={"process": True}
    )


@router.get("/ready", status_code=status.HTTP_200_OK)
async def readiness_check() -> HealthStatus:
    """Readiness probe - can accept requests?"""
    # Check if all dependencies are ready
    checks = {
        "api": True,
        "database": await check_database(),
        "event_bus": await check_event_bus(),
    }
    
    status_val = "healthy" if all(checks.values()) else "unhealthy"
    return HealthStatus(
        status=status_val,
        timestamp=datetime.now().isoformat(),
        version="1.0.0",
        checks=checks
    )
```

```yaml
# config/resilience.yaml (extended)

watchdog:
  # Internal watchdog (existing)
  internal:
    enabled: true
    heartbeat_interval_seconds: 10
    heartbeat_timeout_seconds: 30
  
  # External watchdog integration
  external:
    enabled: true
    health_check_interval_seconds: 30
    health_check_timeout_seconds: 5
    
    # systemd integration
    systemd:
      enabled: true
      watchdog_sec: 30
      notify_access: "all"
    
    # Kubernetes integration
    kubernetes:
      enabled: true
      liveness_probe_path: "/health"
      readiness_probe_path: "/ready"
      startup_probe_path: "/health"
    
    # Docker integration
    docker:
      enabled: true
      healthcheck_interval: 30
      healthcheck_timeout: 5
      healthcheck_retries: 3
```

---

### 🆕 گام ۱۷: Memory Leak Detection (تشخیص نشت حافظه)

#### چرا این مهم است؟

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         Memory Leak Detection                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  مشکل:                                                                      │
│    • ARIA چند ساعت اجرا می‌شه                                                │
│    • Memory آرام آرام بالا می‌ره                                             │
│    • بعد ۸ ساعت → OOM Kill                                                  │
│    • کاربر: "چرا ARIA هر روز crash می‌کنه؟"                                 │
│                                                                             │
│  دلایل رایج Memory Leak در Python:                                          │
│    • Circular references                                                    │
│    • Cache های بدون limit                                                  │
│    • Event handlers که remove نمی‌شن                                        │
│    • Closures که reference نگه می‌دارن                                      │
│    • Global state که grow می‌کنه                                            │
│                                                                             │
│  ابزارهای استفاده‌شده:                                                      │
│    • tracemalloc (built-in Python)                                          │
│    • objgraph (object reference graphs)                                     │
│    • psutil (process memory)                                                │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### پرامپت Codex برای Memory Leak Detection

```
Create Memory Leak Detection in src/aria/core/resilience/memory_monitor.py:

Goal:
Continuous memory monitoring with leak detection for long-running ARIA processes.

Requirements:
1. MemorySnapshot:
   - timestamp
   - rss_mb (resident set size)
   - vms_mb (virtual memory size)
   - top_allocations (from tracemalloc)
   - object_counts (by type)

2. MemoryMonitor:
   - start() → begin monitoring in background thread
   - stop() → stop monitoring
   - take_snapshot() → manual snapshot
   - get_snapshots() → list of recent snapshots
   - compare_snapshots(old, new) → MemoryDiff

3. LeakDetector:
   - set_baseline() → establish normal memory
   - check_for_leak() → compare current vs baseline
   - get_growing_objects() → types with increasing count
   - get_allocation_hotspots() → where memory is being allocated

4. MemoryPressureHandler:
   - register_action(threshold, callback) → action at threshold
   - check_pressure() → current pressure level
   - trigger_cleanup() → run registered cleanup actions

5. Alerts:
   - on_leak_detected(callback)
   - on_pressure_warning(callback)
   - on_pressure_critical(callback)

6. Integration with tracemalloc:
   - Enable with minimal overhead
   - Snapshot comparison
   - Top allocation sites

7. Reporting:
   - generate_report() → human-readable leak report
   - export_for_analysis() → data for offline analysis

Context:
- Python 3.11+, tracemalloc, psutil, objgraph
- Must have minimal performance impact
- Background monitoring thread
- Integration with watchdog

Code style:
- Python 3.11+, async-friendly
- Full type hints
- Defensive programming
```

```python
# src/aria/core/resilience/memory_monitor.py
"""
Memory Leak Detection for ARIA.

Continuous monitoring with leak detection for long-running processes.
"""

from __future__ import annotations

import gc
import logging
import threading
import time
import tracemalloc
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable

import psutil

logger = logging.getLogger(__name__)


@dataclass
class MemorySnapshot:
    """Point-in-time memory snapshot."""
    
    timestamp: datetime
    rss_mb: float              # Resident Set Size
    vms_mb: float              # Virtual Memory Size
    percent: float             # Percentage of total RAM
    
    # tracemalloc data
    top_allocations: list[tuple[str, int]] = field(default_factory=list)
    total_allocated_mb: float = 0.0
    
    # Object counts
    object_counts: dict[str, int] = field(default_factory=dict)


@dataclass
class MemoryDiff:
    """Difference between two memory snapshots."""
    
    old_snapshot: MemorySnapshot
    new_snapshot: MemorySnapshot
    
    rss_diff_mb: float = 0.0
    vms_diff_mb: float = 0.0
    time_diff_seconds: float = 0.0
    
    # Growing allocations
    growing_allocations: list[tuple[str, int, int]] = field(default_factory=list)  # (file:line, old, new)
    
    # Object count changes
    object_growth: dict[str, int] = field(default_factory=dict)  # type -> count increase
    
    @property
    def growth_rate_mb_per_hour(self) -> float:
        """Memory growth rate in MB/hour."""
        if self.time_diff_seconds == 0:
            return 0.0
        return (self.rss_diff_mb / self.time_diff_seconds) * 3600
    
    @property
    def is_leak_suspected(self) -> bool:
        """Heuristic: is this likely a leak?"""
        # More than 50MB growth with positive rate
        return self.rss_diff_mb > 50 and self.growth_rate_mb_per_hour > 100


class MemoryMonitor:
    """
    Continuous memory monitoring with snapshot history.
    """
    
    def __init__(
        self,
        check_interval_seconds: float = 60.0,
        max_snapshots: int = 60,
        enable_tracemalloc: bool = True,
        tracemalloc_frames: int = 10,
    ) -> None:
        self._interval = check_interval_seconds
        self._max_snapshots = max_snapshots
        self._enable_tracemalloc = enable_tracemalloc
        self._tracemalloc_frames = tracemalloc_frames
        
        self._snapshots: list[MemorySnapshot] = []
        self._running = False
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        
        self._callbacks: dict[str, list[Callable]] = {
            "on_snapshot": [],
            "on_warning": [],
            "on_critical": [],
        }
        
        # Thresholds
        self._warning_threshold_percent = 70.0
        self._critical_threshold_percent = 85.0
    
    def start(self) -> None:
        """Start background monitoring."""
        if self._running:
            return
        
        if self._enable_tracemalloc:
            tracemalloc.start(self._tracemalloc_frames)
        
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        logger.info("Memory monitor started")
    
    def stop(self) -> None:
        """Stop monitoring."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5.0)
        
        if self._enable_tracemalloc:
            tracemalloc.stop()
        
        logger.info("Memory monitor stopped")
    
    def take_snapshot(self) -> MemorySnapshot:
        """Take a memory snapshot."""
        process = psutil.Process()
        mem_info = process.memory_info()
        
        snapshot = MemorySnapshot(
            timestamp=datetime.utcnow(),
            rss_mb=mem_info.rss / (1024 * 1024),
            vms_mb=mem_info.vms / (1024 * 1024),
            percent=process.memory_percent(),
        )
        
        # Add tracemalloc data
        if self._enable_tracemalloc:
            try:
                tm_snapshot = tracemalloc.take_snapshot()
                top_stats = tm_snapshot.statistics('lineno')[:20]
                
                snapshot.top_allocations = [
                    (str(stat.traceback), stat.size)
                    for stat in top_stats
                ]
                snapshot.total_allocated_mb = sum(
                    stat.size for stat in tm_snapshot.statistics('filename')
                ) / (1024 * 1024)
            except Exception as e:
                logger.debug(f"tracemalloc error: {e}")
        
        # Object counts (sample of common types)
        try:
            snapshot.object_counts = self._get_object_counts()
        except Exception as e:
            logger.debug(f"Object count error: {e}")
        
        return snapshot
    
    def get_snapshots(self, limit: int | None = None) -> list[MemorySnapshot]:
        """Get recent snapshots."""
        with self._lock:
            if limit:
                return list(self._snapshots[-limit:])
            return list(self._snapshots)
    
    def compare_snapshots(
        self,
        old: MemorySnapshot,
        new: MemorySnapshot,
    ) -> MemoryDiff:
        """Compare two snapshots."""
        diff = MemoryDiff(
            old_snapshot=old,
            new_snapshot=new,
            rss_diff_mb=new.rss_mb - old.rss_mb,
            vms_diff_mb=new.vms_mb - old.vms_mb,
            time_diff_seconds=(new.timestamp - old.timestamp).total_seconds(),
        )
        
        # Compare object counts
        for obj_type, new_count in new.object_counts.items():
            old_count = old.object_counts.get(obj_type, 0)
            if new_count > old_count:
                diff.object_growth[obj_type] = new_count - old_count
        
        return diff
    
    def on_snapshot(self, callback: Callable[[MemorySnapshot], None]) -> None:
        """Register callback for each snapshot."""
        self._callbacks["on_snapshot"].append(callback)
    
    def on_warning(self, callback: Callable[[MemorySnapshot], None]) -> None:
        """Register callback for warning threshold."""
        self._callbacks["on_warning"].append(callback)
    
    def on_critical(self, callback: Callable[[MemorySnapshot], None]) -> None:
        """Register callback for critical threshold."""
        self._callbacks["on_critical"].append(callback)
    
    def _monitor_loop(self) -> None:
        """Background monitoring loop."""
        while self._running:
            try:
                snapshot = self.take_snapshot()
                
                with self._lock:
                    self._snapshots.append(snapshot)
                    if len(self._snapshots) > self._max_snapshots:
                        self._snapshots.pop(0)
                
                # Call callbacks
                for cb in self._callbacks["on_snapshot"]:
                    try:
                        cb(snapshot)
                    except Exception as e:
                        logger.error(f"Snapshot callback error: {e}")
                
                # Check thresholds
                if snapshot.percent >= self._critical_threshold_percent:
                    for cb in self._callbacks["on_critical"]:
                        try:
                            cb(snapshot)
                        except Exception as e:
                            logger.error(f"Critical callback error: {e}")
                elif snapshot.percent >= self._warning_threshold_percent:
                    for cb in self._callbacks["on_warning"]:
                        try:
                            cb(snapshot)
                        except Exception as e:
                            logger.error(f"Warning callback error: {e}")
                
            except Exception as e:
                logger.error(f"Memory monitor error: {e}")
            
            time.sleep(self._interval)
    
    def _get_object_counts(self) -> dict[str, int]:
        """Get counts of common object types."""
        counts: dict[str, int] = defaultdict(int)
        
        # Force garbage collection first
        gc.collect()
        
        for obj in gc.get_objects():
            try:
                type_name = type(obj).__name__
                counts[type_name] += 1
            except Exception:
                pass
        
        # Return top 20
        sorted_counts = sorted(counts.items(), key=lambda x: x[1], reverse=True)
        return dict(sorted_counts[:20])


class LeakDetector:
    """
    Detects memory leaks by comparing snapshots over time.
    """
    
    def __init__(self, monitor: MemoryMonitor) -> None:
        self._monitor = monitor
        self._baseline: MemorySnapshot | None = None
        self._leak_callbacks: list[Callable[[MemoryDiff], None]] = []
    
    def set_baseline(self) -> None:
        """Set current memory as baseline."""
        self._baseline = self._monitor.take_snapshot()
        logger.info(f"Memory baseline set: {self._baseline.rss_mb:.1f} MB")
    
    def check_for_leak(self) -> MemoryDiff | None:
        """
        Check if there's a memory leak since baseline.
        
        Returns:
            MemoryDiff if leak suspected, None otherwise
        """
        if self._baseline is None:
            return None
        
        current = self._monitor.take_snapshot()
        diff = self._monitor.compare_snapshots(self._baseline, current)
        
        if diff.is_leak_suspected:
            logger.warning(
                f"Memory leak suspected: {diff.rss_diff_mb:.1f} MB growth "
                f"({diff.growth_rate_mb_per_hour:.1f} MB/hour)"
            )
            
            for cb in self._leak_callbacks:
                try:
                    cb(diff)
                except Exception as e:
                    logger.error(f"Leak callback error: {e}")
            
            return diff
        
        return None
    
    def on_leak_detected(self, callback: Callable[[MemoryDiff], None]) -> None:
        """Register callback for leak detection."""
        self._leak_callbacks.append(callback)
    
    def get_growing_objects(self) -> dict[str, int]:
        """Get object types that are growing."""
        if self._baseline is None:
            return {}
        
        current = self._monitor.take_snapshot()
        diff = self._monitor.compare_snapshots(self._baseline, current)
        return diff.object_growth
    
    def generate_report(self) -> str:
        """Generate human-readable leak report."""
        if self._baseline is None:
            return "No baseline set"
        
        current = self._monitor.take_snapshot()
        diff = self._monitor.compare_snapshots(self._baseline, current)
        
        lines = [
            "=" * 60,
            "ARIA Memory Leak Report",
            "=" * 60,
            f"Baseline: {self._baseline.timestamp.isoformat()}",
            f"Current:  {current.timestamp.isoformat()}",
            f"Duration: {diff.time_diff_seconds / 3600:.2f} hours",
            "",
            "Memory Usage:",
            f"  Baseline RSS: {self._baseline.rss_mb:.1f} MB",
            f"  Current RSS:  {current.rss_mb:.1f} MB",
            f"  Growth:       {diff.rss_diff_mb:.1f} MB",
            f"  Rate:         {diff.growth_rate_mb_per_hour:.1f} MB/hour",
            "",
            f"Leak Suspected: {'YES' if diff.is_leak_suspected else 'NO'}",
            "",
        ]
        
        if diff.object_growth:
            lines.append("Growing Object Types:")
            for obj_type, growth in sorted(
                diff.object_growth.items(),
                key=lambda x: x[1],
                reverse=True
            )[:10]:
                lines.append(f"  {obj_type}: +{growth}")
        
        if current.top_allocations:
            lines.append("")
            lines.append("Top Allocation Sites:")
            for site, size in current.top_allocations[:10]:
                lines.append(f"  {size / 1024:.1f} KB - {site[:60]}")
        
        lines.append("=" * 60)
        return "\n".join(lines)


# Singleton
_monitor: MemoryMonitor | None = None
_detector: LeakDetector | None = None


def get_memory_monitor() -> MemoryMonitor:
    global _monitor
    if _monitor is None:
        _monitor = MemoryMonitor()
    return _monitor


def get_leak_detector() -> LeakDetector:
    global _detector
    if _detector is None:
        _detector = LeakDetector(get_memory_monitor())
    return _detector
```

---

### 🆕 گام ۱۸: GPU OOM Recovery (بازیابی از خطای حافظه GPU)

#### چرا این مهم است؟

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          GPU OOM Recovery                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  مشکل:                                                                      │
│    • VLM با context بزرگ → CUDA out of memory                              │
│    • بدون recovery → task کاملاً fail می‌شه                                 │
│    • کاربر باید manual restart کنه                                         │
│                                                                             │
│  استراتژی Recovery:                                                         │
│    1. Catch OOM error                                                       │
│    2. Clear CUDA cache                                                      │
│    3. Reduce context/batch size                                             │
│    4. Retry with smaller load                                               │
│    5. Fallback to CPU if GPU fails                                         │
│                                                                             │
│  Prevention:                                                                │
│    • Monitor VRAM usage continuously                                        │
│    • Unload unused models before loading new ones                           │
│    • Set max context limits based on available VRAM                        │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### پرامپت Codex برای GPU OOM Recovery

```
Create GPU OOM Recovery in src/aria/core/resilience/gpu_manager.py:

Goal:
GPU memory management with OOM prevention and recovery for ARIA's VLM operations.

Requirements:
1. GPUInfo:
   - device_id, name
   - total_memory_mb, used_memory_mb, free_memory_mb
   - utilization_percent
   - temperature (if available)

2. GPUMonitor:
   - get_gpu_info() → GPUInfo for each GPU
   - get_available_memory() → free VRAM
   - is_memory_critical() → approaching OOM?
   - on_high_utilization(callback)

3. VRAMManager:
   - reserve(size_mb, purpose) → reservation token
   - release(token) → free reservation
   - can_allocate(size_mb) → bool
   - get_reservations() → current reservations

4. OOMRecoveryStrategy:
   - attempt_recovery() → bool
   - Steps:
     a. torch.cuda.empty_cache()
     b. Unload inactive models
     c. Reduce context size
     d. Fallback to CPU

5. OOMHandler:
   - wrap_gpu_operation(func) → decorator that handles OOM
   - configure_retry(max_retries, context_reduction_percent)
   - on_oom_recovered(callback)
   - on_oom_failed(callback)

6. Preventive Actions:
   - auto_clear_cache_threshold (e.g., 85% VRAM)
   - model_unload_priority list
   - context_size_limits based on available VRAM

Context:
- PyTorch/CUDA environment
- Ollama for model management
- Works with Hot-Swap Model Loading (Phase 26)
- Windows + Linux compatible

Code style:
- Python 3.11+
- Handle cases where no GPU available
- Graceful fallback to CPU
```

```python
# src/aria/core/resilience/gpu_manager.py
"""
GPU OOM Recovery for ARIA.

GPU memory management with OOM prevention and recovery.
"""

from __future__ import annotations

import functools
import logging
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, TypeVar
from contextlib import contextmanager

logger = logging.getLogger(__name__)

# Type var for decorator
T = TypeVar("T")


@dataclass
class GPUInfo:
    """Information about a GPU device."""
    
    device_id: int
    name: str
    total_memory_mb: float
    used_memory_mb: float
    free_memory_mb: float
    utilization_percent: float
    temperature_celsius: float | None = None
    
    @property
    def usage_percent(self) -> float:
        """Memory usage percentage."""
        if self.total_memory_mb == 0:
            return 0.0
        return (self.used_memory_mb / self.total_memory_mb) * 100


class RecoveryAction(str, Enum):
    """Actions for OOM recovery."""
    
    CLEAR_CACHE = "clear_cache"
    UNLOAD_MODELS = "unload_models"
    REDUCE_CONTEXT = "reduce_context"
    REDUCE_BATCH = "reduce_batch"
    FALLBACK_CPU = "fallback_cpu"


@dataclass
class OOMEvent:
    """Record of an OOM event."""
    
    timestamp: datetime
    operation: str
    gpu_info: GPUInfo | None
    recovery_actions: list[RecoveryAction]
    recovered: bool
    final_error: str | None = None


class GPUMonitor:
    """
    Monitors GPU memory and utilization.
    """
    
    def __init__(self) -> None:
        self._callbacks: list[Callable[[GPUInfo], None]] = []
        self._high_util_threshold = 90.0
        self._critical_threshold = 85.0
    
    def get_gpu_info(self, device_id: int = 0) -> GPUInfo | None:
        """Get info for a specific GPU."""
        try:
            import torch
            if not torch.cuda.is_available():
                return None
            
            if device_id >= torch.cuda.device_count():
                return None
            
            props = torch.cuda.get_device_properties(device_id)
            
            # Get memory info
            total = props.total_memory / (1024 * 1024)
            reserved = torch.cuda.memory_reserved(device_id) / (1024 * 1024)
            allocated = torch.cuda.memory_allocated(device_id) / (1024 * 1024)
            free = total - reserved
            
            # Get utilization (requires pynvml or nvidia-smi)
            utilization = self._get_utilization(device_id)
            temperature = self._get_temperature(device_id)
            
            return GPUInfo(
                device_id=device_id,
                name=props.name,
                total_memory_mb=total,
                used_memory_mb=reserved,
                free_memory_mb=free,
                utilization_percent=utilization,
                temperature_celsius=temperature,
            )
            
        except ImportError:
            logger.debug("PyTorch not available for GPU monitoring")
            return None
        except Exception as e:
            logger.error(f"GPU info error: {e}")
            return None
    
    def get_all_gpus(self) -> list[GPUInfo]:
        """Get info for all GPUs."""
        gpus = []
        try:
            import torch
            for i in range(torch.cuda.device_count()):
                info = self.get_gpu_info(i)
                if info:
                    gpus.append(info)
        except Exception:
            pass
        return gpus
    
    def get_available_memory(self, device_id: int = 0) -> float:
        """Get available VRAM in MB."""
        info = self.get_gpu_info(device_id)
        return info.free_memory_mb if info else 0.0
    
    def is_memory_critical(self, device_id: int = 0) -> bool:
        """Check if memory usage is critical."""
        info = self.get_gpu_info(device_id)
        if info is None:
            return False
        return info.usage_percent >= self._critical_threshold
    
    def on_high_utilization(self, callback: Callable[[GPUInfo], None]) -> None:
        """Register callback for high utilization."""
        self._callbacks.append(callback)
    
    def _get_utilization(self, device_id: int) -> float:
        """Get GPU utilization percentage."""
        try:
            import pynvml
            pynvml.nvmlInit()
            handle = pynvml.nvmlDeviceGetHandleByIndex(device_id)
            util = pynvml.nvmlDeviceGetUtilizationRates(handle)
            return util.gpu
        except Exception:
            return 0.0
    
    def _get_temperature(self, device_id: int) -> float | None:
        """Get GPU temperature."""
        try:
            import pynvml
            pynvml.nvmlInit()
            handle = pynvml.nvmlDeviceGetHandleByIndex(device_id)
            temp = pynvml.nvmlDeviceGetTemperature(
                handle, pynvml.NVML_TEMPERATURE_GPU
            )
            return float(temp)
        except Exception:
            return None


class VRAMReservation:
    """A VRAM reservation token."""
    
    def __init__(
        self,
        token_id: str,
        size_mb: float,
        purpose: str,
    ) -> None:
        self.token_id = token_id
        self.size_mb = size_mb
        self.purpose = purpose
        self.created_at = datetime.utcnow()


class VRAMManager:
    """
    Manages VRAM reservations to prevent over-allocation.
    """
    
    def __init__(self, device_id: int = 0) -> None:
        self._device_id = device_id
        self._reservations: dict[str, VRAMReservation] = {}
        self._lock = threading.Lock()
        self._counter = 0
    
    def reserve(self, size_mb: float, purpose: str) -> VRAMReservation | None:
        """Reserve VRAM for an operation."""
        with self._lock:
            if not self.can_allocate(size_mb):
                return None
            
            self._counter += 1
            token_id = f"vram_{self._counter}"
            
            reservation = VRAMReservation(token_id, size_mb, purpose)
            self._reservations[token_id] = reservation
            
            logger.debug(f"VRAM reserved: {size_mb:.0f}MB for {purpose}")
            return reservation
    
    def release(self, reservation: VRAMReservation) -> None:
        """Release a VRAM reservation."""
        with self._lock:
            if reservation.token_id in self._reservations:
                del self._reservations[reservation.token_id]
                logger.debug(f"VRAM released: {reservation.size_mb:.0f}MB")
    
    def can_allocate(self, size_mb: float) -> bool:
        """Check if allocation is possible."""
        monitor = get_gpu_monitor()
        available = monitor.get_available_memory(self._device_id)
        reserved = sum(r.size_mb for r in self._reservations.values())
        
        # Leave 10% buffer
        buffer = monitor.get_gpu_info(self._device_id)
        if buffer:
            buffer_mb = buffer.total_memory_mb * 0.10
        else:
            buffer_mb = 500  # Default 500MB buffer
        
        return (available - reserved - buffer_mb) >= size_mb
    
    def get_reservations(self) -> list[VRAMReservation]:
        """Get current reservations."""
        with self._lock:
            return list(self._reservations.values())


class OOMRecoveryConfig:
    """Configuration for OOM recovery."""
    
    def __init__(
        self,
        max_retries: int = 3,
        context_reduction_percent: float = 25.0,
        batch_reduction_factor: float = 0.5,
        fallback_to_cpu: bool = True,
        clear_cache_on_retry: bool = True,
    ) -> None:
        self.max_retries = max_retries
        self.context_reduction_percent = context_reduction_percent
        self.batch_reduction_factor = batch_reduction_factor
        self.fallback_to_cpu = fallback_to_cpu
        self.clear_cache_on_retry = clear_cache_on_retry


class OOMHandler:
    """
    Handles CUDA OOM errors with recovery strategies.
    """
    
    def __init__(self, config: OOMRecoveryConfig | None = None) -> None:
        self._config = config or OOMRecoveryConfig()
        self._oom_events: list[OOMEvent] = []
        self._recovered_callbacks: list[Callable[[OOMEvent], None]] = []
        self._failed_callbacks: list[Callable[[OOMEvent], None]] = []
    
    def handle_oom(
        self,
        func: Callable[..., T],
        *args,
        context_size: int | None = None,
        batch_size: int | None = None,
        **kwargs,
    ) -> T:
        """
        Execute function with OOM recovery.
        
        Args:
            func: Function to execute
            context_size: Current context size (for reduction)
            batch_size: Current batch size (for reduction)
        
        Returns:
            Function result
        
        Raises:
            RuntimeError: If all recovery attempts fail
        """
        current_context = context_size
        current_batch = batch_size
        actions_taken: list[RecoveryAction] = []
        
        for attempt in range(self._config.max_retries + 1):
            try:
                # Modify args if we've reduced sizes
                modified_kwargs = dict(kwargs)
                if current_context and "context_size" in kwargs:
                    modified_kwargs["context_size"] = current_context
                if current_batch and "batch_size" in kwargs:
                    modified_kwargs["batch_size"] = current_batch
                
                return func(*args, **modified_kwargs)
                
            except Exception as e:
                if not self._is_oom_error(e):
                    raise
                
                logger.warning(f"OOM error (attempt {attempt + 1}): {e}")
                
                if attempt >= self._config.max_retries:
                    # Try CPU fallback as last resort
                    if self._config.fallback_to_cpu:
                        try:
                            actions_taken.append(RecoveryAction.FALLBACK_CPU)
                            return self._run_on_cpu(func, *args, **kwargs)
                        except Exception as cpu_error:
                            logger.error(f"CPU fallback failed: {cpu_error}")
                    
                    # Record failed OOM
                    event = OOMEvent(
                        timestamp=datetime.utcnow(),
                        operation=func.__name__,
                        gpu_info=get_gpu_monitor().get_gpu_info(),
                        recovery_actions=actions_taken,
                        recovered=False,
                        final_error=str(e),
                    )
                    self._oom_events.append(event)
                    self._notify_failed(event)
                    raise RuntimeError(f"OOM recovery failed after {attempt + 1} attempts")
                
                # Recovery actions
                actions_taken.extend(self._attempt_recovery(
                    current_context, current_batch
                ))
                
                # Reduce sizes for next attempt
                if current_context:
                    reduction = int(current_context * self._config.context_reduction_percent / 100)
                    current_context = max(512, current_context - reduction)
                    logger.info(f"Reduced context to {current_context}")
                
                if current_batch:
                    current_batch = max(1, int(current_batch * self._config.batch_reduction_factor))
                    logger.info(f"Reduced batch to {current_batch}")
        
        raise RuntimeError("OOM recovery exhausted")
    
    def wrap(self, func: Callable[..., T]) -> Callable[..., T]:
        """Decorator to wrap function with OOM handling."""
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            return self.handle_oom(func, *args, **kwargs)
        return wrapper
    
    def on_oom_recovered(self, callback: Callable[[OOMEvent], None]) -> None:
        """Register callback for successful recovery."""
        self._recovered_callbacks.append(callback)
    
    def on_oom_failed(self, callback: Callable[[OOMEvent], None]) -> None:
        """Register callback for failed recovery."""
        self._failed_callbacks.append(callback)
    
    def get_oom_history(self) -> list[OOMEvent]:
        """Get OOM event history."""
        return list(self._oom_events)
    
    def _is_oom_error(self, error: Exception) -> bool:
        """Check if error is a CUDA OOM error."""
        error_str = str(error).lower()
        return any(phrase in error_str for phrase in [
            "out of memory",
            "cuda out of memory",
            "oom",
            "memory allocation failed",
        ])
    
    def _attempt_recovery(
        self,
        context_size: int | None,
        batch_size: int | None,
    ) -> list[RecoveryAction]:
        """Attempt recovery actions."""
        actions = []
        
        # Clear CUDA cache
        if self._config.clear_cache_on_retry:
            try:
                import torch
                torch.cuda.empty_cache()
                actions.append(RecoveryAction.CLEAR_CACHE)
                logger.info("Cleared CUDA cache")
            except Exception as e:
                logger.debug(f"Cache clear failed: {e}")
        
        # Force garbage collection
        import gc
        gc.collect()
        
        # Record context/batch reduction
        if context_size:
            actions.append(RecoveryAction.REDUCE_CONTEXT)
        if batch_size:
            actions.append(RecoveryAction.REDUCE_BATCH)
        
        return actions
    
    def _run_on_cpu(self, func: Callable, *args, **kwargs) -> Any:
        """Run function on CPU as fallback."""
        logger.info("Attempting CPU fallback...")
        
        try:
            import torch
            with torch.device("cpu"):
                return func(*args, **kwargs)
        except Exception:
            # Try without torch context
            return func(*args, **kwargs)
    
    def _notify_failed(self, event: OOMEvent) -> None:
        """Notify callbacks of failed recovery."""
        for cb in self._failed_callbacks:
            try:
                cb(event)
            except Exception as e:
                logger.error(f"OOM callback error: {e}")


@contextmanager
def gpu_memory_guard(
    required_mb: float,
    purpose: str,
    device_id: int = 0,
):
    """
    Context manager for GPU operations with memory guard.
    
    Usage:
        with gpu_memory_guard(2048, "VLM inference"):
            result = run_vlm_inference(image)
    """
    manager = get_vram_manager(device_id)
    reservation = manager.reserve(required_mb, purpose)
    
    if reservation is None:
        raise RuntimeError(f"Cannot allocate {required_mb}MB VRAM for {purpose}")
    
    try:
        yield reservation
    finally:
        manager.release(reservation)


# ─────────────────────────────────────────────────────────────────────────────
# Singletons
# ─────────────────────────────────────────────────────────────────────────────

_gpu_monitor: GPUMonitor | None = None
_vram_managers: dict[int, VRAMManager] = {}
_oom_handler: OOMHandler | None = None


def get_gpu_monitor() -> GPUMonitor:
    global _gpu_monitor
    if _gpu_monitor is None:
        _gpu_monitor = GPUMonitor()
    return _gpu_monitor


def get_vram_manager(device_id: int = 0) -> VRAMManager:
    if device_id not in _vram_managers:
        _vram_managers[device_id] = VRAMManager(device_id)
    return _vram_managers[device_id]


def get_oom_handler() -> OOMHandler:
    global _oom_handler
    if _oom_handler is None:
        _oom_handler = OOMHandler()
    return _oom_handler
```

---

## ✅ چک‌لیست تکمیل فاز ۱۲ (به‌روزرسانی شده)

### کامپوننت‌های هسته
- [ ] AgentState شامل `trace_id` و `execution_history` است
- [ ] ExecutionRecord در هر step ثبت می‌شود
- [ ] PolicyEvaluator قبل از اجرا policies را ارزیابی می‌کند
- [ ] Policy actions (block, require_human, etc.) کار می‌کنند
- [ ] UIRefResolver با multi-locator strategy کار می‌کند
- [ ] Confidence به‌روزرسانی می‌شود
- [ ] DesktopAdapter از PyWinAuto برای Window automation استفاده می‌کند
- [ ] UI element capabilities کار می‌کنند
- [ ] SkillExtractor از 3+ trace مشابه skill استخراج می‌کند
- [ ] Trace signature و similarity detection کار می‌کند

### 🆕 Event Bus Abstraction
- [ ] `EventBus` interface تعریف شده
- [ ] `InMemoryEventBus` پیاده‌سازی شده
- [ ] `RedisStreamsEventBus` پیاده‌سازی شده
- [ ] Factory برای انتخاب implementation کار می‌کند
- [ ] کد موجود به interface جدید migrate شده
- [ ] Dead letter queue کار می‌کند
- [ ] تست‌های Event Bus پاس می‌شوند

### 🆕 Graceful Degradation
- [ ] `src/aria/core/resilience/__init__.py` — Module init
- [ ] `src/aria/core/resilience/circuit_breaker.py` — Circuit breaker pattern
- [ ] `src/aria/core/resilience/fallback.py` — Fallback registry
- [ ] Circuit breaker برای Redis و Ollama فعال

### 🆕 Self-Healing & Auto-Recovery
- [ ] `src/aria/core/resilience/health.py` — Health monitor
- [ ] `src/aria/core/resilience/checks.py` — Built-in health checks
- [ ] Health checks برای Redis، Ollama، Memory، Disk فعال
- [ ] Recovery plans تعریف شده
- [ ] `config/resilience.yaml` — Resilience configuration

### 🆕 State Checkpointing
- [ ] `src/aria/core/resilience/checkpoint.py` — State checkpointing
- [ ] Time-based checkpointing کار می‌کند
- [ ] Event-based checkpointing کار می‌کند
- [ ] Multi-tier storage (memory → disk → encrypted) کار می‌کند
- [ ] Auto-restore from checkpoint کار می‌کند

### 🆕 Offline Queue
- [ ] `src/aria/core/resilience/offline_queue.py` — Offline queue
- [ ] SQLite-based durable queue کار می‌کند
- [ ] Priority queue با ۴ سطح کار می‌کند
- [ ] Connectivity detection کار می‌کند
- [ ] Auto-resume on reconnect کار می‌کند
- [ ] Action expiry کار می‌کند

### 🆕 Watchdog Process
- [ ] `src/aria/core/resilience/watchdog.py` — Watchdog daemon
- [ ] `scripts/systemd/aria.service` — 🆕 systemd service file
- [ ] `k8s/aria-deployment.yaml` — 🆕 Kubernetes deployment with probes
- [ ] `src/aria/api/routes/health.py` — 🆕 Health check endpoints
- [ ] `/health` endpoint works (liveness probe)
- [ ] `/ready` endpoint works (readiness probe)
- [ ] External watchdog integration works (systemd/k8s/Docker)
- [ ] SharedHeartbeat IPC کار می‌کند
- [ ] HeartbeatSender در ARIA کار می‌کند
- [ ] ProcessSupervisor auto-restart می‌کند
- [ ] HangDetector تشخیص می‌دهد
- [ ] Restart limit enforced می‌شود

### 🆕 Memory Leak Detection
- [ ] `src/aria/core/resilience/memory_monitor.py` — Memory monitor
- [ ] MemorySnapshot با tracemalloc کار می‌کند
- [ ] LeakDetector baseline comparison کار می‌کند
- [ ] Object growth tracking کار می‌کند
- [ ] Memory pressure callbacks کار می‌کنند
- [ ] Leak report generation کار می‌کند

### 🆕 GPU OOM Recovery
- [ ] `src/aria/core/resilience/gpu_manager.py` — GPU manager
- [ ] GPUMonitor VRAM tracking کار می‌کند
- [ ] VRAMManager reservations کار می‌کند
- [ ] OOMHandler recovery strategies کار می‌کند
- [ ] Context/batch reduction کار می‌کند
- [ ] CPU fallback کار می‌کند
- [ ] gpu_memory_guard context manager کار می‌کند

---

## 📎 خروجی‌های فاز

تغییرات در:
```
src/aria/
├── core/
│   ├── brain/
│   │   ├── state.py              # + trace_id, execution_history, ExecutionRecord
│   │   ├── graph.py              # به‌روز شده
│   │   ├── policy_evaluator.py   # جدید
│   │   └── nodes/
│   │       ├── planner.py        # به‌روز شده
│   │       └── executor.py       # + policy evaluation, execution recording
│   ├── hand/
│   │   ├── uiref_resolver.py     # جدید
│   │   └── capability.py         # به‌روز شده
│   ├── eye/
│   │   └── uiref.py              # + vision_bbox support
│   ├── learning/
│   │   ├── skill_extractor.py    # + trace similarity
│   │   └── policy_learner.py     # + pattern learning
│   └── resilience/               # 🆕 جدید - Graceful Degradation
│       ├── __init__.py
│       ├── circuit_breaker.py    # Circuit breaker pattern
│       ├── fallback.py           # Fallback registry
│       ├── health.py             # Health monitoring
│       └── checks.py             # Built-in health checks
├── adapters/
│   └── desktop/
│       └── adapter.py            # + PyWinAuto
├── events/                        # 🆕 جدید
│   └── bus/
│       ├── __init__.py
│       ├── interface.py          # EventBus ABC
│       ├── inmemory.py           # InMemoryEventBus
│       ├── redis_streams.py      # RedisStreamsEventBus  
│       └── factory.py            # create_event_bus()
└── utils/
    └── events.py                 # به‌روز شده - استفاده از EventBus

config/
└── resilience.yaml               # 🆕 تنظیمات resilience

tests/unit/events/
└── test_event_bus.py             # 🆕 تست‌های Event Bus
```

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 12 | Phase 11 (Vendor) | Phase 13 (Observability) |
| | | Phase 15 (Trust Envelope) |

---

## ➡️ فاز بعدی

[Phase 13: Observability + Latency Budget + Windows Signals](phase-13-observability.md)
