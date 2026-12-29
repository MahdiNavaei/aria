---
title: "Phase 1: Event Model & Data Infrastructure — مدل رویداد و زیرساخت داده"
version: v1
date: "2026-02-02"
status: pending
---

# فاز ۱: Event Model و Data Infrastructure

## 🎯 هدف فاز

پیاده‌سازی زیرساخت داده شامل:
- Event Bus با Kafka/Redpanda
- State Store با Redis
- Event Envelope و Schemas
- Publisher و Consumer clients

## 📋 پیش‌نیازها و Setup

### چک‌لیست قبل از شروع

```bash
# ✅ فاز ۰ تکمیل شده باشد
ls src/aria/          # باید موجود باشد
ls config/            # باید موجود باشد
cat pyproject.toml    # باید موجود باشد
```

### سرویس‌های Docker که باید اجرا باشند

```bash
# اجرای سرویس‌ها
docker compose up -d redpanda redis

# بررسی وضعیت
docker compose ps

# باید این‌ها running باشند:
# - redpanda (port 9092)
# - redis (port 6379)

# تست اتصال
docker exec -it $(docker ps -qf "name=redpanda") rpk cluster health
docker exec -it $(docker ps -qf "name=redis") redis-cli ping
```

### پکیج‌های Python مورد نیاز این فاز

```bash
# فعال‌سازی virtual environment
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate     # Windows

# نصب پکیج‌های این فاز
pip install aiokafka>=0.9.0
pip install redis>=5.0.0
pip install pydantic>=2.5.0
```

### فایل‌هایی که از فاز قبل باید موجود باشند

```
WorkFinder/
├── src/aria/
│   ├── __init__.py
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py
│   ├── models/
│   │   └── __init__.py
│   ├── adapters/
│   │   ├── kafka/
│   │   │   └── __init__.py
│   │   └── redis/
│   │       └── __init__.py
│   └── utils/
│       ├── __init__.py
│       └── logging.py
├── config/
│   └── default.yaml
├── docker-compose.yml
└── pyproject.toml
```

### Environment Variables

```bash
# فایل .env باید این متغیرها را داشته باشد:
cat .env

# محتوا:
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
REDIS_HOST=localhost
REDIS_PORT=6379
```

## 🔗 پروژه‌های مرجع این فاز

| پروژه | نوع | کاربرد |
|-------|-----|--------|
| **AutoGen** | 💡 Idea | Event-driven architecture patterns |
| **n8n** | 💡 Idea | Workflow event patterns |

---

## گام ۱: Event Envelope و Schemas

### توضیح
تعریف ساختار پایه events با Pydantic models.

### کارها
1. EventEnvelope base class
2. Event types enum
3. Specific event schemas
4. Serialization utilities

### پرامپت Codex

```
Create the event model system for ARIA in src/aria/models/events/:

Reference: Docs/event-model.md for complete event specifications

Files to create:

1. src/aria/models/events/__init__.py
   - Export all event classes

2. src/aria/models/events/envelope.py
   ```python
   from pydantic import BaseModel, Field
   from datetime import datetime
   from uuid import uuid4
   from enum import Enum
   from typing import Any, Optional

   class EventType(str, Enum):
       # Brain events
       BRAIN_PLAN_CREATED = "brain.plan.created"
       BRAIN_STEP_STARTED = "brain.step.started"
       BRAIN_STEP_COMPLETED = "brain.step.completed"
       
       # Hand events
       HAND_EXECUTION_STARTED = "hand.execution.started"
       HAND_EXECUTION_COMPLETED = "hand.execution.completed"
       HAND_EXECUTION_FAILED = "hand.execution.failed"
       
       # Eye events
       EYE_PERCEPTION_COMPLETED = "eye.perception.completed"
       EYE_UIREF_EXTRACTED = "eye.uiref.extracted"
       
       # Human events
       HUMAN_ACTION_RECEIVED = "human.action.received"
       HUMAN_FEEDBACK_RECEIVED = "human.feedback.received"
       HUMAN_CORRECTION_RECEIVED = "human.correction.received"
       
       # Learning events
       LEARNING_SKILL_CREATED = "learning.skill.created"
       LEARNING_POLICY_UPDATED = "learning.policy.updated"
       
       # Session events
       SESSION_STARTED = "session.started"
       SESSION_ENDED = "session.ended"

   class EventEnvelope(BaseModel):
       """Base envelope for all ARIA events."""
       event_id: str = Field(default_factory=lambda: str(uuid4()))
       event_type: EventType
       timestamp: datetime = Field(default_factory=datetime.utcnow)
       session_id: str
       trace_id: str
       parent_event_id: Optional[str] = None
       version: str = "1.0"
       payload: dict[str, Any]
       metadata: dict[str, Any] = Field(default_factory=dict)
       
       def to_kafka_message(self) -> bytes:
           return self.model_dump_json().encode('utf-8')
       
       @classmethod
       def from_kafka_message(cls, data: bytes) -> "EventEnvelope":
           return cls.model_validate_json(data)
   ```

3. src/aria/models/events/brain.py
   - BrainPlanCreatedPayload
   - BrainStepPayload (started/completed)

4. src/aria/models/events/hand.py
   - HandExecutionPayload
   - ActionResult model

5. src/aria/models/events/eye.py
   - EyePerceptionPayload
   - UIRefPayload

6. src/aria/models/events/human.py
   - HumanActionPayload (click, type, approve, reject)
   - HumanFeedbackPayload
   - HumanCorrectionPayload

7. src/aria/models/events/learning.py
   - SkillCreatedPayload
   - PolicyUpdatedPayload

Include validation, examples, and docstrings for each model.
```

