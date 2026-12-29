---
title: "Phase 7: Learning Loop — حلقه یادگیری"
version: v1
date: "2026-02-02"
status: pending
---

# فاز ۷: Learning Loop

## 🎯 هدف فاز

پیاده‌سازی سیستم یادگیری ARIA:
- **Event Consumption** از Kafka
- **Skill Extraction** از traces موفق
- **Policy Learning** از human feedback
- **UIRef Refinement** از execution results

## 📋 پیش‌نیازها و Setup

### چک‌لیست قبل از شروع

```bash
# ✅ فاز ۰ تا ۶ تکمیل شده باشند
python -c "from aria.core.brain import Brain; print('Brain OK')"
python -c "from aria.core.eye import Eye; print('Eye OK')"
python -c "from aria.core.hand import get_hand; print('Hand OK')"
python -c "from aria.core.memory import MemoryManager; print('Memory OK')"
python -c "from aria.plugins.job_apply import JobApplyPlugin; print('JobApply OK')"
```

### سرویس‌های Docker که باید اجرا باشند

```bash
# همه سرویس‌ها باید running باشند
docker compose ps

# - redpanda (Kafka) ← مهم برای Learning
# - redis
# - qdrant
```

### Clone کردن OpenAdapt

```bash
cd vendor

# Clone OpenAdapt (1.5k stars) - Desktop learn-by-demo
git clone https://github.com/OpenAdaptAI/OpenAdapt.git openadapt
cd openadapt
rm -rf .git
cd ..

cd ..

# بررسی
ls vendor/openadapt/
```

### ایجاد ساختار aria_extensions برای OpenAdapt

```bash
mkdir -p vendor/openadapt/aria_extensions
touch vendor/openadapt/aria_extensions/__init__.py
touch vendor/openadapt/aria_extensions/skill_converter.py
touch vendor/openadapt/aria_extensions/recording_bridge.py
touch vendor/openadapt/UPSTREAM_VERSION.md
```

### تأیید Kafka Topics موجود هستند

```bash
# لیست topics
docker exec -it $(docker ps -qf "name=redpanda") rpk topic list

# باید این‌ها را ببینید:
# - hand.execution.v1
# - eye.perception.v1
# - human.action.v1
# - learning.artifact.v1
# - brain.plan.v1

# اگر نیستند، ایجاد کنید:
docker exec -it $(docker ps -qf "name=redpanda") rpk topic create hand.execution.v1 -p 4
docker exec -it $(docker ps -qf "name=redpanda") rpk topic create human.action.v1 -p 2
docker exec -it $(docker ps -qf "name=redpanda") rpk topic create learning.artifact.v1 -p 2
```

### ایجاد فولدرهای Artifacts

```bash
# فولدرها برای ذخیره artifacts
mkdir -p data/artifacts/skills
mkdir -p data/artifacts/policies
mkdir -p data/artifacts/uirefs
mkdir -p data/recordings
```

### Environment Variables

```bash
# اضافه کنید به .env
LEARNING_ENABLED=true
ARTIFACTS_DIR=data/artifacts
RECORDINGS_DIR=data/recordings
KAFKA_CONSUMER_GROUP_LEARNING=aria-learning
```

### فایل‌های config مورد نیاز

```yaml
# config/learning.yaml
learning:
  enabled: true
  
  # Skill extraction
  skill_extraction:
    min_steps: 3
    success_required: true
    auto_generalize: true
  
  # Policy learning
  policy_learning:
    from_corrections: true
    from_approvals: true
    from_rejections: true
    initial_confidence: 0.7
  
  # UIRef refinement
  uiref_refinement:
    confidence_increment: 0.05
    confidence_decrement: 0.15
    min_confidence: 0.1
  
  # Storage
  artifacts_dir: data/artifacts
  recordings_dir: data/recordings
```

### فایل‌هایی که از فازهای قبل باید موجود باشند

```
WorkFinder/
├── src/aria/
│   ├── core/
│   │   ├── brain/          # از فاز ۳
│   │   ├── eye/            # از فاز ۴
│   │   ├── hand/           # از فاز ۵
│   │   ├── memory/         # از فاز ۲
│   │   ├── llm/            # از فاز ۳
│   │   └── learning/
│   │       └── __init__.py # ← پر می‌کنیم
│   ├── adapters/
│   │   ├── kafka/          # از فاز ۱ - مهم!
│   │   └── ...
│   ├── plugins/
│   │   └── job_apply/      # از فاز ۶
│   └── models/
│       └── events/         # از فاز ۱ - مهم!
├── vendor/
│   ├── browser-use/        # از فاز ۵
│   ├── skyvern/            # از فاز ۵
│   ├── aihawk/             # از فاز ۶
│   └── openadapt/          # ← Clone می‌کنیم
│       ├── UPSTREAM_VERSION.md
│       └── aria_extensions/
├── config/
│   └── learning.yaml       # ← ایجاد می‌کنیم
├── data/
│   ├── artifacts/
│   │   ├── skills/
│   │   ├── policies/
│   │   └── uirefs/
│   └── recordings/
└── .env
```

