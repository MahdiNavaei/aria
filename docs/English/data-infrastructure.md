---
title: "Data Infrastructure — Kafka, Redis & Storage Architecture"
version: v1
date: "2026-02-02"
---

# Data Infrastructure

This document defines the **data infrastructure** of the ARIA project: **Kafka** for event streaming and learning, **Redis** for state and cache, and **Storage** for artifacts.

---

## 1) Overview: Why each?

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      ARIA Data Infrastructure                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         Kafka / Redpanda                             │   │
│  │                    (Event Bus — Commit Log)                          │   │
│  │                                                                      │   │
│  │  WHY: Durable, Ordered, Replayable, Multi-consumer                  │   │
│  │  WHAT: All events — execution, observation, human.action, learning │   │
│  │  FOR: Replay, Learning, Observability, Audit                        │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                              │                                              │
│              ┌───────────────┼───────────────┐                             │
│              ▼               ▼               ▼                              │
│  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐                   │
│  │    Brain      │  │   Learning    │  │      UI       │                   │
│  │   (consume)   │  │   (consume)   │  │   (consume)   │                   │
│  └───────────────┘  └───────────────┘  └───────────────┘                   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                            Redis                                     │   │
│  │                    (Speed Layer — State)                             │   │
│  │                                                                      │   │
│  │  WHY: Fast (sub-ms)، In-memory، TTL support                         │   │
│  │  WHAT: Session state، Working memory، Cache، Flags                  │   │
│  │  FOR: Real-time decisions، Hot data، Coordination                   │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         Storage Layer                                │   │
│  │              (Artifact Store — File System / S3)                     │   │
│  │                                                                      │   │
│  │  WHY: Large blobs، Versioned، Content-addressed                     │   │
│  │  WHAT: Screenshots، Skills، Policies، UI Refs، Snapshots            │   │
│  │  FOR: Learning artifacts، Replay data، Audit trail                  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2) Kafka / Redpanda — Event Bus

### 2.1 Why Kafka for ARIA?

| Feature | Why it matters |
|---------|----------------|
| **Durable** | Events are stored on disk; nothing is lost |
| **Ordered** | Event order is preserved per partition |
| **Replayable** | You can replay from the start anytime |
| **Multi-consumer** | Brain, Learning, UI, Observability can all read |
| **Decoupled** | Producers and consumers are independent |