---

## گام ۲: Kafka Client (Event Bus)

### توضیح
ایجاد client برای publish و subscribe به Kafka topics.

### کارها
1. AsyncEventBus class
2. Topic management
3. Consumer groups
4. Error handling و retry

### پرامپت Codex

```
Create the Kafka Event Bus client for ARIA in src/aria/adapters/kafka/:

Reference: Docs/data-infrastructure.md for Kafka configuration

Files to create:

1. src/aria/adapters/kafka/__init__.py
   - Export EventBus, EventConsumer

2. src/aria/adapters/kafka/event_bus.py
   ```python
   import asyncio
   from aiokafka import AIOKafkaProducer, AIOKafkaConsumer
   from aiokafka.admin import AIOKafkaAdminClient, NewTopic
   from typing import Callable, Awaitable
   from aria.models.events import EventEnvelope, EventType
   from aria.config import get_settings
   from aria.utils.logging import get_logger

   logger = get_logger(__name__)

   class EventBus:
       """Async Kafka event bus for ARIA."""
       
       def __init__(self):
           self.settings = get_settings().kafka
           self._producer: AIOKafkaProducer | None = None
           self._consumers: dict[str, AIOKafkaConsumer] = {}
       
       async def connect(self):
           """Initialize Kafka producer."""
           self._producer = AIOKafkaProducer(
               bootstrap_servers=self.settings.bootstrap_servers,
               value_serializer=lambda v: v.to_kafka_message(),
           )
           await self._producer.start()
           logger.info("EventBus connected", servers=self.settings.bootstrap_servers)
       
       async def disconnect(self):
           """Close all connections."""
           if self._producer:
               await self._producer.stop()
           for consumer in self._consumers.values():
               await consumer.stop()
       
       async def publish(self, event: EventEnvelope) -> None:
           """Publish event to appropriate topic."""
           topic = self._get_topic_for_event(event.event_type)
           await self._producer.send_and_wait(topic, event)
           logger.debug("Event published", event_type=event.event_type, topic=topic)
       
       def _get_topic_for_event(self, event_type: EventType) -> str:
           """Map event type to Kafka topic."""
           mapping = {
               EventType.HAND_EXECUTION_STARTED: "hand.execution.v1",
               EventType.HAND_EXECUTION_COMPLETED: "hand.execution.v1",
               EventType.EYE_PERCEPTION_COMPLETED: "eye.perception.v1",
               EventType.HUMAN_ACTION_RECEIVED: "human.action.v1",
               # ... add all mappings
           }
           return mapping.get(event_type, "aria.events.v1")
       
       async def subscribe(
           self,
           topics: list[str],
           handler: Callable[[EventEnvelope], Awaitable[None]],
           group_id: str | None = None
       ):
           """Subscribe to topics with handler."""
           consumer = AIOKafkaConsumer(
               *topics,
               bootstrap_servers=self.settings.bootstrap_servers,
               group_id=group_id or self.settings.consumer_group,
               auto_offset_reset=self.settings.auto_offset_reset,
               value_deserializer=EventEnvelope.from_kafka_message,
           )
           await consumer.start()
           
           try:
               async for msg in consumer:
                   await handler(msg.value)
           finally:
               await consumer.stop()

   # Singleton instance
   _event_bus: EventBus | None = None

   async def get_event_bus() -> EventBus:
       global _event_bus
       if _event_bus is None:
           _event_bus = EventBus()
           await _event_bus.connect()
       return _event_bus
   ```

3. src/aria/adapters/kafka/topics.py
   - Topic names as constants
   - Topic configuration (partitions, retention)
   - Auto-create topics function

4. src/aria/adapters/kafka/consumer.py
   - EventConsumer class for consuming specific topics
   - Offset management
   - Dead letter queue handling

Include comprehensive error handling, logging, and retry logic.
```

