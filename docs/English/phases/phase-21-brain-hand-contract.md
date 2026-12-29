---
title: "Phase 21: Brain↔Hand Contract & Core Schemas"
version: v1
date: "2026-02-04"
status: pending
priority: critical
---

# Phase 21: Brain↔Hand Contract & Core Schemas

## 🎯 Phase Goal

پیاده‌سازی قراردادها و اسکیماهای حیاتی ارتباط Brain و Hand:
- **CapabilityCall Schema** — درخواست اجرای capability
- **ExecutionResult Schema** — نتیجه اجرا
- **Brain↔Hand REST API** — اندپوینت‌های ارتباطی
- **Idempotency Mechanism** — جلوگیری از اجرای تکراری
- **Kafka Integration** — Event-driven alternative

> ⚠️ **Critical priority:** Without these contracts, Brain–Hand communication is unreliable.

## 📋 Prerequisites

```bash
mkdir -p src/aria/core/schemas
mkdir -p src/aria/api/routes
mkdir -p src/aria/core/safety

touch src/aria/core/schemas/execution.py
touch src/aria/api/routes/hand.py
touch src/aria/core/safety/idempotency.py
```

## 🔗 Reference

- **contracts-and-schemas.md** — schema definitions
- **safety-and-guardrails.md** — Idempotency

---

## Step ۱: CapabilityCall & ExecutionResult Schemas

```python
# src/aria/core/schemas/execution.py
"""
Core execution schemas for Brain↔Hand communication.

CapabilityCall: Brain → Hand request
ExecutionResult: Hand → Brain response
"""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field
import uuid


class EvidenceLevel(str, Enum):
    """Evidence collection level."""
    NONE = "none"
    BASIC = "basic"
    FULL = "full"


class ErrorCategory(str, Enum):
    """Error categories."""
    NETWORK = "network"
    TIMEOUT = "timeout"
    ELEMENT_NOT_FOUND = "element_not_found"
    VALIDATION = "validation"
    PERMISSION = "permission"
    SYSTEM = "system"
    UNKNOWN = "unknown"


class ExecutionContext(BaseModel):
    """Context for capability execution."""
    trace_id: str
    step_id: str
    session_id: str
    attempt: int = 1


class ExecutionConfig(BaseModel):
    """Configuration for execution."""
    timeout_ms: int = 30000
    retry_count: int = 2
    evidence_level: EvidenceLevel = EvidenceLevel.BASIC
    require_confirmation: bool = False


class CapabilityCall(BaseModel):
    """
    Request from Brain to Hand to execute a capability.
    
    This is the contract for Brain→Hand communication.
    """
    # Identity
    call_id: str = Field(default_factory=lambda: f"call_{uuid.uuid4().hex[:12]}")
    
    # What to execute
    capability: str  # e.g., "web.click", "web.fill_form"
    parameters: dict[str, Any] = Field(default_factory=dict)
    
    # UI references
    ui_refs: list[str] = Field(default_factory=list)  # UIRef IDs to use
    
    # Context
    context: ExecutionContext
    
    # Configuration
    execution_config: ExecutionConfig = Field(default_factory=ExecutionConfig)
    
    # Safety
    confirmation_token: str | None = None  # For high-risk actions
    idempotency_key: str | None = None  # For deduplication
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    def generate_idempotency_key(self) -> str:
        """Generate idempotency key if not set."""
        if not self.idempotency_key:
            self.idempotency_key = f"{self.context.trace_id}_{self.context.step_id}_{self.capability}"
        return self.idempotency_key


class ExecutionError(BaseModel):
    """Error information for failed execution."""
    code: str
    message: str
    recoverable: bool = False
    category: ErrorCategory = ErrorCategory.UNKNOWN
    details: dict[str, Any] | None = None
    stack_trace: str | None = None


class Observation(BaseModel):
    """Observation data from Hand."""
    observation_ref: str | None = None
    screenshot_ref: str | None = None
    dom_snapshot_ref: str | None = None
    current_url: str | None = None
    page_signature: str | None = None
    blockers: list[str] = Field(default_factory=list)
    visible_ui_refs: list[str] = Field(default_factory=list)


class ExecutionMetrics(BaseModel):
    """Metrics from execution."""
    duration_ms: int
    attempts: int = 1
    tool_id: str | None = None


class ExecutionResult(BaseModel):
    """
    Result from Hand after executing a capability.
    
    This is the contract for Hand→Brain communication.
    """
    # Identity
    execution_id: str = Field(default_factory=lambda: f"exec_{uuid.uuid4().hex[:12]}")
    call_id: str  # Links to CapabilityCall
    
    # Result
    success: bool
    output: dict[str, Any] | None = None
    
    # Error (if failed)
    error: ExecutionError | None = None
    
    # Observation (current state)
    observation: Observation | None = None
    
    # Metrics
    metrics: ExecutionMetrics | None = None
    
    # Metadata
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    @classmethod
    def success_result(
        cls,
        call_id: str,
        output: dict[str, Any],
        observation: Observation | None = None,
        duration_ms: int = 0
    ) -> "ExecutionResult":
        """Create successful result."""
        return cls(
            call_id=call_id,
            success=True,
            output=output,
            observation=observation,
            metrics=ExecutionMetrics(duration_ms=duration_ms)
        )
    
    @classmethod
    def failure_result(
        cls,
        call_id: str,
        error_code: str,
        error_message: str,
        recoverable: bool = False,
        category: ErrorCategory = ErrorCategory.UNKNOWN,
        duration_ms: int = 0
    ) -> "ExecutionResult":
        """Create failed result."""
        return cls(
            call_id=call_id,
            success=False,
            error=ExecutionError(
                code=error_code,
                message=error_message,
                recoverable=recoverable,
                category=category
            ),
            metrics=ExecutionMetrics(duration_ms=duration_ms)
        )
```