### 2.2 Topics and what goes in them

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Kafka Topics                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  agent.command.v1        ← Start/stop/pause session                         │
│  ──────────────────                                                         │
│  Producer: UI/CLI                                                           │
│  Consumers: Brain                                                           │
│  Content: {command: "start", goal: "...", session_id, trace_id}            │
│                                                                             │
│  agent.plan.v1           ← Brain plan (list of steps)                        │
│  ─────────────                                                              │
│  Producer: Brain                                                            │
│  Consumers: Hand, UI, Replay                                                │
│  Content: {plan_id, steps: [{step_id, capability, params}]}                │
│                                                                             │
│  hand.execution.v1       ← Result of each capability execution ⭐ key for Learning │
│  ──────────────────                                                         │
│  Producer: Hand                                                             │
│  Consumers: Brain, Learning, UI, Replay                                     │
│  Content: {execution_id, capability, tool_id, success, error, duration_ms} │
│                                                                             │
│  hand.observation.v1     ← Environment state after execution ⭐ key for Learning   │
│  ────────────────────                                                       │
│  Producer: Hand                                                             │
│  Consumers: Brain, Learning, UI                                             │
│  Content: {execution_id, url, page_signature, screenshot_ref, blockers[]}  │
│                                                                             │
│  human.action.v1         ← اقدام انسانی (کلیک/تایپ) ⭐ کلیدی برای Learning  │
│  ────────────────                                                           │
│  Producer: HITL UI                                                          │
│  Consumers: Brain, Learning, Replay                                         │
│  Content: {action_type, coordinates, semantic_label, screenshot_ref}       │
│                                                                             │
│  eye.perception.v1       ← پیشنهادات Vision                                 │
│  ──────────────────                                                         │
│  Producer: Eye                                                              │
│  Consumers: Brain, Learning                                                 │
│  Content: {screenshot_ref, proposals: [{semantic_label, bbox, confidence}]}│
│                                                                             │
│  learning.artifact.v1    ← خروجی Learning Engine                           │
│  ─────────────────────                                                      │
│  Producer: Learning Engine                                                  │
│  Consumers: Brain, Artifact Store, UI                                       │
│  Content: {artifact_type, artifact_id, artifact_ref, reason, confidence}   │
│                                                                             │
│  agent.error.v1          ← خطاهای سطح orchestrator                          │
│  ───────────────                                                            │
│  Producer: Brain                                                            │
│  Consumers: UI, Observability                                               │
│  Content: {severity, code, message, context}                               │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.3 چطور Learning از Kafka استفاده می‌کند

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    Learning Pipeline via Kafka                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  1. کاربر goal می‌دهد                                                       │
│     agent.command.v1 → {goal: "Apply to Python jobs"}                      │
│                                                                             │
│  2. Agent شروع به کار می‌کند                                                │
│     hand.execution.v1 → {capability: "web.open_page", success: true}       │
│     hand.observation.v1 → {url: "linkedin.com", screenshot_ref: "..."}     │
│                                                                             │
│  3. Agent به مشکل می‌خورد                                                   │
│     hand.execution.v1 → {capability: "detect_apply", success: false,       │
│                          error: {code: "element_not_found"}}               │
│     hand.observation.v1 → {blockers: ["captcha"]}                          │
│                                                                             │
│  4. کاربر captcha را حل می‌کند و کلیک می‌کند                               │
│     human.action.v1 → {action_type: "click",                               │
│                        coordinates: {x: 450, y: 320},                      │
│                        semantic_label: "apply_button",  ← مهم!            │
│                        screenshot_ref: "shot_abc123"}                      │
│                                                                             │
│  5. Learning Engine این events را consume می‌کند                           │
│                                                                             │
│     ┌───────────────────────────────────────────────────────────────────┐  │
│     │  Learning Engine                                                   │  │
│     │                                                                    │  │
│     │  Pattern Detected:                                                 │  │
│     │  - hand.execution failed with "element_not_found"                  │  │
│     │  - human.action.click at (450, 320) with label "apply_button"      │  │
│     │  - This is the 3rd time this pattern happened on linkedin.com      │  │
│     │                                                                    │  │
│     │  Actions:                                                          │  │
│     │  a) Create/Update UIRef for "apply_button" with new locator        │  │
│     │  b) Create Policy: "captcha on linkedin → require_human"           │  │
│     │                                                                    │  │
│     └───────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  6. Learning Engine خروجی می‌دهد                                            │
│     learning.artifact.v1 → {artifact_type: "ui_ref_update",                │
│                             artifact_id: "ui_ref_apply_button_linkedin",   │
│                             artifact_ref: "artifacts/ui_refs/...",         │
│                             reason: "human correction after 3 failures"}   │
│                                                                             │
│     learning.artifact.v1 → {artifact_type: "policy",                       │
│                             artifact_id: "policy_linkedin_captcha",        │
│                             content: {trigger: "blocker:captcha",          │
│                                       domain: "linkedin.com",              │
│                                       action: "require_human"}}            │
│                                                                             │
│  7. بار بعدی Brain این policy را می‌خواند و خودش human را صدا می‌زند       │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.4 Kafka Configuration