---

## گام ۳: Redis Client (State Store)

### توضیح
ایجاد client برای Redis operations: session state, working memory, cache, locks.

### کارها
1. AsyncStateStore class
2. Session management
3. Working memory با TTL
4. Distributed locks

### پرامپت Codex

```
Create the Redis State Store client for ARIA in src/aria/adapters/redis/:

Reference: Docs/data-infrastructure.md for Redis configuration

Files to create:

1. src/aria/adapters/redis/__init__.py
   - Export StateStore, SessionManager, MemoryCache

2. src/aria/adapters/redis/state_store.py
   ```python
   import redis.asyncio as redis
   from typing import Any, Optional
   from datetime import timedelta
   import json
   from aria.config import get_settings
   from aria.utils.logging import get_logger

   logger = get_logger(__name__)

   class StateStore:
       """Async Redis state store for ARIA."""
       
       def __init__(self):
           self.settings = get_settings().redis
           self._client: redis.Redis | None = None
           self._prefixes = self.settings.key_prefixes
           self._ttls = self.settings.ttl_defaults
       
       async def connect(self):
           """Initialize Redis connection."""
           self._client = redis.Redis(
               host=self.settings.host,
               port=self.settings.port,
               db=self.settings.db,
               password=self.settings.password,
               decode_responses=True,
           )
           await self._client.ping()
           logger.info("StateStore connected", host=self.settings.host)
       
       async def disconnect(self):
           """Close Redis connection."""
           if self._client:
               await self._client.close()
       
       # Session State
       async def set_session_state(self, session_id: str, state: dict) -> None:
           key = f"{self._prefixes['session']}:{session_id}"
           await self._client.setex(
               key, 
               self._ttls['session'], 
               json.dumps(state)
           )
       
       async def get_session_state(self, session_id: str) -> Optional[dict]:
           key = f"{self._prefixes['session']}:{session_id}"
           data = await self._client.get(key)
           return json.loads(data) if data else None
       
       # Working Memory
       async def push_to_memory(
           self, 
           session_id: str, 
           item: dict,
           max_items: int = 100
       ) -> None:
           key = f"{self._prefixes['memory']}:{session_id}"
           await self._client.lpush(key, json.dumps(item))
           await self._client.ltrim(key, 0, max_items - 1)
           await self._client.expire(key, self._ttls['memory'])
       
       async def get_memory(self, session_id: str, limit: int = 10) -> list[dict]:
           key = f"{self._prefixes['memory']}:{session_id}"
           items = await self._client.lrange(key, 0, limit - 1)
           return [json.loads(item) for item in items]
       
       # Cache
       async def cache_set(self, key: str, value: Any, ttl: int | None = None) -> None:
           cache_key = f"{self._prefixes['cache']}:{key}"
           await self._client.setex(
               cache_key,
               ttl or self._ttls['cache'],
               json.dumps(value)
           )
       
       async def cache_get(self, key: str) -> Optional[Any]:
           cache_key = f"{self._prefixes['cache']}:{key}"
           data = await self._client.get(cache_key)
           return json.loads(data) if data else None
       
       # Flags/Locks
       async def set_flag(self, name: str, value: bool = True) -> None:
           key = f"{self._prefixes['flag']}:{name}"
           await self._client.set(key, "1" if value else "0")
       
       async def get_flag(self, name: str) -> bool:
           key = f"{self._prefixes['flag']}:{name}"
           return await self._client.get(key) == "1"
       
       async def acquire_lock(
           self, 
           name: str, 
           ttl: int = 30,
           blocking: bool = True
       ) -> bool:
           """Acquire distributed lock."""
           key = f"{self._prefixes['lock']}:{name}"
           acquired = await self._client.set(key, "1", nx=True, ex=ttl)
           return bool(acquired)
       
       async def release_lock(self, name: str) -> None:
           key = f"{self._prefixes['lock']}:{name}"
           await self._client.delete(key)

   # Singleton
   _state_store: StateStore | None = None

   async def get_state_store() -> StateStore:
       global _state_store
       if _state_store is None:
           _state_store = StateStore()
           await _state_store.connect()
       return _state_store
   ```

3. src/aria/adapters/redis/session.py
   - SessionManager class
   - Session lifecycle (create, update, end)
   - Session context manager

4. src/aria/adapters/redis/memory.py
   - WorkingMemoryStore for current task context
   - Circular buffer implementation
   - Memory search/filter

Include connection pooling, error handling, and reconnection logic.
```