### تست سریع Kafka Consumer

```python
# تست Kafka connection
python -c "
import asyncio
from aria.adapters.kafka import get_event_bus

async def test():
    bus = await get_event_bus()
    print('EventBus connected!')
    await bus.disconnect()

asyncio.run(test())
"
```

### تست Event Publishing

```python
# تست publishing event
python -c "
import asyncio
from aria.utils.events import event_context, EventEmitter
from aria.models.events import EventType

async def test():
    async with event_context(session_id='test_123') as emitter:
        event_id = await emitter.emit(
            EventType.HAND_EXECUTION_COMPLETED,
            {'capability': 'test', 'success': True}
        )
        print(f'Event published: {event_id}')

asyncio.run(test())
"
```

## 🔗 پروژه‌های مرجع این فاز

| پروژه | نوع | کاربرد |
|-------|-----|--------|
| **OpenAdapt** | 📦 Clone in `vendor/` | Learn-by-demo patterns (1.5k stars) |
| **AutoGen** | 💡 Idea | Feedback loops |
| **n8n** | 💡 Idea | Workflow learning |

---

## گام ۱: Learning Engine Base

### توضیح
پایه Learning Engine که events را consume می‌کند.

### کارها
1. LearningEngine class
2. Kafka consumer
3. Event routing

### پرامپت Codex

```
Create Learning Engine base in src/aria/core/learning/engine.py:

Reference: Docs/learning-loop.md

```python
import asyncio
from typing import Callable, Awaitable
from aria.adapters.kafka import get_event_bus
from aria.models.events import EventEnvelope, EventType
from aria.utils.logging import get_logger

logger = get_logger(__name__)

class LearningEngine:
    """
    ARIA Learning Engine.
    
    Consumes events from Kafka and triggers learning processes:
    - Skill extraction from successful executions
    - Policy updates from human feedback
    - UIRef refinement from failures
    """
    
    def __init__(self):
        self._handlers: dict[EventType, list[Callable]] = {}
        self._running = False
        self._task = None
    
    def register_handler(
        self,
        event_type: EventType,
        handler: Callable[[EventEnvelope], Awaitable[None]]
    ) -> None:
        """Register handler for event type."""
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)
    
    async def start(self) -> None:
        """Start consuming events."""
        if self._running:
            return
        
        self._running = True
        self._task = asyncio.create_task(self._consume_loop())
        logger.info("Learning engine started")
    
    async def stop(self) -> None:
        """Stop consuming events."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Learning engine stopped")
    
    async def _consume_loop(self) -> None:
        """Main consumption loop."""
        event_bus = await get_event_bus()
        
        # Subscribe to learning-relevant topics
        topics = [
            "hand.execution.v1",
            "human.action.v1",
            "eye.perception.v1",
            "session.lifecycle.v1"
        ]
        
        await event_bus.subscribe(
            topics,
            handler=self._handle_event,
            group_id="aria-learning"
        )
    
    async def _handle_event(self, event: EventEnvelope) -> None:
        """Route event to registered handlers."""
        handlers = self._handlers.get(event.event_type, [])
        
        for handler in handlers:
            try:
                await handler(event)
            except Exception as e:
                logger.exception(
                    "Handler failed",
                    event_type=event.event_type,
                    handler=handler.__name__
                )
    
    async def process_single_event(self, event: EventEnvelope) -> None:
        """Process a single event (for testing)."""
        await self._handle_event(event)

# Singleton
_learning_engine: LearningEngine | None = None

def get_learning_engine() -> LearningEngine:
    global _learning_engine
    if _learning_engine is None:
        _learning_engine = LearningEngine()
    return _learning_engine
```

---

## گام ۲: Skill Extractor

### توضیح
استخراج skills از traces موفق.

### کارها
1. SkillExtractor class
2. Pattern detection
3. Skill storage

### پرامپت Codex

```
Create Skill Extractor in src/aria/core/learning/skill_extractor.py:

Reference: Docs/learning-loop.md section 4 and OpenAdapt patterns

📦 Clone: OpenAdapt from vendor/openadapt/ for learn-by-demo

```python
from typing import Any
from aria.models.events import EventEnvelope, EventType
from aria.core.memory import SemanticMemory
from aria.core.llm import get_llm_client, Message, ModelRole
from aria.utils.logging import get_logger
import json

logger = get_logger(__name__)

class Skill:
    """Learned skill definition."""
    
    def __init__(
        self,
        skill_id: str,
        name: str,
        description: str,
        domain: str,
        trigger: str,
        steps: list[dict],
        parameters: list[str] = None,
        success_rate: float = 1.0
    ):
        self.skill_id = skill_id
        self.name = name
        self.description = description
        self.domain = domain
        self.trigger = trigger
        self.steps = steps
        self.parameters = parameters or []
        self.success_rate = success_rate
        self.use_count = 0
    
    def to_dict(self) -> dict:
        return {
            "skill_id": self.skill_id,
            "name": self.name,
            "description": self.description,
            "domain": self.domain,
            "trigger": self.trigger,
            "steps": self.steps,
            "parameters": self.parameters,
            "success_rate": self.success_rate,
            "use_count": self.use_count
        }

class SkillExtractor:
    """
    Extract reusable skills from successful execution traces.
    
    Analyzes sequences of actions that led to success and
    generalizes them into reusable skills.
    """
    
    def __init__(self):
        self.semantic_memory = SemanticMemory()
        self.llm = get_llm_client()
        self._pending_traces: dict[str, list[EventEnvelope]] = {}
    
    async def on_execution_event(self, event: EventEnvelope) -> None:
        """Handle execution events."""
        session_id = event.session_id
        
        # Collect events by session
        if session_id not in self._pending_traces:
            self._pending_traces[session_id] = []
        
        self._pending_traces[session_id].append(event)
        
        # Check if session completed successfully
        if event.event_type == EventType.BRAIN_STEP_COMPLETED:
            if event.payload.get("final_status") == "completed":
                await self._extract_from_trace(session_id)
    
    async def _extract_from_trace(self, session_id: str) -> None:
        """Extract skill from completed trace."""
        events = self._pending_traces.pop(session_id, [])
        
        if len(events) < 3:  # Too short to be a skill
            return
        
        # Build trace summary
        trace_summary = self._build_trace_summary(events)
        
        # Use LLM to analyze and extract skill
        skill_def = await self._analyze_trace(trace_summary)
        
        if skill_def:
            await self._save_skill(skill_def)
    
    def _build_trace_summary(self, events: list[EventEnvelope]) -> dict:
        """Build summary of execution trace."""
        actions = []
        goal = None
        domain = None
        
        for event in events:
            if event.event_type == EventType.BRAIN_PLAN_CREATED:
                goal = event.payload.get("goal")
                domain = event.payload.get("domain")
            
            elif event.event_type == EventType.HAND_EXECUTION_COMPLETED:
                actions.append({
                    "capability": event.payload.get("capability"),
                    "parameters": event.payload.get("parameters", {}),
                    "success": event.payload.get("success", True),
                    "result": event.payload.get("result", {})
                })
        
        return {
            "goal": goal,
            "domain": domain,
            "actions": actions,
            "total_steps": len(actions)
        }
    
    async def _analyze_trace(self, trace: dict) -> dict | None:
        """Use LLM to analyze trace and extract skill."""
        
        prompt = f"""Analyze this execution trace and extract a reusable skill.