```yaml
# config/kafka.yaml

kafka:
  bootstrap_servers:
    - localhost:9092
  
  # برای MVP: Redpanda (سبک‌تر، سازگار با Kafka API)
  # برای Production: Kafka یا Redpanda cluster
  
  topics:
    agent.command.v1:
      partitions: 1
      replication_factor: 1
      retention_ms: 604800000  # 7 days
    
    agent.plan.v1:
      partitions: 3
      replication_factor: 1
      retention_ms: 604800000
    
    hand.execution.v1:
      partitions: 6  # Higher throughput
      replication_factor: 1
      retention_ms: 2592000000  # 30 days (for learning)
    
    hand.observation.v1:
      partitions: 6
      replication_factor: 1
      retention_ms: 2592000000  # 30 days (for learning)
    
    human.action.v1:
      partitions: 3
      replication_factor: 1
      retention_ms: 7776000000  # 90 days (very important for learning)
    
    eye.perception.v1:
      partitions: 3
      replication_factor: 1
      retention_ms: 604800000
    
    learning.artifact.v1:
      partitions: 3
      replication_factor: 1
      retention_ms: -1  # infinite (permanent)
    
    agent.error.v1:
      partitions: 1
      replication_factor: 1
      retention_ms: 2592000000

  consumer_groups:
    brain: 
      topics: [agent.command.v1, hand.execution.v1, hand.observation.v1, human.action.v1, eye.perception.v1]
    learning:
      topics: [hand.execution.v1, hand.observation.v1, human.action.v1, eye.perception.v1]
    ui:
      topics: [agent.plan.v1, hand.execution.v1, hand.observation.v1, learning.artifact.v1, agent.error.v1]
    replay:
      topics: [all]  # for replay engine
```

### 2.5 Python Kafka Client

```python
# core/events/kafka_client.py
from aiokafka import AIOKafkaProducer, AIOKafkaConsumer
import json
from datetime import datetime
import uuid

class EventBus:
    """Kafka-based event bus for ARIA"""
    
    def __init__(self, bootstrap_servers: list[str]):
        self.bootstrap_servers = bootstrap_servers
        self.producer: AIOKafkaProducer | None = None
    
    async def start(self):
        self.producer = AIOKafkaProducer(
            bootstrap_servers=self.bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode('utf-8'),
            key_serializer=lambda k: k.encode('utf-8') if k else None
        )
        await self.producer.start()
    
    async def stop(self):
        if self.producer:
            await self.producer.stop()
    
    async def publish(
        self, 
        topic: str, 
        event: dict, 
        key: str = None,
        session_id: str = None,
        trace_id: str = None
    ):
        """Publish event to Kafka"""
        # Add envelope
        envelope = {
            "schema_version": "1.0",
            "event_id": str(uuid.uuid4()),
            "event_type": topic.replace(".v1", ""),
            "produced_at": datetime.utcnow().isoformat() + "Z",
            "session_id": session_id or event.get("session_id"),
            "trace_id": trace_id or event.get("trace_id"),
            **event
        }
        
        # Use trace_id as partition key for ordering
        partition_key = key or envelope.get("trace_id")
        
        await self.producer.send_and_wait(
            topic,
            value=envelope,
            key=partition_key
        )
        
        return envelope["event_id"]
    
    async def subscribe(
        self,
        topics: list[str],
        group_id: str,
        handler: callable,
        from_beginning: bool = False
    ):
        """Subscribe to topics and process events"""
        consumer = AIOKafkaConsumer(
            *topics,
            bootstrap_servers=self.bootstrap_servers,
            group_id=group_id,
            auto_offset_reset="earliest" if from_beginning else "latest",
            value_deserializer=lambda v: json.loads(v.decode('utf-8'))
        )
        
        await consumer.start()
        try:
            async for message in consumer:
                await handler(message.topic, message.value)
        finally:
            await consumer.stop()


# Usage example
async def learning_consumer(topic: str, event: dict):
    """Learning engine event handler"""
    if topic == "human.action.v1":
        # Human correction → potential learning signal
        await process_human_action(event)
    elif topic == "hand.execution.v1" and not event.get("success"):
        # Failure → potential pattern for policy
        await record_failure_pattern(event)
```

---

## 3) Redis — Speed Layer

### 3.1 چرا Redis برای ARIA؟