---

## گام ۴: Event Emitter Utilities

### توضیح
Helper functions برای emit کردن events در سراسر کد.

### کارها
1. EventEmitter class
2. Context-aware publishing
3. Correlation ID propagation

### پرامپت Codex

```
Create event emitter utilities for ARIA in src/aria/utils/events.py:

This provides a convenient interface for emitting events throughout the codebase.

```python
from contextlib import asynccontextmanager
from typing import Any
from uuid import uuid4
import contextvars

from aria.adapters.kafka import get_event_bus
from aria.models.events import EventEnvelope, EventType
from aria.utils.logging import get_logger

logger = get_logger(__name__)

# Context variables for correlation
_session_id: contextvars.ContextVar[str] = contextvars.ContextVar('session_id')
_trace_id: contextvars.ContextVar[str] = contextvars.ContextVar('trace_id')
_parent_event_id: contextvars.ContextVar[str | None] = contextvars.ContextVar('parent_event_id', default=None)

class EventEmitter:
    """Convenient event emission with automatic context."""
    
    @staticmethod
    def get_context() -> dict[str, str]:
        """Get current event context."""
        return {
            "session_id": _session_id.get(),
            "trace_id": _trace_id.get(),
            "parent_event_id": _parent_event_id.get(),
        }
    
    @staticmethod
    async def emit(
        event_type: EventType,
        payload: dict[str, Any],
        metadata: dict[str, Any] | None = None
    ) -> str:
        """Emit event with current context."""
        ctx = EventEmitter.get_context()
        event = EventEnvelope(
            event_type=event_type,
            session_id=ctx["session_id"],
            trace_id=ctx["trace_id"],
            parent_event_id=ctx["parent_event_id"],
            payload=payload,
            metadata=metadata or {},
        )
        
        event_bus = await get_event_bus()
        await event_bus.publish(event)
        
        logger.debug(
            "Event emitted",
            event_type=event_type.value,
            event_id=event.event_id
        )
        return event.event_id
    
    @staticmethod
    @asynccontextmanager
    async def child_context(parent_event_id: str):
        """Create child context for nested events."""
        token = _parent_event_id.set(parent_event_id)
        try:
            yield
        finally:
            _parent_event_id.reset(token)

@asynccontextmanager
async def event_context(session_id: str, trace_id: str | None = None):
    """Context manager for event emission."""
    session_token = _session_id.set(session_id)
    trace_token = _trace_id.set(trace_id or str(uuid4()))
    
    try:
        yield EventEmitter()
    finally:
        _session_id.reset(session_token)
        _trace_id.reset(trace_token)

# Convenience functions
async def emit_brain_event(event_type: EventType, **payload) -> str:
    return await EventEmitter.emit(event_type, payload)

async def emit_hand_event(event_type: EventType, **payload) -> str:
    return await EventEmitter.emit(event_type, payload)

async def emit_human_event(event_type: EventType, **payload) -> str:
    return await EventEmitter.emit(event_type, payload)
```

Usage example:
```python
async with event_context(session_id="sess_123") as emitter:
    event_id = await emitter.emit(
        EventType.BRAIN_STEP_STARTED,
        {"step_id": "step_1", "action": "click_button"}
    )
    
    async with emitter.child_context(event_id):
        await emitter.emit(
            EventType.HAND_EXECUTION_STARTED,
            {"capability": "web.click", "target": "submit_btn"}
        )
```
```

---

## گام ۵: Topic Initialization

### توضیح
اسکریپت برای ایجاد Kafka topics هنگام startup.

### کارها
1. Topic definitions
2. Auto-create script
3. Health check

