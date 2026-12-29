---
title: "Phase 12: Core Completion"
version: v1
date: "2026-02-04"
status: pending
priority: medium
---

# Phase 12: Core Completion

## 🎯 Phase Goal

Complete missing parts in core components:
- **Brain:** Add `trace_id`, `execution_history`, active Policy/Skill expansion
- **Hand:** Implement `UIRefResolver`, add PyWinAuto
- **Learning:** 3+ similar-trace algorithm, pattern-based policy learning
- **Schemas:** Complete `vision_bbox`, `error_handlers`, `priority`

> ⚠️ **Current Status:** These components work but lack some documented features.

## 📋 Prerequisites and Setup

### Pre-start Checklist

```bash
# ✅ Phases 10 and 11 must be completed
python -c "from aria.core.safety import get_safety_gate; print('Safety OK')"
python -c "from aria.core.brain import Brain; print('Brain OK')"
python -c "from aria.core.hand import get_hand; print('Hand OK')"
python -c "from aria.core.learning import get_learning_engine; print('Learning OK')"
```

### Main Files That Change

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
│   │   │   ├── uiref_resolver.py   # ← new
│   │   │   └── capability.py       # updated
│   │   ├── eye/
│   │   │   └── uiref.py            # + vision_bbox
│   │   └── learning/
│   │       ├── skill_extractor.py  # + trace similarity
│   │       └── policy_learner.py   # + pattern learning
│   ├── adapters/
│   │   └── desktop/
│   │       └── adapter.py          # + PyWinAuto
│   └── models/
│       └── schemas/                # ← new (optional)
└── config/
```

## 🔗 Reference Projects for This Phase

| Project | Type | Purpose |
|-------|-----|--------|
| **LangGraph** | 📖 Reference | State management patterns |
| **Stagehand** | 💡 Idea | Self-healing UIRef patterns |
| **pywinauto** | 📥 pip install | Windows desktop automation |

---

## Step 1: Complete AgentState in Brain

### Description
Add `trace_id` and `execution_history` fields as specified in docs but not yet implemented.

### Tasks
1. Add `trace_id` to AgentState
2. Add `execution_history` with ExecutionRecord model
3. Update `create_initial_state`

### Codex Prompt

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

## Step 2: Implement active Policy Evaluation

### Description
Currently policies are only placed in the prompt. Active policy evaluation before execution must be implemented.

### Tasks
1. PolicyEvaluator class
2. Integrate into ExecutorNode
3. Policy actions (require_human, block, retry, etc.)

### Codex Prompt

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

## Step 3: Implement UIRefResolver

### Description
Implement resolver that tries locators in confidence order.

### Tasks
1. UIRefResolver class
2. Multi-locator strategy
3. Integrate with BrowserAdapter

### Codex Prompt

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

## Step 4: Add PyWinAuto to DesktopAdapter

### Description
Currently only PyAutoGUI is used. PyWinAuto is needed for advanced Windows automation.

### Tasks
1. Add PyWinAuto support
2. Window management
3. UI Automation integration

### Codex Prompt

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

## Step 5: Complete Trace Similarity algorithm in Learning

### Description
Fully implement algorithm to detect 3+ similar traces for skill extraction.

### Tasks
1. Trace signature computation
2. Similarity comparison
3. Pattern extraction from multiple traces

### Codex Prompt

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

## ✅ Phase 12 Completion Checklist

- [ ] AgentState includes `trace_id` and `execution_history`
- [ ] ExecutionRecord recorded at each step
- [ ] PolicyEvaluator evaluates policies before execution
- [ ] Policy actions (block, require_human, etc.) work
- [ ] UIRefResolver works with multi-locator strategy
- [ ] Confidence is updated
- [ ] DesktopAdapter uses PyWinAuto for Window automation
- [ ] UI element capabilities work
- [ ] SkillExtractor extracts skill from 3+ similar traces
- [ ] Trace signature and similarity detection work
- [ ] Tests pass

---

## 📎 Phase Outputs

Changes in:
```
src/aria/core/
├── brain/
│   ├── state.py              # + trace_id, execution_history, ExecutionRecord
│   ├── graph.py              # updated
│   ├── policy_evaluator.py   # new
│   └── nodes/
│       ├── planner.py        # updated
│       └── executor.py       # + policy evaluation, execution recording
├── hand/
│   ├── uiref_resolver.py     # new
│   └── capability.py         # updated
├── eye/
│   └── uiref.py              # + vision_bbox support
└── learning/
    ├── skill_extractor.py    # + trace similarity
    └── policy_learner.py     # + pattern learning

src/aria/adapters/
└── desktop/
    └── adapter.py            # + PyWinAuto
```

---

## ➡️ Next Phase

[Phase 13: API & Observability Completion](phase-13-observability.md)