| Feature | چرا مهم است |
|---------|-------------|
| **Fast** | Sub-millisecond latency؛ Brain needs real-time state |
| **In-memory** | Hot data always available |
| **TTL** | Session data expires automatically |
| **Pub/Sub** | Real-time notifications (supplement to Kafka) |
| **Data structures** | Hash, List, Set, Sorted Set — flexible |

### 3.2 چی داخل Redis می‌ریزیم

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Redis Data Model                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ═══════════════════════════════════════════════════════════════════════   │
│  CATEGORY 1: Session State (TTL: session duration)                         │
│  ═══════════════════════════════════════════════════════════════════════   │
│                                                                             │
│  session:{session_id}:state                                    [HASH]      │
│  ───────────────────────                                                    │
│  Fields:                                                                    │
│    status: "running" | "paused" | "waiting_human" | "completed"            │
│    current_step: 3                                                          │
│    total_steps: 8                                                           │
│    current_capability: "web.fill_form"                                      │
│    domain: "job_apply"                                                      │
│    goal: "Apply to Python jobs in Tehran"                                   │
│    started_at: "2026-02-02T10:00:00Z"                                       │
│    last_activity: "2026-02-02T10:05:23Z"                                    │
│                                                                             │
│  session:{session_id}:plan                                     [JSON]      │
│  ─────────────────────                                                      │
│  Content: Full plan object for quick access                                 │
│                                                                             │
│  session:{session_id}:last_observation                         [JSON]      │
│  ────────────────────────────────                                           │
│  Content: Most recent hand.observation (URL, page_signature, etc.)         │
│                                                                             │
│  ═══════════════════════════════════════════════════════════════════════   │
│  CATEGORY 2: Working Memory (TTL: 1-4 hours)                               │
│  ═══════════════════════════════════════════════════════════════════════   │
│                                                                             │
│  memory:{session_id}:context                                   [LIST]      │
│  ───────────────────────────                                                │
│  Content: Recent conversation/action history for LLM context                │
│  Max items: 50 (sliding window)                                             │
│                                                                             │
│  memory:{session_id}:extracted                                 [HASH]      │
│  ─────────────────────────────                                              │
│  Fields: Extracted data during session                                      │
│    job_title: "Senior Python Developer"                                     │
│    company: "TechCorp"                                                      │
│    required_skills: ["Python", "Django", "PostgreSQL"]                     │
│    ...                                                                      │
│                                                                             │
│  ═══════════════════════════════════════════════════════════════════════   │
│  CATEGORY 3: Cache (TTL: varies)                                           │
│  ═══════════════════════════════════════════════════════════════════════   │
│                                                                             │
│  cache:selector:{domain}:{ui_ref_id}                           [STRING]    │
│  ─────────────────────────────────────                                      │
│  Content: Resolved CSS/XPath selector for UI element                        │
│  TTL: 1 hour                                                                │
│  Purpose: Avoid re-resolving UIRef every time                              │
│                                                                             │
│  cache:llm:{model}:{prompt_hash}                               [STRING]    │
│  ──────────────────────────────                                             │
│  Content: LLM response for identical prompt                                 │
│  TTL: 15 minutes                                                            │
│  Purpose: Avoid redundant LLM calls                                        │
│                                                                             │
│  cache:page_signature:{url_hash}                               [HASH]      │
│  ────────────────────────────────                                           │
│  Fields: Cached page analysis (form fields, buttons, etc.)                 │
│  TTL: 30 minutes                                                            │
│                                                                             │
│  ═══════════════════════════════════════════════════════════════════════   │
│  CATEGORY 4: Coordination Flags (TTL: varies)                              │
│  ═══════════════════════════════════════════════════════════════════════   │
│                                                                             │
│  flag:{session_id}:awaiting_human                              [STRING]    │
│  ────────────────────────────────                                           │
│  Content: HITL request ID if waiting, empty otherwise                       │
│  TTL: 10 minutes                                                            │
│                                                                             │
│  flag:{session_id}:pause_requested                             [STRING]    │
│  ─────────────────────────────────                                          │
│  Content: "1" if pause requested                                            │
│  TTL: none (cleared on resume)                                              │
│                                                                             │
│  lock:{resource_id}                                            [STRING]    │
│  ──────────────────                                                         │
│  Content: Session ID holding the lock                                       │
│  TTL: 30 seconds (auto-release)                                             │
│  Purpose: Prevent concurrent access to same browser                        │
│                                                                             │
│  ═══════════════════════════════════════════════════════════════════════   │
│  CATEGORY 5: Rate Limiting                                                 │
│  ═══════════════════════════════════════════════════════════════════════   │
│                                                                             │
│  ratelimit:{domain}:{action}                                   [STRING]    │
│  ───────────────────────────                                                │
│  Content: Counter with TTL                                                  │
│  Example: ratelimit:linkedin.com:apply = "5" (5 applications today)        │
│  TTL: 24 hours                                                              │
│                                                                             │
│  ═══════════════════════════════════════════════════════════════════════   │
│  CATEGORY 6: Real-time Pub/Sub Channels                                    │
│  ═══════════════════════════════════════════════════════════════════════   │
│                                                                             │
│  channel:session:{session_id}                                  [PUBSUB]    │
│  ────────────────────────────                                               │
│  Purpose: Real-time updates to UI (supplement to Kafka WebSocket)          │
│  Messages: status changes, HITL requests, quick notifications              │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 3.3 Redis Configuration