---

## Step ۲: Hand REST API Endpoints

```python
# src/aria/api/routes/hand.py
"""
Hand API endpoints for Brain↔Hand communication.

Endpoints:
- POST /api/hand/execute — Execute capability
- GET /api/hand/health — Health check
- POST /api/hand/observe — Get observation
"""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Depends

from aria.core.schemas.execution import (
    CapabilityCall,
    ExecutionResult,
    ExecutionError,
    ErrorCategory,
    Observation,
)
from aria.core.hand import get_hand
from aria.core.safety.idempotency import get_idempotency_manager
from aria.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/hand", tags=["hand"])


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    adapters: dict[str, bool]
    models_loaded: list[str]
    timestamp: datetime = Field(default_factory=datetime.utcnow)


@router.post("/execute", response_model=ExecutionResult)
async def execute_capability(call: CapabilityCall) -> ExecutionResult:
    """
    Execute a capability call.
    
    Brain sends CapabilityCall, Hand returns ExecutionResult.
    """
    import time
    start_time = time.time()
    
    # Check idempotency
    idempotency_manager = get_idempotency_manager()
    idempotency_key = call.generate_idempotency_key()
    
    cached_result = await idempotency_manager.get_cached_result(idempotency_key)
    if cached_result:
        logger.info(f"Returning cached result for {idempotency_key}")
        return cached_result
    
    try:
        # Get Hand instance
        hand = get_hand()
        
        # Execute capability
        result = await hand.execute(
            capability=call.capability,
            parameters=call.parameters,
            ui_refs=call.ui_refs,
            timeout_ms=call.execution_config.timeout_ms,
            evidence_level=call.execution_config.evidence_level
        )
        
        duration_ms = int((time.time() - start_time) * 1000)
        
        # Build execution result
        exec_result = ExecutionResult.success_result(
            call_id=call.call_id,
            output=result.get("output", {}),
            observation=Observation(
                current_url=result.get("current_url"),
                page_signature=result.get("page_signature"),
                blockers=result.get("blockers", []),
                screenshot_ref=result.get("screenshot_ref"),
            ),
            duration_ms=duration_ms
        )
        
        # Store for idempotency
        await idempotency_manager.store_result(idempotency_key, exec_result)
        
        return exec_result
        
    except TimeoutError:
        duration_ms = int((time.time() - start_time) * 1000)
        return ExecutionResult.failure_result(
            call_id=call.call_id,
            error_code="TIMEOUT",
            error_message=f"Execution timed out after {call.execution_config.timeout_ms}ms",
            recoverable=True,
            category=ErrorCategory.TIMEOUT,
            duration_ms=duration_ms
        )
        
    except Exception as e:
        duration_ms = int((time.time() - start_time) * 1000)
        logger.error(f"Execution failed: {e}")
        
        return ExecutionResult.failure_result(
            call_id=call.call_id,
            error_code="EXECUTION_ERROR",
            error_message=str(e),
            recoverable=False,
            category=ErrorCategory.SYSTEM,
            duration_ms=duration_ms
        )


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Check Hand health and adapter status."""
    hand = get_hand()
    
    adapters = {
        "playwright": await hand.check_playwright_health(),
        "desktop": await hand.check_desktop_health(),
    }
    
    return HealthResponse(
        status="healthy" if all(adapters.values()) else "degraded",
        adapters=adapters,
        models_loaded=[]
    )


@router.post("/observe")
async def get_observation(execution_id: str) -> Observation:
    """Get observation for an execution."""
    # Would retrieve stored observation
    raise HTTPException(status_code=404, detail="Observation not found")
```