### پرامپت Codex

```
Create Kafka topic initialization for ARIA in src/aria/adapters/kafka/init_topics.py:

Reference: Docs/data-infrastructure.md for topic specifications

```python
from aiokafka.admin import AIOKafkaAdminClient, NewTopic
from aria.config import get_settings
from aria.utils.logging import get_logger

logger = get_logger(__name__)

# Topic definitions
TOPICS = {
    # Hand execution events
    "hand.execution.v1": {
        "partitions": 4,
        "replication_factor": 1,
        "config": {"retention.ms": "604800000"}  # 7 days
    },
    
    # Eye perception events
    "eye.perception.v1": {
        "partitions": 2,
        "replication_factor": 1,
        "config": {"retention.ms": "604800000"}
    },
    
    # Human interaction events
    "human.action.v1": {
        "partitions": 2,
        "replication_factor": 1,
        "config": {"retention.ms": "2592000000"}  # 30 days
    },
    
    # Learning artifacts
    "learning.artifact.v1": {
        "partitions": 2,
        "replication_factor": 1,
        "config": {"retention.ms": "-1"}  # infinite
    },
    
    # Session lifecycle
    "session.lifecycle.v1": {
        "partitions": 2,
        "replication_factor": 1,
        "config": {"retention.ms": "604800000"}
    },
    
    # Brain planning
    "brain.plan.v1": {
        "partitions": 2,
        "replication_factor": 1,
        "config": {"retention.ms": "604800000"}
    },
    
    # Dead letter queue
    "dlq.v1": {
        "partitions": 1,
        "replication_factor": 1,
        "config": {"retention.ms": "2592000000"}
    },
}

async def init_topics():
    """Create all required Kafka topics."""
    settings = get_settings().kafka
    admin = AIOKafkaAdminClient(
        bootstrap_servers=settings.bootstrap_servers
    )
    
    await admin.start()
    
    try:
        existing = await admin.list_topics()
        
        topics_to_create = []
        for name, config in TOPICS.items():
            if name not in existing:
                topics_to_create.append(NewTopic(
                    name=name,
                    num_partitions=config["partitions"],
                    replication_factor=config["replication_factor"],
                    topic_configs=config.get("config", {})
                ))
        
        if topics_to_create:
            await admin.create_topics(topics_to_create)
            logger.info(
                "Topics created",
                topics=[t.name for t in topics_to_create]
            )
        else:
            logger.info("All topics already exist")
            
    finally:
        await admin.close()

async def check_kafka_health() -> bool:
    """Check if Kafka is reachable and healthy."""
    settings = get_settings().kafka
    admin = AIOKafkaAdminClient(
        bootstrap_servers=settings.bootstrap_servers
    )
    
    try:
        await admin.start()
        await admin.list_topics()
        return True
    except Exception as e:
        logger.error("Kafka health check failed", error=str(e))
        return False
    finally:
        await admin.close()

if __name__ == "__main__":
    import asyncio
    asyncio.run(init_topics())
```

Also create scripts/init-topics.py as CLI entry point.
```

---

## گام ۶: Integration Tests

### توضیح
تست‌های یکپارچه‌سازی برای Event Bus و State Store.

### کارها
1. Kafka connection tests
2. Redis connection tests
3. Event publish/consume tests
4. State store operations tests

### پرامپت Codex