```yaml
# config/redis.yaml

redis:
  host: localhost
  port: 6379
  db: 0
  password: null  # Set in .env for production
  
  # Connection pool
  pool:
    max_connections: 50
    timeout: 5
  
  # Default TTLs (seconds)
  ttl:
    session_state: 86400      # 24 hours
    working_memory: 14400     # 4 hours
    selector_cache: 3600      # 1 hour
    llm_cache: 900            # 15 minutes
    page_cache: 1800          # 30 minutes
    hitl_flag: 600            # 10 minutes
    lock: 30                  # 30 seconds
    rate_limit: 86400         # 24 hours
  
  # Key prefixes
  prefixes:
    session: "session"
    memory: "memory"
    cache: "cache"
    flag: "flag"
    lock: "lock"
    ratelimit: "ratelimit"
```

### 3.4 Python Redis Client

```python
# core/state/redis_client.py
import redis.asyncio as redis
import json
from datetime import timedelta
from typing import Any

class StateStore:
    """Redis-based state store for ARIA"""
    
    def __init__(self, config: dict):
        self.redis = redis.Redis(
            host=config["host"],
            port=config["port"],
            db=config.get("db", 0),
            password=config.get("password"),
            decode_responses=True
        )
        self.ttl = config.get("ttl", {})
    
    # ─── Session State ──────────────────────────────────────────────
    
    async def set_session_state(self, session_id: str, state: dict):
        """Set session state"""
        key = f"session:{session_id}:state"
        await self.redis.hset(key, mapping=state)
        await self.redis.expire(key, self.ttl.get("session_state", 86400))
    
    async def get_session_state(self, session_id: str) -> dict:
        """Get session state"""
        key = f"session:{session_id}:state"
        return await self.redis.hgetall(key)
    
    async def update_session_status(self, session_id: str, status: str):
        """Update session status"""
        await self.redis.hset(
            f"session:{session_id}:state",
            "status", status
        )
    
    # ─── Working Memory ─────────────────────────────────────────────
    
    async def push_to_context(self, session_id: str, item: dict, max_items: int = 50):
        """Push item to context window (sliding window)"""
        key = f"memory:{session_id}:context"
        await self.redis.lpush(key, json.dumps(item))
        await self.redis.ltrim(key, 0, max_items - 1)
        await self.redis.expire(key, self.ttl.get("working_memory", 14400))
    
    async def get_context(self, session_id: str, limit: int = 20) -> list[dict]:
        """Get recent context items"""
        key = f"memory:{session_id}:context"
        items = await self.redis.lrange(key, 0, limit - 1)
        return [json.loads(item) for item in items]
    
    # ─── Cache ──────────────────────────────────────────────────────
    
    async def cache_selector(self, domain: str, ui_ref_id: str, selector: str):
        """Cache resolved selector"""
        key = f"cache:selector:{domain}:{ui_ref_id}"
        await self.redis.setex(
            key, 
            self.ttl.get("selector_cache", 3600),
            selector
        )
    
    async def get_cached_selector(self, domain: str, ui_ref_id: str) -> str | None:
        """Get cached selector"""
        key = f"cache:selector:{domain}:{ui_ref_id}"
        return await self.redis.get(key)
    
    async def cache_llm_response(self, model: str, prompt_hash: str, response: str):
        """Cache LLM response"""
        key = f"cache:llm:{model}:{prompt_hash}"
        await self.redis.setex(
            key,
            self.ttl.get("llm_cache", 900),
            response
        )
    
    async def get_cached_llm_response(self, model: str, prompt_hash: str) -> str | None:
        """Get cached LLM response"""
        key = f"cache:llm:{model}:{prompt_hash}"
        return await self.redis.get(key)
    
    # ─── Flags ──────────────────────────────────────────────────────
    
    async def set_awaiting_human(self, session_id: str, request_id: str):
        """Mark session as waiting for human"""
        key = f"flag:{session_id}:awaiting_human"
        await self.redis.setex(key, self.ttl.get("hitl_flag", 600), request_id)
    
    async def is_awaiting_human(self, session_id: str) -> str | None:
        """Check if session is waiting for human"""
        key = f"flag:{session_id}:awaiting_human"
        return await self.redis.get(key)
    
    async def clear_awaiting_human(self, session_id: str):
        """Clear waiting flag"""
        key = f"flag:{session_id}:awaiting_human"
        await self.redis.delete(key)
    
    # ─── Locks ──────────────────────────────────────────────────────
    
    async def acquire_lock(self, resource_id: str, session_id: str) -> bool:
        """Acquire lock on resource"""
        key = f"lock:{resource_id}"
        acquired = await self.redis.set(
            key, 
            session_id,
            nx=True,  # Only set if not exists
            ex=self.ttl.get("lock", 30)
        )
        return acquired is not None
    
    async def release_lock(self, resource_id: str, session_id: str):
        """Release lock if owned"""
        key = f"lock:{resource_id}"
        current = await self.redis.get(key)
        if current == session_id:
            await self.redis.delete(key)
    
    # ─── Rate Limiting ──────────────────────────────────────────────
    
    async def check_rate_limit(
        self, 
        domain: str, 
        action: str, 
        limit: int
    ) -> tuple[bool, int]:
        """Check and increment rate limit. Returns (allowed, current_count)"""
        key = f"ratelimit:{domain}:{action}"
        
        current = await self.redis.get(key)
        count = int(current) if current else 0
        
        if count >= limit:
            return False, count
        
        pipe = self.redis.pipeline()
        pipe.incr(key)
        pipe.expire(key, self.ttl.get("rate_limit", 86400))
        await pipe.execute()
        
        return True, count + 1
```