---

## Step ۳: Idempotency Manager

```python
# src/aria/core/safety/idempotency.py
"""
Idempotency Manager for ARIA.

Prevents duplicate execution of capabilities.
Uses Redis for caching results.
"""

import json
from datetime import timedelta

import redis.asyncio as redis

from aria.config import get_settings
from aria.core.schemas.execution import ExecutionResult
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class IdempotencyManager:
    """
    Manages idempotency for capability execution.
    
    Features:
    - Check if key exists
    - Store result with TTL
    - Get cached result
    """
    
    def __init__(self, ttl_seconds: int = 3600):
        settings = get_settings()
        self._redis_url = settings.redis.url
        self._redis: redis.Redis | None = None
        self._prefix = "aria:idempotency:"
        self._ttl = timedelta(seconds=ttl_seconds)
    
    async def _get_redis(self) -> redis.Redis:
        """Get Redis connection."""
        if self._redis is None:
            self._redis = redis.from_url(self._redis_url)
        return self._redis
    
    async def check_idempotency(self, key: str) -> bool:
        """
        Check if idempotency key exists.
        
        Args:
            key: Idempotency key
        
        Returns:
            True if key exists (should not re-execute)
        """
        try:
            r = await self._get_redis()
            return await r.exists(f"{self._prefix}{key}")
        except Exception as e:
            logger.error(f"Redis error: {e}")
            return False
    
    async def store_result(
        self,
        key: str,
        result: ExecutionResult,
        ttl: int | None = None
    ) -> None:
        """
        Store execution result.
        
        Args:
            key: Idempotency key
            result: Execution result to cache
            ttl: TTL in seconds (default: 1 hour)
        """
        try:
            r = await self._get_redis()
            
            # Serialize result
            data = result.model_dump_json()
            
            # Store with TTL
            ttl_seconds = ttl or int(self._ttl.total_seconds())
            await r.setex(
                f"{self._prefix}{key}",
                ttl_seconds,
                data
            )
            
            logger.debug(f"Stored idempotency result: {key}")
            
        except Exception as e:
            logger.error(f"Failed to store result: {e}")
    
    async def get_cached_result(self, key: str) -> ExecutionResult | None:
        """
        Get cached execution result.
        
        Args:
            key: Idempotency key
        
        Returns:
            Cached result or None
        """
        try:
            r = await self._get_redis()
            data = await r.get(f"{self._prefix}{key}")
            
            if data:
                return ExecutionResult.model_validate_json(data)
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get cached result: {e}")
            return None
    
    async def clear(self, key: str) -> bool:
        """Clear idempotency key."""
        try:
            r = await self._get_redis()
            return await r.delete(f"{self._prefix}{key}") > 0
        except Exception as e:
            logger.error(f"Failed to clear key: {e}")
            return False


# Singleton
_manager: IdempotencyManager | None = None


def get_idempotency_manager() -> IdempotencyManager:
    """Get idempotency manager singleton."""
    global _manager
    if _manager is None:
        _manager = IdempotencyManager()
    return _manager
```