Trace:
Goal: {trace.get('goal')}
Domain: {trace.get('domain')}
Actions: {json.dumps(trace.get('actions', []), indent=2)}

If this is a repeatable pattern that could be reused, output a skill definition:
{{
    "skill_id": "domain.action_name",
    "name": "Human readable name",
    "description": "What this skill does",
    "trigger": "When to use this skill",
    "steps": [
        {{"capability": "...", "parameters_template": {{}}}}
    ],
    "parameters": ["param1", "param2"]
}}

If this is too specific or not reusable, output: {{"skip": true, "reason": "..."}}
"""
        
        response = await self.llm.generate(
            [Message(role="user", content=prompt)],
            role=ModelRole.BRAIN,
            temperature=0.3
        )
        
        try:
            result = json.loads(response.content)
            if result.get("skip"):
                logger.debug("Trace not suitable for skill", reason=result.get("reason"))
                return None
            return result
        except:
            return None
    
    async def _save_skill(self, skill_def: dict) -> None:
        """Save extracted skill."""
        skill = Skill(
            skill_id=skill_def["skill_id"],
            name=skill_def["name"],
            description=skill_def["description"],
            domain=skill_def.get("domain", "general"),
            trigger=skill_def.get("trigger", ""),
            steps=skill_def.get("steps", []),
            parameters=skill_def.get("parameters", [])
        )
        
        await self.semantic_memory.add_skill(
            skill.skill_id,
            skill.to_dict(),
            skill.description
        )
        
        logger.info(
            "Skill extracted and saved",
            skill_id=skill.skill_id,
            steps=len(skill.steps)
        )
```

---

## گام ۳: Policy Learner

### توضیح
یادگیری policies از human feedback.

### کارها
1. PolicyLearner class
2. Feedback processing
3. Policy update logic

### پرامپت Codex

```
Create Policy Learner in src/aria/core/learning/policy_learner.py:

Reference: Docs/learning-loop.md section 5

```python
from typing import Any
from aria.models.events import EventEnvelope, EventType
from aria.core.memory import SemanticMemory
from aria.utils.logging import get_logger
from datetime import datetime

logger = get_logger(__name__)

class Policy:
    """Decision policy definition."""
    
    def __init__(
        self,
        policy_id: str,
        name: str,
        domain: str,
        condition: str,
        action: str,
        confidence: float = 0.5,
        source: str = "learned"
    ):
        self.policy_id = policy_id
        self.name = name
        self.domain = domain
        self.condition = condition  # When this policy applies
        self.action = action  # What to do
        self.confidence = confidence
        self.source = source
        self.created_at = datetime.utcnow()
        self.applied_count = 0
        self.success_count = 0
    
    def to_dict(self) -> dict:
        return {
            "policy_id": self.policy_id,
            "name": self.name,
            "domain": self.domain,
            "condition": self.condition,
            "action": self.action,
            "confidence": self.confidence,
            "source": self.source,
            "success_rate": self.success_count / max(1, self.applied_count)
        }

class PolicyLearner:
    """
    Learn decision policies from human feedback.
    
    Analyzes human corrections, approvals, and rejections
    to build decision rules.
    """
    
    def __init__(self):
        self.semantic_memory = SemanticMemory()
        self._feedback_buffer: list[dict] = []
    
    async def on_human_feedback(self, event: EventEnvelope) -> None:
        """Handle human feedback events."""
        feedback_type = event.payload.get("type")
        
        if feedback_type == "correction":
            await self._process_correction(event)
        
        elif feedback_type == "approval":
            await self._process_approval(event)
        
        elif feedback_type == "rejection":
            await self._process_rejection(event)
    
    async def _process_correction(self, event: EventEnvelope) -> None:
        """Process human correction to learn policy."""
        original_action = event.payload.get("original_action")
        corrected_action = event.payload.get("corrected_action")
        context = event.payload.get("context", {})
        
        if not original_action or not corrected_action:
            return
        
        # Create policy from correction
        policy = Policy(
            policy_id=f"correction_{event.event_id[:8]}",
            name=f"Correction: {original_action.get('type', 'unknown')}",
            domain=context.get("domain", "general"),
            condition=self._extract_condition(context),
            action=f"Instead of {original_action}, do {corrected_action}",
            confidence=0.7,  # Human corrections have high initial confidence
            source="human_correction"
        )
        
        await self._save_policy(policy)
        
        logger.info(
            "Policy learned from correction",
            policy_id=policy.policy_id
        )
    
    async def _process_approval(self, event: EventEnvelope) -> None:
        """Process approval to reinforce existing policies."""
        action = event.payload.get("action")
        context = event.payload.get("context", {})
        
        # Find matching policies and increase confidence
        condition = self._extract_condition(context)
        policies = await self.semantic_memory.find_policies(condition)
        
        for p in policies:
            if p.get("action") == action:
                # Increase confidence
                p["confidence"] = min(1.0, p.get("confidence", 0.5) + 0.1)
                await self.semantic_memory.add_policy(
                    p["policy_id"],
                    p,
                    p.get("name", "")
                )
    
    async def _process_rejection(self, event: EventEnvelope) -> None:
        """Process rejection to create negative policy."""
        rejected_action = event.payload.get("action")
        reason = event.payload.get("reason", "")
        context = event.payload.get("context", {})
        
        # Create "don't do this" policy
        policy = Policy(
            policy_id=f"rejection_{event.event_id[:8]}",
            name=f"Avoid: {rejected_action.get('type', 'unknown')}",
            domain=context.get("domain", "general"),
            condition=self._extract_condition(context),
            action=f"DO NOT: {rejected_action}. Reason: {reason}",
            confidence=0.8,
            source="human_rejection"
        )
        
        await self._save_policy(policy)
    
    def _extract_condition(self, context: dict) -> str:
        """Extract condition from context."""
        parts = []
        
        if context.get("page_type"):
            parts.append(f"page_type={context['page_type']}")
        
        if context.get("domain"):
            parts.append(f"domain={context['domain']}")
        
        if context.get("step_type"):
            parts.append(f"step={context['step_type']}")
        
        return " AND ".join(parts) if parts else "general"
    
    async def _save_policy(self, policy: Policy) -> None:
        """Save policy to semantic memory."""
        await self.semantic_memory.add_policy(
            policy.policy_id,
            policy.to_dict(),
            f"{policy.name}: {policy.condition} -> {policy.action}"
        )
```

---

## گام ۴: UIRef Refiner

### توضیح
بهبود UIRefs بر اساس نتایج execution.

### کارها
1. UIRefRefiner class
2. Confidence updates
3. Locator optimization

### پرامپت Codex

```
Create UIRef Refiner in src/aria/core/learning/uiref_refiner.py:

Reference: Stagehand self-healing patterns

💡 Idea from Stagehand: Self-healing UIRef که با شکست adapt می‌شود

```python
from aria.models.events import EventEnvelope, EventType
from aria.core.eye.uiref import UIRef, LocatorType, get_uiref_extractor
from aria.core.memory import SemanticMemory
from aria.utils.logging import get_logger
from datetime import datetime

logger = get_logger(__name__)

class UIRefRefiner:
    """
    Refine UIRefs based on execution results.
    
    - Increase confidence for successful locators
    - Decrease confidence for failed locators
    - Learn new locators from successful actions
    """
    
    def __init__(self):
        self.semantic_memory = SemanticMemory()
        self.uiref_extractor = get_uiref_extractor()
    
    async def on_execution_result(self, event: EventEnvelope) -> None:
        """Handle execution events to refine UIRefs."""
        success = event.payload.get("success", False)
        capability = event.payload.get("capability", "")
        
        # Only process UI interaction capabilities
        if not capability.startswith("web.") and not capability.startswith("desktop."):
            return
        
        uiref_id = event.payload.get("uiref_id")
        locator_type = event.payload.get("locator_type")
        
        if uiref_id and locator_type:
            await self._update_confidence(uiref_id, locator_type, success)
        
        # If failed but has element info, try to learn new locator
        if not success and event.payload.get("element_info"):
            await self._learn_new_locator(event)
    
    async def _update_confidence(
        self,
        uiref_id: str,
        locator_type: str,
        success: bool
    ) -> None:
        """Update confidence for a locator."""
        uiref_data = await self.semantic_memory.get_uiref(uiref_id)
        
        if not uiref_data:
            return
        
        uiref = UIRef(**uiref_data)
        
        # Find and update the locator
        for locator in uiref.locators:
            if locator.type.value == locator_type:
                if success:
                    locator.confidence = min(1.0, locator.confidence + 0.05)
                    locator.last_success = datetime.utcnow().isoformat()
                else:
                    locator.confidence = max(0.0, locator.confidence - 0.15)
                break
        
        # Re-sort locators by confidence
        uiref.locators.sort(key=lambda l: l.confidence, reverse=True)
        
        # Save updated UIRef
        await self.semantic_memory.add_uiref(
            uiref.uiref_id,
            uiref.model_dump(),
            uiref.description
        )
        
        logger.debug(
            "UIRef confidence updated",
            uiref_id=uiref_id,
            locator_type=locator_type,
            success=success
        )
    
    async def _learn_new_locator(self, event: EventEnvelope) -> None:
        """Learn new locator from element info."""
        element_info = event.payload.get("element_info", {})
        uiref_id = event.payload.get("uiref_id")
        
        if not uiref_id:
            return
        
        uiref_data = await self.semantic_memory.get_uiref(uiref_id)
        if not uiref_data:
            return
        
        uiref = UIRef(**uiref_data)
        
        # Try to extract new locator from element info
        new_locators = []
        
        if element_info.get("id"):
            new_locators.append({
                "type": LocatorType.CSS.value,
                "value": f"#{element_info['id']}",
                "confidence": 0.6
            })
        
        if element_info.get("aria_label"):
            new_locators.append({
                "type": LocatorType.ARIA_LABEL.value,
                "value": element_info["aria_label"],
                "confidence": 0.7
            })
        
        if element_info.get("text"):
            new_locators.append({
                "type": LocatorType.TEXT.value,
                "value": element_info["text"],
                "confidence": 0.5
            })
        
        # Add new locators that don't exist
        existing_values = {l.value for l in uiref.locators}
        for loc in new_locators:
            if loc["value"] not in existing_values:
                uiref.locators.append(Locator(**loc))
        
        # Save updated UIRef
        await self.semantic_memory.add_uiref(
            uiref.uiref_id,
            uiref.model_dump(),
            uiref.description
        )
        
        logger.info(
            "New locators learned for UIRef",
            uiref_id=uiref_id,
            new_count=len(new_locators)
        )
    
    async def cleanup_low_confidence(self, threshold: float = 0.1) -> int:
        """Remove locators with very low confidence."""
        # This would iterate through all UIRefs and clean up
        # Implementation depends on semantic memory iteration capability
        pass
```

---

## گام ۵: Learning Registration

### توضیح
ثبت همه handlers در Learning Engine.

### کارها
1. Wire up handlers
2. Start/stop logic
3. Integration tests

### پرامپت Codex

```
Create Learning system initialization in src/aria/core/learning/__init__.py:

```python
"""
ARIA Learning System.