---

## 4) Storage Layer — Artifacts

### 4.1 چی ذخیره می‌شود

| Type | Format | Location | Retention |
|------|--------|----------|-----------|
| **Screenshots** | JPEG/PNG | `storage/snapshots/` | 7-30 days |
| **DOM Snapshots** | JSON | `storage/snapshots/` | 7-30 days |
| **Skills** | YAML | `artifacts/skills/` | Permanent (Git) |
| **Policies** | YAML | `artifacts/policies/` | Permanent (Git) |
| **UI Refs** | YAML | `artifacts/ui_refs/` | Permanent (Git) |
| **Selectors** | JSON | `artifacts/selectors/` | Permanent (Git) |

### 4.2 Content-Addressed Storage

Screenshots و DOM snapshots با SHA-256 hash نام‌گذاری می‌شوند:

```python
# core/storage/artifact_store.py
import hashlib
from pathlib import Path

class ArtifactStore:
    """Content-addressed artifact storage"""
    
    def __init__(self, base_path: Path):
        self.base_path = base_path
        self.snapshots_path = base_path / "snapshots"
        self.artifacts_path = base_path / "artifacts"
    
    async def store_snapshot(
        self, 
        content: bytes, 
        snapshot_type: str = "screenshot"
    ) -> str:
        """Store snapshot with content-addressed naming"""
        # Calculate SHA-256
        content_hash = hashlib.sha256(content).hexdigest()
        
        # Create ref
        ref = f"shot_{snapshot_type}_{content_hash[:16]}"
        
        # Determine extension
        ext = ".jpg" if snapshot_type == "screenshot" else ".json"
        
        # Store file
        file_path = self.snapshots_path / f"{ref}{ext}"
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        async with aiofiles.open(file_path, "wb") as f:
            await f.write(content)
        
        return ref
    
    async def get_snapshot(self, ref: str) -> bytes | None:
        """Retrieve snapshot by ref"""
        # Try common extensions
        for ext in [".jpg", ".png", ".json"]:
            file_path = self.snapshots_path / f"{ref}{ext}"
            if file_path.exists():
                async with aiofiles.open(file_path, "rb") as f:
                    return await f.read()
        return None
```