```
Create integration tests for ARIA data infrastructure in tests/integration/:

1. tests/integration/conftest.py
   - Pytest fixtures for Kafka and Redis
   - Test containers or docker-compose based setup
   - Cleanup fixtures

2. tests/integration/test_event_bus.py
   ```python
   import pytest
   from aria.adapters.kafka import EventBus, get_event_bus
   from aria.models.events import EventEnvelope, EventType

   @pytest.mark.asyncio
   async def test_event_bus_connect():
       bus = EventBus()
       await bus.connect()
       assert bus._producer is not None
       await bus.disconnect()

   @pytest.mark.asyncio
   async def test_publish_and_consume():
       bus = await get_event_bus()
       
       received_events = []
       
       async def handler(event: EventEnvelope):
           received_events.append(event)
       
       # Start consumer in background
       consumer_task = asyncio.create_task(
           bus.subscribe(["test.topic.v1"], handler)
       )
       
       # Publish event
       event = EventEnvelope(
           event_type=EventType.BRAIN_STEP_STARTED,
           session_id="test_session",
           trace_id="test_trace",
           payload={"step": "test"}
       )
       await bus.publish(event)
       
       # Wait for consumption
       await asyncio.sleep(1)
       consumer_task.cancel()
       
       assert len(received_events) == 1
       assert received_events[0].event_id == event.event_id
   ```

3. tests/integration/test_state_store.py
   ```python
   import pytest
   from aria.adapters.redis import StateStore, get_state_store

   @pytest.mark.asyncio
   async def test_state_store_connect():
       store = StateStore()
       await store.connect()
       await store.disconnect()

   @pytest.mark.asyncio
   async def test_session_state():
       store = await get_state_store()
       
       await store.set_session_state("test_sess", {"status": "active"})
       state = await store.get_session_state("test_sess")
       
       assert state == {"status": "active"}

   @pytest.mark.asyncio
   async def test_working_memory():
       store = await get_state_store()
       
       await store.push_to_memory("test_sess", {"item": 1})
       await store.push_to_memory("test_sess", {"item": 2})
       
       memory = await store.get_memory("test_sess", limit=10)
       assert len(memory) == 2
       assert memory[0]["item"] == 2  # LIFO

   @pytest.mark.asyncio
   async def test_distributed_lock():
       store = await get_state_store()
       
       acquired = await store.acquire_lock("test_lock", ttl=5)
       assert acquired is True
       
       # Second acquisition should fail
       acquired2 = await store.acquire_lock("test_lock", ttl=5)
       assert acquired2 is False
       
       await store.release_lock("test_lock")
   ```

4. tests/integration/test_event_emitter.py
   - Test context propagation
   - Test child contexts
   - Test correlation IDs

Run with: pytest tests/integration/ -v --tb=short
Requires: Docker services running (make docker-up)
```

---

## ✅ چک‌لیست تکمیل فاز ۱

- [ ] Event models تعریف شده‌اند
- [ ] EventBus به Kafka وصل می‌شود
- [ ] StateStore به Redis وصل می‌شود
- [ ] Topics به‌درستی ایجاد می‌شوند
- [ ] EventEmitter کار می‌کند
- [ ] Integration tests پاس می‌شوند

---

## 📎 خروجی‌های فاز

```
src/aria/
├── models/
│   └── events/
│       ├── __init__.py
│       ├── envelope.py
│       ├── brain.py
│       ├── hand.py
│       ├── eye.py
│       ├── human.py
│       └── learning.py
├── adapters/
│   ├── kafka/
│   │   ├── __init__.py
│   │   ├── event_bus.py
│   │   ├── topics.py
│   │   ├── consumer.py
│   │   └── init_topics.py
│   └── redis/
│       ├── __init__.py
│       ├── state_store.py
│       ├── session.py
│       └── memory.py
└── utils/
    └── events.py

tests/integration/
├── conftest.py
├── test_event_bus.py
├── test_state_store.py
└── test_event_emitter.py
```

---

## ➡️ فاز بعدی

[Phase 2: Memory System (Mem0)](phase-02-memory.md)

---

## Reality Findings (Phase 0 Sync - 2026-02-21)

- در پیاده‌سازی واقعی، Event Envelope اکنون mandatory metadata دارد: `created_at`, `run_id`, `correlation_id`, `causation_id`, `producer`, `retry_count`, `trace_context`.
- Trace context علاوه بر payload در Kafka headers (`traceparent/tracestate/baggage`) mirror می‌شود.
- Producer و Consumer هر دو validation envelope را enforce می‌کنند؛ invalid envelope در strict mode reject می‌شود.
- قراردادها و governance artifacts به کد وصل شده‌اند و فقط مستندات تئوری نیستند.

## What changed in Phase 0

- Runtime contract module اضافه شد:
  - `src/aria/core/events/envelope_contract.py`
- Event model توسعه یافت:
  - `src/aria/models/events/envelope.py`
  - `src/aria/models/events/__init__.py`
- Event emitter و Kafka wiring به contract جدید متصل شدند:
  - `src/aria/utils/events.py`
  - `src/aria/adapters/kafka/event_bus.py`
  - `src/aria/adapters/kafka/consumer.py`
- Governance/contract artifacts اضافه شدند:
  - `contracts/event_envelope/v1/event_envelope.schema.json`
  - `contracts/event_envelope/v1/examples/valid.json`
  - `contracts/event_envelope/v1/examples/invalid_missing_traceparent.json`
  - `contracts/kafka/compatibility_policy.yml`
  - `contracts/kafka/topics.yml`
  - `contracts/kafka/schemas/**`