Learns from:
- Successful execution traces → Skills
- Human feedback → Policies
- Execution results → UIRef refinement
"""

from aria.core.learning.engine import LearningEngine, get_learning_engine
from aria.core.learning.skill_extractor import SkillExtractor, Skill
from aria.core.learning.policy_learner import PolicyLearner, Policy
from aria.core.learning.uiref_refiner import UIRefRefiner
from aria.models.events import EventType

__all__ = [
    "LearningEngine",
    "get_learning_engine",
    "SkillExtractor",
    "Skill",
    "PolicyLearner",
    "Policy",
    "UIRefRefiner",
    "setup_learning",
]

async def setup_learning() -> LearningEngine:
    """
    Setup and start the learning system.
    
    Registers all handlers and starts event consumption.
    """
    engine = get_learning_engine()
    
    # Create components
    skill_extractor = SkillExtractor()
    policy_learner = PolicyLearner()
    uiref_refiner = UIRefRefiner()
    
    # Register handlers
    
    # Skill extraction from executions
    engine.register_handler(
        EventType.HAND_EXECUTION_COMPLETED,
        skill_extractor.on_execution_event
    )
    engine.register_handler(
        EventType.BRAIN_STEP_COMPLETED,
        skill_extractor.on_execution_event
    )
    
    # Policy learning from human feedback
    engine.register_handler(
        EventType.HUMAN_FEEDBACK_RECEIVED,
        policy_learner.on_human_feedback
    )
    engine.register_handler(
        EventType.HUMAN_CORRECTION_RECEIVED,
        policy_learner.on_human_feedback
    )
    
    # UIRef refinement from execution results
    engine.register_handler(
        EventType.HAND_EXECUTION_COMPLETED,
        uiref_refiner.on_execution_result
    )
    engine.register_handler(
        EventType.HAND_EXECUTION_FAILED,
        uiref_refiner.on_execution_result
    )
    
    # Start the engine
    await engine.start()
    
    return engine
```

Also create tests/integration/test_learning.py:
```python
import pytest
from aria.core.learning import setup_learning, get_learning_engine
from aria.models.events import EventEnvelope, EventType

@pytest.mark.asyncio
async def test_learning_engine_start():
    engine = await setup_learning()
    assert engine._running
    await engine.stop()

@pytest.mark.asyncio
async def test_skill_extraction():
    # Create mock events for a successful trace
    # Process through engine
    # Verify skill was extracted
    pass

@pytest.mark.asyncio
async def test_policy_learning_from_correction():
    # Create mock correction event
    # Process through engine
    # Verify policy was created
    pass
```
```

---

## گام ۶: OpenAdapt Integration

### توضیح
یکپارچه‌سازی OpenAdapt برای desktop learn-by-demo.

### کارها
1. Setup vendor/openadapt
2. Create ARIA adapter
3. Recording integration

### پرامپت Codex

```
Setup OpenAdapt integration in vendor/openadapt/aria_extensions/:

Reference: vendor/openadapt/ and OpenAdapt documentation

📦 Clone: OpenAdapt to vendor/openadapt/

```bash
cd vendor
git clone https://github.com/OpenAdaptAI/OpenAdapt.git openadapt
cd openadapt
rm -rf .git
cd ../..
```

Create vendor/openadapt/UPSTREAM_VERSION.md

Create vendor/openadapt/aria_extensions/__init__.py:
```python
"""ARIA extensions for OpenAdapt integration."""

from .recording_bridge import RecordingBridge
from .skill_converter import OpenAdaptSkillConverter

__all__ = ["RecordingBridge", "OpenAdaptSkillConverter"]
```

Create vendor/openadapt/aria_extensions/skill_converter.py:
```python
"""Convert OpenAdapt recordings to ARIA skills."""

from typing import Any
from aria.core.learning.skill_extractor import Skill
from aria.utils.logging import get_logger

logger = get_logger(__name__)

class OpenAdaptSkillConverter:
    """
    Convert OpenAdapt recordings to ARIA skills.
    
    OpenAdapt records mouse/keyboard actions with screenshots.
    We convert these to ARIA skill format.
    """
    
    def convert_recording(
        self,
        recording: dict,
        skill_id: str,
        name: str,
        description: str
    ) -> Skill:
        """Convert OpenAdapt recording to ARIA Skill."""
        
        actions = recording.get("actions", [])
        steps = []
        
        for action in actions:
            step = self._convert_action(action)
            if step:
                steps.append(step)
        
        # Detect parameters (values that might change)
        parameters = self._detect_parameters(steps)
        
        return Skill(
            skill_id=skill_id,
            name=name,
            description=description,
            domain="desktop",
            trigger=f"User says: {name}",
            steps=steps,
            parameters=parameters
        )
    
    def _convert_action(self, action: dict) -> dict | None:
        """Convert single OpenAdapt action to ARIA step."""
        action_type = action.get("type")
        
        if action_type == "click":
            return {
                "capability": "desktop.click",
                "parameters_template": {
                    "x": action.get("x"),
                    "y": action.get("y"),
                    "button": action.get("button", "left")
                }
            }
        
        elif action_type == "type":
            return {
                "capability": "desktop.type",
                "parameters_template": {
                    "text": action.get("text", "")
                }
            }
        
        elif action_type == "hotkey":
            return {
                "capability": "desktop.hotkey",
                "parameters_template": {
                    "keys": action.get("keys", [])
                }
            }
        
        return None
    
    def _detect_parameters(self, steps: list[dict]) -> list[str]:
        """Detect variable parameters in steps."""
        parameters = []
        
        for i, step in enumerate(steps):
            params = step.get("parameters_template", {})
            
            # Text inputs are likely parameters
            if step.get("capability") == "desktop.type":
                param_name = f"input_{i}"
                parameters.append(param_name)
                params["text"] = f"${{{param_name}}}"
        
        return parameters
```

Create vendor/openadapt/aria_extensions/recording_bridge.py:
```python
"""Bridge for starting/stopping OpenAdapt recordings."""

from typing import Callable
from aria.utils.events import EventEmitter, EventType

class RecordingBridge:
    """Bridge to OpenAdapt recording functionality."""
    
    def __init__(self):
        self._recording = False
        self._current_recording = None
    
    async def start_recording(self, name: str) -> None:
        """Start a new recording session."""
        # Would integrate with OpenAdapt's recording system
        self._recording = True
        self._current_recording = {
            "name": name,
            "actions": []
        }
        
        await EventEmitter.emit(
            EventType.HUMAN_ACTION_RECEIVED,
            {"type": "recording_started", "name": name}
        )
    
    async def stop_recording(self) -> dict:
        """Stop recording and return recording data."""
        if not self._recording:
            return None
        
        self._recording = False
        recording = self._current_recording
        self._current_recording = None
        
        await EventEmitter.emit(
            EventType.HUMAN_ACTION_RECEIVED,
            {"type": "recording_stopped", "actions": len(recording.get("actions", []))}
        )
        
        return recording
    
    @property
    def is_recording(self) -> bool:
        return self._recording
```
```

---

## ✅ چک‌لیست تکمیل فاز ۷

- [ ] LearningEngine events را consume می‌کند
- [ ] SkillExtractor skills را extract می‌کند
- [ ] PolicyLearner از feedback یاد می‌گیرد
- [ ] UIRefRefiner locators را بهبود می‌دهد
- [ ] vendor/openadapt/ setup شده
- [ ] OpenAdapt recordings به skills تبدیل می‌شوند
- [ ] تست‌ها پاس می‌شوند

---

## 📎 خروجی‌های فاز

```
vendor/openadapt/
├── UPSTREAM_VERSION.md
└── aria_extensions/
    ├── __init__.py
    ├── skill_converter.py
    └── recording_bridge.py

src/aria/core/learning/
├── __init__.py
├── engine.py
├── skill_extractor.py
├── policy_learner.py
└── uiref_refiner.py
```

---

## 🔧 تغییرات Learning Pipeline & Cross-Session Memory (2026-02-10)

### Learning Verification Pipeline
- **فایل:** `src/aria/core/learning/lessons.py`
- **قابلیت:** `verify_learning_pipeline()` - بررسی کامل Redis/Kafka/Qdrant persistence
- **چک‌ها:** Redis state, Kafka events, Qdrant embeddings

### Runtime Lessons Storage
- **قابلیت:** `append_runtime_lesson()` - ذخیره crash-safe به File + Redis + Kafka
- **فیلدها:** goal, error_signature, failed_step_id, first_actions, screenshot_path

### Cross-Session Lesson Retrieval
- **قابلیت:** `load_file_runtime_lessons()` - Token overlap scoring برای similarity
- **استفاده:** در Planner برای inject کردن lessons به prompt

### Action Correlation Logging
- **Executor:** Log هر action با `past_lessons_consulted`, `lesson_influence`, `confidence`, `alternatives_considered`, `why_this_action`
- **ذخیره:** در `agent_learning_events.jsonl`

### Learning Broken Detection
- **قابلیت:** `_record_attempt_failure_and_store_lesson()` - تشخیص تکرار اشتباهات
- **منطق:** Compare error signature + first action fingerprints
- **Event:** `learning_broken_repeated_mistake` اگر learning کار نمی‌کند

### Attempt Tracking
- **State:** `current_attempt_execution_start`, `attempt_summaries`
- **Executor:** `_attempt_first_actions()`, `_attempt_first_action_fingerprints()`, `_normalize_error_signature()`

### Lessons در Brain Prompts
- **قابلیت:** `_lessons_prompt_block()` - ساخت prompt block از retrieved lessons
- **استفاده:** در `brain.verify_product_page`, `brain.discover_seller_area`, `brain.extract_and_persist_offers`

### Qdrant Integration
- **فایل جدید:** `src/aria/adapters/qdrant/__init__.py`
- **قابلیت:** `get_qdrant_client()`, `ping_qdrant()`, `count_points_containing_trace_id()`

---

## ➡️ فاز بعدی

[Phase 8: UI & Dashboard](phase-08-ui.md)

## Reality Findings - Phase 3 (Learning Apply Modes)
- حالت‌های `off/shadow/manual_pr/auto_flagged_rollout` در `JudgeGatedLearningPipeline` عملیاتی شدند.
- تولید trilogy کاندیدا (`policy_rule_candidate`, `memory_note_candidate`, `eval_case_candidate`) قبل از apply enforce شد.
- مسیر: `src/aria/core/teacher_judge/learning.py`.

## What Changed in Phase 3
- رفتار `manual_pr` artifact و rollout reason codes ثبت شد.
- idempotent replay در apply تضمین شد (`stable_id` + index).
- تست‌ها: `tests/unit/teacher_judge/test_learning_apply_modes_phase3.py`, `tests/integration/test_phase3_replay_no_double_learning_apply.py`.

## New Risks / Mitigations
- ریسک: apply mode اشتباه در env.
- کاهش ریسک: assertion تستی روی mode matrix + evidence events.

## Reality Findings (Phase 6)
- چرخه یادگیری از حالت «log-only» به artifact lifecycle حاکمیتی ارتقا یافت: propose -> judge gate -> shadow -> PR -> canary/staged -> promote/rollback.
- سه artifact اصلی (`policy_patch`, `memory_note`, `eval_case`) به‌صورت versioned و audit-friendly در registry ذخیره می‌شوند.
- مسیر `src/aria/core/teacher_judge/learning.py` اکنون به `LearningPromotionService` متصل است و `phase6_refs` را در خروجی ذخیره می‌کند.

## What changed in Phase 6
- کدهای کلیدی:
  - `src/aria/core/learning_artifacts/models.py`
  - `src/aria/core/learning_artifacts/registry.py`
  - `src/aria/core/learning_artifacts/promotion.py`
  - `src/aria/core/learning_artifacts/governance.py`
  - `src/aria/core/teacher_judge/learning.py`
- قراردادها/تنظیمات:
  - `config/learning_artifacts.yaml`
  - `contracts/learning_artifacts/promotion_policy.yml`
  - `contracts/learning_artifacts/retention_policy.yml`

## Risks / Mitigations
- ریسک: patchهای پرریسک باعث drift رفتاری شوند.
  - کنترل: judge score threshold + high-risk two-step override + eval green gate قبل از canary.
- ریسک: replay/duplicate transition.
  - کنترل: `transition_id` idempotency در `LearningArtifactRegistry.transition`.

## Test Evidence (Phase 6)
- `tests/integration/test_phase6_learning_promotion_pipeline.py`
- `tests/integration/test_phase6_replay_safe_transitions.py`
- `tests/e2e/test_phase6_learning_artifact_lifecycle.py`

## Reality Findings (Phase 6.1)
- ریسک‌های production learning روی چهار محور operational بسته شدند: allowlist هویت runner، strict signing + break-glass trail، sandbox probe gating، و attribution کامل rollout.
- threshold tuning به‌صورت proposal-only ماند و auto-apply همچنان غیرفعال است.

## What changed in Phase 6.1
- کدها/اسکریپت‌ها:
  - `src/aria/core/learning_artifacts/backend.py`
  - `scripts/ci/check_phase6_1_learning_prod_hardening.py`
  - `scripts/learning/backfill_rollout_attribution.py`
  - `scripts/learning/propose_learning_thresholds.py`
- اسناد:
  - `Docs/learning-signing-rotation-break-glass.md`
  - `Docs/learning-sandbox-enforcement-probe.md`
  - `Docs/learning-threshold-tuning.md`
  - `Docs/learning-registry-migration.md`

## Risks / Mitigations (Phase 6.1)
- ریسک: sample ناکافی برای threshold tuning.
  - کنترل: تولید proposal با warning و ممنوعیت auto-apply.
- ریسک: drift بین backendها.
  - کنترل: digest parity + optimistic conflict tests.

## Evidence (Phase 6.1)
- `tests/unit/core/learning_artifacts/test_phase6_1_threshold_tuning.py`
- `tests/unit/core/learning_artifacts/test_phase6_1_registry_backend.py`
- `tests/integration/test_phase6_1_threshold_tuning_pipeline.py`
- `tests/integration/test_phase6_1_registry_optimistic_conflict.py`
- `tests/e2e/test_phase6_1_learning_forced_rollback_attribution.py`

## Reality Findings (Phase 7 Eval Integration)
- مسیر learning اکنون با eval harness pre-merge همگرا شده است: تغییرات `learning_artifacts` باید subset `learning` را پاس کنند.
- guard جدید `learning_eval_case_presence` مانع merge تغییرات learning بدون update سناریو/سویت eval می‌شود.

## What changed in Phase 7 (Learning Link)
- `scripts/ci/check_phase7_eval_gates.py`
- `src/aria/eval_harness/change_detector.py`
- `evals/scenarios/teacher_judge_on_demand.yaml`
- `evals/suites/nightly.yml`

## Risks / Mitigations
- ریسک: PolicyPatch بدون coverage تستی سناریو.
  - کنترل: expected fail gate وقتی learning تغییر کند و evals آپدیت نشده باشند.

## به‌روزرسانی هم‌راستا با Phase 9 (Learning Apply Kill-Switch)
### Reality Findings
- مسیر apply/promotion یادگیری در فاز 9 به kill-switch امن مجهز شد.

### What changed in Phase 9
- `src/aria/core/learning_artifacts/promotion.py`
- `feature_flags/phase9_flags.yml`

### Risks / Mitigations
- Risk: توقف apply در حالت kill-switch ممکن است rollout را کند کند.
- Mitigation: رفتار fail-closed + گزارش دلیل استاندارد (`phase9_kill_switch_disable_learning_apply`).

### Code/Test References
- `tests/integration/test_phase9_kill_switch_drill.py`
- `scripts/ci/check_phase9_kill_switch_readiness.py`