---

## 5) Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Complete Data Flow                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   User                                                                      │
│     │                                                                       │
│     │ "Apply to Python jobs"                                               │
│     ▼                                                                       │
│   ┌─────────┐                                                               │
│   │   UI    │                                                               │
│   └────┬────┘                                                               │
│        │                                                                    │
│        │ agent.command.v1                                                   │
│        ▼                                                                    │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                           KAFKA                                      │  │
│   │  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌────────────┐  │  │
│   │  │agent.command │ │ agent.plan   │ │hand.execution│ │human.action│  │  │
│   │  └──────────────┘ └──────────────┘ └──────────────┘ └────────────┘  │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│        │                      │                │               ▲            │
│        ▼                      ▼                ▼               │            │
│   ┌─────────┐           ┌─────────┐       ┌─────────┐         │            │
│   │  Brain  │──plan────►│  Hand   │──exec─│ Tools   │         │            │
│   └────┬────┘           └────┬────┘       └────┬────┘         │            │
│        │                     │                 │               │            │
│        │                     │                 │               │            │
│        ▼                     ▼                 ▼               │            │
│   ┌─────────────────────────────────────────────────────────┐ │            │
│   │                         REDIS                            │ │            │
│   │  session:state │ memory:context │ cache:selector │ flags │ │            │
│   └─────────────────────────────────────────────────────────┘ │            │
│        │                     │                                 │            │
│        │                     │ screenshot                      │            │
│        │                     ▼                                 │            │
│        │              ┌─────────────┐                          │            │
│        │              │   Storage   │                          │            │
│        │              │ (snapshots) │                          │            │
│        │              └─────────────┘                          │            │
│        │                                                       │            │
│        │                     ┌─────────────────────┐           │            │
│        │                     │   Learning Engine   │           │            │
│        │                     │ (consumes from Kafka)│           │            │
│        │                     └──────────┬──────────┘           │            │
│        │                                │                      │            │
│        │                                ▼                      │            │
│        │                     ┌─────────────────────┐           │            │
│        │                     │  Artifact Store     │           │            │
│        │                     │ (skills/policies)   │           │            │
│        │                     └─────────────────────┘           │            │
│        │                                                       │            │
│        │                                                       │            │
│        │ [If blocker/HITL needed]                              │            │
│        └───────────────────────────────────────────────────────┘            │
│                               │                                             │
│                               ▼                                             │
│                          ┌─────────┐                                        │
│                          │   UI    │ ← Shows HITL panel                     │
│                          └────┬────┘                                        │
│                               │                                             │
│                               │ User clicks/types                           │
│                               ▼                                             │
│                          human.action.v1 → Kafka → Learning                 │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 6) MVP Setup (Docker Compose)