- Scripts/gates جدید اضافه شدند:
  - `scripts/schema_check.py`
  - `scripts/schema_register_dry_run.py`
  - `scripts/ci/check_topic_ownership.py`
  - `scripts/capability_smoke_check.py`
  - `scripts/ci/check_capability_presence.py`
  - `scripts/ci/check_report_evidence.py`
- CI release gates و ownership اضافه شدند:
  - `.github/workflows/phase0_release_gates.yml`
  - `.github/CODEOWNERS`

---

## Reality Findings (Phase 2 Reliability)
- مسیر worker Kafka اکنون reliability semantics کامل برای run/step/action دارد: src/aria/adapters/kafka/consumer.py.
- idempotency توزیع‌شده با stateهای IN_PROGRESS/COMPLETE/EXPIRED در src/aria/core/reliability/idempotency.py اعمال شده و duplicate delivery را no-op می‌کند.
- retry policy bounded و jittered از config/retry_policy.yml توسط src/aria/core/reliability/retry_policy.py enforce می‌شود.

## What changed in Phase 2
- افزودن هسته reliability: src/aria/core/reliability/{idempotency.py,retry_policy.py,circuit_bulkhead.py,backpressure.py,dlq_router.py}.
- افزودن کانفیگ‌ها: config/retry_policy.yml, config/rate_limits.yml.
- مسیر DLQ/replay: scripts/replay_cli.py + ساختار DLQ enriched در uild_dlq_event.

## Evidence
- 	ests/integration/test_slice_brain_kafka_worker_redis_idempotent.py (جلوگیری از side-effect تکراری)
- 	ests/integration/test_slice_dlq_replay_no_double_effect.py (DLQ + replay بدون duplicate effect)
- 	ests/integration/test_slice_backpressure_pause_resume.py (pause/resume under saturation)

## Reality Findings — Phase 2.5 Reliability Add-On (1404-12-02 15:42:57 +03:30)
- Envelope قرارداد رویداد برای مسیرهای اثرگذار سخت‌گیرانه شد و فیلدهای operation_id، ction_id و idempotency_key در مسیر strict اجباری شدند.
- نرمالایزر deterministic برای تولید این شناسه‌ها اضافه شد تا replay/dedupe قابل پیش‌بینی بماند.
- Schema قرارداد envelope در contracts/event_envelope/v1/event_envelope.schema.json با فیلدهای جدید همگام شد.

## What Changed in Phase 2.5
- مسیرهای کد: src/aria/models/events/envelope.py, src/aria/core/events/envelope_contract.py, src/aria/core/events/validator.py
- تست‌های شواهد: 	ests/unit/events/test_envelope_operation_id_enforcement.py, 	ests/unit/events/test_envelope_contract.py

## Risks / Recommendations
- در strict mode هر پیام بدون شناسه‌های بالا باید fail شود (این رفتار حفظ شود).
- برای producerهای جدید، derivation را fallback نگه دارید اما missing-field را در CI reject کنید.

## Reality Findings - Phase 3 (Teacher/Judge + Retry Stream)
- Retry topics `aria.retry.t1`, `aria.retry.t2`, `aria.retry.t3` به runtime data-plane اضافه و با `contracts/kafka/topics.yml` هم‌راستا شدند.
- هدرهای استاندارد retry (`aria_original_event_ts_ms`, `aria_retry_tier`, `aria_retry_attempt`, `aria_order_key`) در مصرف/انتشار enforce شدند.
- مسیرها: `src/aria/adapters/kafka/consumer.py`, `src/aria/core/reliability/retry_stream.py`, `src/aria/core/teacher_judge/kafka_contracts.py`, `contracts/kafka/schemas/aria.retry.t*/v1/schema.json`.

## What Changed in Phase 3
- تفکیک قطعی `Transient -> Retry Stream` و `Unrecoverable -> DLQ` در runtime.
- همگام‌سازی قرارداد schema/topic و اضافه‌شدن تست alignment: `tests/unit/scripts/test_phase3_schema_topic_alignment.py`.

## New Risks / Mitigations
- ریسک: رشد backlog در retry tiers.
- کاهش ریسک: `retry_attempt` سراسری، routing tiered، و tombstone بعد از success.