---

## Step ۴: Kafka Topics for Event-Driven

```python
# src/aria/adapters/kafka/brain_hand_topics.py
"""
Kafka topics for Brain↔Hand event-driven communication.

Topics:
- brain.capability_call.v1 — Brain publishes CapabilityCall
- hand.execution.v1 — Hand publishes ExecutionResult
- hand.observation.v1 — Hand publishes Observation
"""

from aria.adapters.kafka.event_bus import get_event_bus
from aria.core.schemas.execution import CapabilityCall, ExecutionResult
from aria.utils.logging import get_logger

logger = get_logger(__name__)


TOPIC_CAPABILITY_CALL = "brain.capability_call.v1"
TOPIC_EXECUTION_RESULT = "hand.execution.v1"
TOPIC_OBSERVATION = "hand.observation.v1"


class BrainHandEventBridge:
    """
    Event-driven bridge between Brain and Hand.
    
    Alternative to REST API for async execution.
    """
    
    def __init__(self):
        self.event_bus = get_event_bus()
    
    async def publish_capability_call(self, call: CapabilityCall) -> None:
        """Publish capability call from Brain."""
        await self.event_bus.publish(
            TOPIC_CAPABILITY_CALL,
            call.model_dump(mode="json")
        )
        logger.debug(f"Published capability call: {call.call_id}")
    
    async def publish_execution_result(self, result: ExecutionResult) -> None:
        """Publish execution result from Hand."""
        await self.event_bus.publish(
            TOPIC_EXECUTION_RESULT,
            result.model_dump(mode="json")
        )
        logger.debug(f"Published execution result: {result.execution_id}")
    
    async def subscribe_capability_calls(self, handler):
        """Subscribe to capability calls (for Hand)."""
        await self.event_bus.subscribe(
            TOPIC_CAPABILITY_CALL,
            handler,
            group_id="hand-executor"
        )
    
    async def subscribe_execution_results(self, handler):
        """Subscribe to execution results (for Brain)."""
        await self.event_bus.subscribe(
            TOPIC_EXECUTION_RESULT,
            handler,
            group_id="brain-coordinator"
        )


def get_brain_hand_bridge() -> BrainHandEventBridge:
    return BrainHandEventBridge()
```

---

## ✅ Phase Completion Checklist

### Schemas
- [ ] `src/aria/core/schemas/execution.py` — CapabilityCall & ExecutionResult

### API
- [ ] `src/aria/api/routes/hand.py` — REST endpoints

### Safety
- [ ] `src/aria/core/safety/idempotency.py` — Idempotency Manager

### Kafka
- [ ] `src/aria/adapters/kafka/brain_hand_topics.py` — Event topics

### Test
- [ ] `tests/unit/schemas/test_execution.py`
- [ ] `tests/unit/safety/test_idempotency.py`
- [ ] `tests/integration/test_brain_hand_api.py`

---

## 📤 Phase outputs

1. **CapabilityCall Schema** — Complete request schema
2. **ExecutionResult Schema** — Complete response schema
3. **REST API** — `/api/hand/execute`, `/health`, `/observe`
4. **Idempotency** — No duplicate executions
5. **Kafka Topics** — Event-driven alternative

---

## 🔗 Next phase

[Phase 22: Observability Completion →](phase-22-observability-completion.md)