```yaml
# docker-compose.yml
version: '3.8'

services:
  # Redpanda (Kafka-compatible, lighter)
  redpanda:
    image: redpandadata/redpanda:latest
    container_name: aria-redpanda
    command:
      - redpanda
      - start
      - --smp 1
      - --memory 1G
      - --overprovisioned
      - --kafka-addr PLAINTEXT://0.0.0.0:9092
      - --advertise-kafka-addr PLAINTEXT://localhost:9092
    ports:
      - "9092:9092"
      - "8081:8081"  # Schema Registry
      - "8082:8082"  # REST Proxy
    volumes:
      - redpanda-data:/var/lib/redpanda/data

  # Redpanda Console (UI for Kafka)
  redpanda-console:
    image: redpandadata/console:latest
    container_name: aria-redpanda-console
    ports:
      - "8080:8080"
    environment:
      - KAFKA_BROKERS=redpanda:9092
    depends_on:
      - redpanda

  # Redis
  redis:
    image: redis:7-alpine
    container_name: aria-redis
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data
    command: redis-server --appendonly yes

  # Redis Commander (UI for Redis)
  redis-commander:
    image: rediscommander/redis-commander:latest
    container_name: aria-redis-commander
    ports:
      - "8081:8081"
    environment:
      - REDIS_HOSTS=local:redis:6379

volumes:
  redpanda-data:
  redis-data:
```

**راه‌اندازی:**

```bash
# Start infrastructure
docker-compose up -d

# Verify
docker-compose ps

# Create Kafka topics
docker exec -it aria-redpanda rpk topic create \
  agent.command.v1 \
  agent.plan.v1 \
  hand.execution.v1 \
  hand.observation.v1 \
  human.action.v1 \
  eye.perception.v1 \
  learning.artifact.v1 \
  agent.error.v1

# Check topics
docker exec -it aria-redpanda rpk topic list
```

---

## 7) Comparison: What Goes Where

| Data | Kafka | Redis | Storage |
|------|-------|-------|---------|
| Event log (all events) | ✅ | ❌ | ❌ |
| Current session state | ❌ | ✅ | ❌ |
| Working memory / context | ❌ | ✅ | ❌ |
| Screenshots | ❌ (only ref) | ❌ | ✅ |
| Skills / Policies | ❌ (only ref) | ❌ | ✅ (Git) |
| UI Refs | ❌ (only ref) | Cache | ✅ (Git) |
| LLM response cache | ❌ | ✅ | ❌ |
| Rate limits | ❌ | ✅ | ❌ |
| Coordination flags | ❌ | ✅ | ❌ |
| Human actions (for learning) | ✅ | ❌ | ❌ |

---

## 8) وابستگی به سندهای دیگر

- **Event Model:** [event-model.md](event-model.md) — Event schemas
- **Architecture:** [architecture.md](architecture.md) — Event Bus component
- **Learning Loop:** [learning-loop.md](learning-loop.md) — How learning consumes events
- **Unified Memory:** [unified-memory.md](unified-memory.md) — Redis for working memory
- **UI Design:** [ui-design.md](ui-design.md) — UI consumes from Kafka
- **Artifact Store:** [artifact-store.md](artifact-store.md) — Storage layer details

---

**خلاصه:**

> **Kafka** = Event Bus for everything (durable، replayable، for learning).
> **Redis** = Speed layer for state (fast، ephemeral، for real-time).
> **Storage** = Artifacts (screenshots، skills، policies — files/Git).
> 
> Learning Engine از **Kafka** می‌خواند (human.action، failures) و artifact تولید می‌کند.
> Brain از **Redis** state می‌خواند و از **Kafka** events می‌گیرد.
> UI از **Kafka** events را stream می‌کند و در **Redis** status را چک می‌کند.
