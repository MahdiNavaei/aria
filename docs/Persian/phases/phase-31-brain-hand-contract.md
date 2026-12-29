---
title: "Phase 31: Brain↔Hand Contract + Windows Reliability"
version: v2
date: "2026-02-05"
status: pending
priority: critical
depends_on: ["phase-15", "phase-16", "phase-29"]
enables: ["phase-32"]
---

# فاز ۳۱: Brain↔Hand Contract + Windows Reliability 🔄

## 🎯 هدف فاز

پیاده‌سازی قراردادها و اسکیماهای حیاتی ارتباط Brain و Hand:
- **CapabilityCall Schema** — درخواست اجرای capability
- **ExecutionResult Schema** — نتیجه اجرا
- **Brain↔Hand REST API** — اندپوینت‌های ارتباطی
- **Idempotency Mechanism** — جلوگیری از اجرای تکراری
- 🆕 **Windows Interaction Reliability** — Strategies for reliable Windows automation
- 🆕 **Integration با Trust Envelope و ETAC**

> ⚠️ **اولویت بحرانی:** بدون این contracts، ارتباط Brain و Hand غیرقابل اعتماد است.

---

## 🆕 بخش ۰: Windows Interaction Reliability

### مشکل اصلی

```
Windows UI نسبت به Browser:
├── Flakier: UI elements کندتر render می‌شوند
├── Less Predictable: state سریع‌تر تغییر می‌کند
├── Harder to Identify: UIRef resolution پیچیده‌تر است
└── More Fragile: version changes باعث شکست می‌شود
```

### استراتژی‌های Reliability

```yaml
# config/windows_reliability.yaml
windows_reliability:
  
  # 1. UIRef Resolution Strategies
  uiref_resolution:
    max_retries: 3
    retry_delay_ms: 500
    fallback_strategies:
      - "accessibility_id"      # First try accessibility ID
      - "automation_id"         # Then automation ID
      - "name"                  # Then name
      - "class_name"            # Then class name
      - "xpath"                 # Last resort
    
    # Pre-action validation
    pre_action_validation:
      enabled: true
      checks:
        - element_exists: true
        - element_visible: true
        - element_enabled: true
        - element_in_viewport: true
  
  # 2. Action Execution Safeguards
  action_execution:
    click:
      pre_wait_ms: 100
      post_wait_ms: 200
      verify_click: true      # Verify element received click
      max_attempts: 3
    
    type:
      char_delay_ms: 50       # Slow typing for reliability
      verify_input: true      # Verify text was entered
      clear_before_type: true
    
    scroll:
      step_size: 100          # Pixels per scroll step
      wait_between_steps_ms: 50
  
  # 3. Window State Management
  window_state:
    ensure_foreground: true   # Always bring window to foreground
    wait_for_idle: true       # Wait for app to be idle
    idle_timeout_ms: 5000
    
    # Handle common Windows dialogs
    dialog_handlers:
      - type: "UAC"
        action: "wait_for_user"
      - type: "save_dialog"
        action: "dismiss"
      - type: "error_dialog"
        action: "log_and_dismiss"
```

### پرامپت Codex برای Windows Reliability

```
Create Windows Reliability module in src/aria/core/hand/windows/:

```python
# src/aria/core/hand/windows/__init__.py
"""
Windows Interaction Reliability for ARIA.

Provides reliable UI automation on Windows.
"""

from .uiref_resolver import UIRefResolver, ResolutionStrategy
from .action_executor import WindowsActionExecutor
from .state_manager import WindowStateManager
from .reliability import WindowsReliabilityGuard

__all__ = [
    "UIRefResolver",
    "ResolutionStrategy",
    "WindowsActionExecutor",
    "WindowStateManager",
    "WindowsReliabilityGuard",
]
```

```python
# src/aria/core/hand/windows/uiref_resolver.py
"""
UIRef Resolution for Windows.

Implements multiple fallback strategies for finding UI elements.
"""

from enum import Enum
from typing import Any
from datetime import datetime
from pydantic import BaseModel, Field

from aria.utils.logging import get_logger
from aria.observability.windows.signals import emit_windows_signal

logger = get_logger(__name__)


class ResolutionStrategy(str, Enum):
    """UIRef resolution strategies in priority order."""
    ACCESSIBILITY_ID = "accessibility_id"
    AUTOMATION_ID = "automation_id"
    NAME = "name"
    CLASS_NAME = "class_name"
    XPATH = "xpath"


class ResolutionResult(BaseModel):
    """Result of UIRef resolution."""
    success: bool
    element: Any | None = None
    strategy_used: ResolutionStrategy | None = None
    attempts: int = 0
    duration_ms: int = 0
    error: str | None = None


class UIRefResolver:
    """
    Resolves UIRefs to actual Windows UI elements.
    
    Features:
    - Multiple fallback strategies
    - Pre-action validation
    - Retry with delay
    - Signal emission for observability
    """
    
    STRATEGIES = [
        ResolutionStrategy.ACCESSIBILITY_ID,
        ResolutionStrategy.AUTOMATION_ID,
        ResolutionStrategy.NAME,
        ResolutionStrategy.CLASS_NAME,
        ResolutionStrategy.XPATH,
    ]
    
    def __init__(self):
        self._max_retries = 3
        self._retry_delay_ms = 500
        self._automation = None
    
    async def initialize(self) -> bool:
        """Initialize Windows automation."""
        try:
            from pywinauto import Application, Desktop
            self._automation = Desktop(backend="uia")
            return True
        except ImportError:
            logger.error("pywinauto not installed")
            return False
    
    async def resolve(
        self,
        uiref: dict[str, Any],
        context: dict[str, Any] | None = None,
    ) -> ResolutionResult:
        """
        Resolve UIRef to Windows element.
        
        Tries multiple strategies with fallback.
        """
        import time
        start_time = time.time()
        attempts = 0
        
        for attempt in range(self._max_retries):
            attempts += 1
            
            for strategy in self.STRATEGIES:
                try:
                    element = await self._try_strategy(strategy, uiref)
                    
                    if element:
                        # Validate element
                        if await self._validate_element(element):
                            duration_ms = int((time.time() - start_time) * 1000)
                            
                            emit_windows_signal(
                                "uiref.resolved",
                                {
                                    "uiref_id": uiref.get("id"),
                                    "strategy": strategy.value,
                                    "attempts": attempts,
                                    "duration_ms": duration_ms,
                                },
                            )
                            
                            return ResolutionResult(
                                success=True,
                                element=element,
                                strategy_used=strategy,
                                attempts=attempts,
                                duration_ms=duration_ms,
                            )
                
                except Exception as e:
                    logger.debug(
                        f"Strategy {strategy.value} failed",
                        error=str(e),
                        uiref=uiref.get("id"),
                    )
            
            # Wait before retry
            if attempt < self._max_retries - 1:
                await asyncio.sleep(self._retry_delay_ms / 1000)
        
        duration_ms = int((time.time() - start_time) * 1000)
        
        emit_windows_signal(
            "uiref.resolution_failed",
            {
                "uiref_id": uiref.get("id"),
                "attempts": attempts,
                "duration_ms": duration_ms,
            },
        )
        
        return ResolutionResult(
            success=False,
            attempts=attempts,
            duration_ms=duration_ms,
            error=f"Failed to resolve after {attempts} attempts",
        )
    
    async def _try_strategy(
        self,
        strategy: ResolutionStrategy,
        uiref: dict[str, Any],
    ) -> Any:
        """Try a specific resolution strategy."""
        if strategy == ResolutionStrategy.ACCESSIBILITY_ID:
            acc_id = uiref.get("accessibility_id")
            if acc_id:
                return self._automation.window(auto_id=acc_id)
        
        elif strategy == ResolutionStrategy.AUTOMATION_ID:
            auto_id = uiref.get("automation_id")
            if auto_id:
                return self._automation.window(auto_id=auto_id)
        
        elif strategy == ResolutionStrategy.NAME:
            name = uiref.get("name")
            if name:
                return self._automation.window(title=name)
        
        elif strategy == ResolutionStrategy.CLASS_NAME:
            class_name = uiref.get("class_name")
            if class_name:
                return self._automation.window(class_name=class_name)
        
        elif strategy == ResolutionStrategy.XPATH:
            xpath = uiref.get("xpath")
            if xpath:
                # XPath-like traversal
                pass
        
        return None
    
    async def _validate_element(self, element: Any) -> bool:
        """Validate that element is usable."""
        try:
            # Check exists
            if not element.exists():
                return False
            
            # Check visible
            if not element.is_visible():
                return False
            
            # Check enabled
            if not element.is_enabled():
                return False
            
            return True
        except Exception:
            return False


import asyncio
```

```python
# src/aria/core/hand/windows/reliability.py
"""
Windows Reliability Guard.

Wraps all Windows operations with reliability measures.
"""

from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator
from datetime import datetime

from aria.utils.logging import get_logger
from aria.core.trust import get_trust_gate, ActionCategory
from aria.failures import get_analyzer
from .uiref_resolver import UIRefResolver

logger = get_logger(__name__)


class WindowsReliabilityGuard:
    """
    Ensures reliable Windows interactions.
    
    Integrates with:
    - Trust Envelope: Check permissions before action
    - Failure Taxonomy: Record and classify failures
    - Observability: Emit Windows-specific signals
    """
    
    def __init__(self):
        self._resolver = UIRefResolver()
        self._trust_gate = get_trust_gate()
        self._failure_analyzer = get_analyzer()
        self._initialized = False
    
    async def initialize(self) -> bool:
        """Initialize reliability guard."""
        self._initialized = await self._resolver.initialize()
        return self._initialized
    
    @asynccontextmanager
    async def reliable_action(
        self,
        action_name: str,
        uiref: dict[str, Any] | None = None,
        trace_id: str | None = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        Context manager for reliable Windows actions.
        
        Usage:
            async with guard.reliable_action("click", uiref) as ctx:
                # Perform action
                ctx["element"].click()
        """
        context = {
            "element": None,
            "success": False,
            "start_time": datetime.utcnow(),
        }
        
        try:
            # 1. Check Trust constraints
            if not self._trust_gate.check_execution(
                ActionCategory.TOOL_ACTIVATION,
                f"windows.{action_name}",
            ):
                raise PermissionError(f"Action blocked by Trust: {action_name}")
            
            # 2. Resolve UIRef if provided
            if uiref:
                result = await self._resolver.resolve(uiref)
                if not result.success:
                    raise ValueError(f"UIRef resolution failed: {result.error}")
                context["element"] = result.element
            
            # 3. Yield for action execution
            yield context
            
            # 4. Mark success
            context["success"] = True
            
        except Exception as e:
            # Record failure
            await self._failure_analyzer.record_failure(
                error_message=str(e),
                component="windows_reliability",
                context={
                    "trace_id": trace_id,
                    "action": action_name,
                    "uiref": uiref,
                },
            )
            raise
        
        finally:
            # 5. Record outcome for Trust
            duration = (datetime.utcnow() - context["start_time"]).total_seconds()
            
            if context["success"]:
                await self._trust_gate.record_execution_outcome(True)
            else:
                await self._trust_gate.record_execution_outcome(False)
            
            logger.debug(
                f"Windows action completed",
                action=action_name,
                success=context["success"],
                duration_s=duration,
            )


# Singleton
_guard: WindowsReliabilityGuard | None = None


def get_reliability_guard() -> WindowsReliabilityGuard:
    """Get the reliability guard."""
    global _guard
    if _guard is None:
        _guard = WindowsReliabilityGuard()
    return _guard
```
```

---

## بخش ۱: CapabilityCall & ExecutionResult Schemas

### گام ۱: Core Schemas (با Trust Integration)

```python
# src/aria/core/schemas/execution.py
"""
Core execution schemas for Brain↔Hand communication.

CapabilityCall: Brain → Hand request
ExecutionResult: Hand → Brain response

🆕 Now integrated with Trust Envelope and ETAC.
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
    # 🆕 Trust-related
    TRUST_BLOCKED = "trust_blocked"
    ETAC_REJECTED = "etac_rejected"
    UNKNOWN = "unknown"


class ExecutionContext(BaseModel):
    """Context for capability execution."""
    trace_id: str
    step_id: str
    session_id: str
    attempt: int = 1
    # 🆕 Trust and ETAC context
    trust_level: str | None = None
    routing_decision_id: str | None = None


class ExecutionConfig(BaseModel):
    """Configuration for execution."""
    timeout_ms: int = 30000
    retry_count: int = 2
    evidence_level: EvidenceLevel = EvidenceLevel.BASIC
    require_confirmation: bool = False
    # 🆕 Windows reliability config
    windows_reliability_enabled: bool = True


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
    ui_refs: list[str] = Field(default_factory=list)
    
    # Context
    context: ExecutionContext
    
    # Configuration
    execution_config: ExecutionConfig = Field(default_factory=ExecutionConfig)
    
    # Safety
    confirmation_token: str | None = None
    idempotency_key: str | None = None
    
    # 🆕 ETAC context
    intent_id: str | None = None
    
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
    # 🆕 Why NOT? reference
    why_not_response_id: str | None = None


class Observation(BaseModel):
    """Observation data from Hand."""
    observation_ref: str | None = None
    screenshot_ref: str | None = None
    dom_snapshot_ref: str | None = None
    current_url: str | None = None
    page_signature: str | None = None
    blockers: list[str] = Field(default_factory=list)
    visible_ui_refs: list[str] = Field(default_factory=list)
    # 🆕 Windows-specific
    window_title: str | None = None
    process_name: str | None = None


class ExecutionResult(BaseModel):
    """
    Result from Hand to Brain after execution.
    
    This is the contract for Hand→Brain communication.
    """
    # Identity
    execution_id: str = Field(default_factory=lambda: f"exec_{uuid.uuid4().hex[:12]}")
    call_id: str  # Reference to CapabilityCall
    
    # Status
    success: bool
    status: str = "completed"  # completed, failed, timeout, blocked
    
    # Result data
    result: dict[str, Any] | None = None
    
    # Error if failed
    error: ExecutionError | None = None
    
    # Observation after execution
    observation: Observation | None = None
    
    # Timing
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    duration_ms: int | None = None
    
    # 🆕 Learning signal
    learning_eligible: bool = True  # Can this be used for learning?
    
    def calculate_duration(self) -> None:
        """Calculate duration in milliseconds."""
        if self.completed_at:
            delta = self.completed_at - self.started_at
            self.duration_ms = int(delta.total_seconds() * 1000)
```

---

## بخش ۲: Hand Executor (با Trust & ETAC Integration)

### گام ۲: HandExecutor

```python
# src/aria/core/hand/executor.py
"""
Hand Executor - executes capabilities with reliability guarantees.

🆕 Now integrated with:
- Trust Envelope: Check permissions before execution
- ETAC: Validate routing decisions
- Windows Reliability: Ensure reliable Windows interactions
- Failure Taxonomy: Record and classify failures
"""

from datetime import datetime
from typing import Any

from aria.utils.logging import get_logger
from aria.utils.events import emit_event
from aria.core.schemas.execution import (
    CapabilityCall,
    ExecutionResult,
    ExecutionError,
    ErrorCategory,
    Observation,
)
from aria.core.trust import get_trust_gate, ActionCategory
from aria.routing import get_router
from aria.inspector import get_inspector
from aria.failures import classify_failure

logger = get_logger(__name__)


class HandExecutor:
    """
    Executes capabilities requested by Brain.
    
    Features:
    - Trust-aware execution
    - ETAC validation
    - Windows reliability
    - Idempotency
    - Failure classification
    """
    
    def __init__(self):
        self._trust_gate = get_trust_gate()
        self._inspector = get_inspector()
        self._idempotency_cache: dict[str, ExecutionResult] = {}
    
    async def execute(self, call: CapabilityCall) -> ExecutionResult:
        """
        Execute a capability call.
        
        Steps:
        1. Check idempotency
        2. Validate with Trust Envelope
        3. Execute with reliability guard
        4. Classify any failures
        5. Record for learning
        """
        # 1. Idempotency check
        idempotency_key = call.generate_idempotency_key()
        if idempotency_key in self._idempotency_cache:
            logger.info("Returning cached result", key=idempotency_key)
            return self._idempotency_cache[idempotency_key]
        
        # 2. Trust check
        action_category = self._map_capability_to_category(call.capability)
        if not self._trust_gate.check_execution(action_category, call.capability):
            # Get Why NOT? explanation
            why_not = await self._inspector.inspect(
                action=call.capability,
                trace_id=call.context.trace_id,
                step_id=call.context.step_id,
            )
            
            return ExecutionResult(
                call_id=call.call_id,
                success=False,
                status="blocked",
                error=ExecutionError(
                    code="TRUST_BLOCKED",
                    message=f"Action blocked by Trust Envelope",
                    recoverable=False,
                    category=ErrorCategory.TRUST_BLOCKED,
                    why_not_response_id=why_not.response_id,
                ),
                learning_eligible=False,
            )
        
        # 3. Execute with reliability
        try:
            async with self._trust_gate.trust_aware_execution(action_category, call.capability):
                result = await self._do_execute(call)
                
        except PermissionError as e:
            result = ExecutionResult(
                call_id=call.call_id,
                success=False,
                status="blocked",
                error=ExecutionError(
                    code="PERMISSION_DENIED",
                    message=str(e),
                    category=ErrorCategory.PERMISSION,
                ),
                learning_eligible=False,
            )
        except Exception as e:
            # 4. Classify failure
            failure_record = classify_failure(
                error_message=str(e),
                component="hand_executor",
                context={
                    "trace_id": call.context.trace_id,
                    "capability": call.capability,
                },
            )
            
            result = ExecutionResult(
                call_id=call.call_id,
                success=False,
                status="failed",
                error=ExecutionError(
                    code=failure_record.fingerprint,
                    message=str(e),
                    category=ErrorCategory(failure_record.category.value),
                    recoverable=failure_record.severity.value in ["low", "medium"],
                ),
            )
        
        # 5. Cache for idempotency
        self._idempotency_cache[idempotency_key] = result
        
        # Emit event
        emit_event("hand.execution.completed", {
            "execution_id": result.execution_id,
            "capability": call.capability,
            "success": result.success,
            "trace_id": call.context.trace_id,
        })
        
        return result
    
    async def _do_execute(self, call: CapabilityCall) -> ExecutionResult:
        """Actually execute the capability."""
        # Route to appropriate handler based on capability prefix
        prefix = call.capability.split(".")[0]
        
        if prefix == "web":
            return await self._execute_web(call)
        elif prefix == "desktop":
            return await self._execute_desktop(call)
        else:
            raise ValueError(f"Unknown capability prefix: {prefix}")
    
    async def _execute_web(self, call: CapabilityCall) -> ExecutionResult:
        """Execute web capability."""
        # Implementation here
        pass
    
    async def _execute_desktop(self, call: CapabilityCall) -> ExecutionResult:
        """Execute desktop capability with Windows reliability."""
        from aria.core.hand.windows import get_reliability_guard
        
        guard = get_reliability_guard()
        await guard.initialize()
        
        # Get UIRef if provided
        uiref = None
        if call.ui_refs:
            # Look up UIRef
            pass
        
        async with guard.reliable_action(
            call.capability,
            uiref=uiref,
            trace_id=call.context.trace_id,
        ) as ctx:
            # Perform the actual action
            if "click" in call.capability:
                ctx["element"].click()
            elif "type" in call.capability:
                ctx["element"].type_keys(call.parameters.get("text", ""))
            # etc.
        
        return ExecutionResult(
            call_id=call.call_id,
            success=True,
            status="completed",
            observation=Observation(
                window_title=ctx.get("window_title"),
                process_name=ctx.get("process_name"),
            ),
        )
    
    def _map_capability_to_category(self, capability: str) -> ActionCategory:
        """Map capability to action category for Trust."""
        if "delete" in capability or "remove" in capability:
            return ActionCategory.DESTRUCTIVE
        if "submit" in capability or "send" in capability:
            return ActionCategory.WRITE
        if "read" in capability or "get" in capability:
            return ActionCategory.READ
        return ActionCategory.TOOL_ACTIVATION
```

---

## 🆕 بخش جدید: Local LLM Usage Optimization

### چرا بهینه‌سازی LLM محلی حیاتی است؟

> **چالش:** ARIA روی سیستم‌های معمولی با RAM و GPU محدود اجرا می‌شود.
>
> بدون بهینه‌سازی:
> - مدل‌های ۷B بیش از ۸GB VRAM نیاز دارند
> - Latency بالا تجربه کاربر را خراب می‌کند
> - مصرف انرژی و حرارت افزایش می‌یابد

### اصول طراحی

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    Local LLM Optimization Strategy                       │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                     1. Model Selection                           │    │
│  │  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐         │    │
│  │  │  Primary    │    │  Fallback   │    │   Cloud     │         │    │
│  │  │  (Small)    │───▶│  (Smaller)  │───▶│  (Optional) │         │    │
│  │  │  Qwen 7B    │    │  Phi-3 3.8B │    │  GPT-4o-mini│         │    │
│  │  └─────────────┘    └─────────────┘    └─────────────┘         │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                     2. Quantization                              │    │
│  │  ┌───────────────────────────────────────────────────────────┐  │    │
│  │  │  FP16 → INT8 → INT4                                        │  │    │
│  │  │  7GB  → 4GB  → 2GB  (approximate)                         │  │    │
│  │  └───────────────────────────────────────────────────────────┘  │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                     3. Task Routing                              │    │
│  │                                                                   │    │
│  │  Simple Tasks ──────────────────────────────▶ Small Model        │    │
│  │  Complex Reasoning ─────────────────────────▶ Primary Model      │    │
│  │  Multi-step Planning ───────────────────────▶ Cloud (if enabled) │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                     4. Neuron-Level Optimization                 │    │
│  │  ┌─────────────────────────────────────────────────────────────┐│    │
│  │  │  • Speculative Decoding: draft model + verify              ││    │
│  │  │  • KV-Cache Sharing: reuse context across calls            ││    │
│  │  │  • Partial Activation: not all neurons needed              ││    │
│  │  │  • Flash Attention: memory-efficient attention             ││    │
│  │  └─────────────────────────────────────────────────────────────┘│    │
│  └─────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────┘
```

### استراتژی ۱: انتخاب مدل‌های بهینه برای Edge

| مدل | سایز | VRAM (INT4) | کاربرد | نکته |
|-----|------|-------------|--------|------|
| **Qwen3 7B** | 7B | ~4GB | Brain اصلی | عالی برای فارسی |
| **Phi-3 Mini** | 3.8B | ~2GB | Fast routing | سبک و سریع |
| **Gemma 2B** | 2B | ~1.5GB | Simple tasks | کم‌ترین منابع |
| **TinyLlama** | 1.1B | ~1GB | Classification | فوق‌سریع |

### استراتژی ۲: Quantization Pipeline

```yaml
# config/llm_optimization.yaml
llm_optimization:
  
  # Quantization settings
  quantization:
    default_format: "int4"    # Options: fp16, int8, int4
    
    # Per-model overrides
    models:
      qwen3-7b:
        format: "int4"        # 4-bit for VRAM savings
        use_flash_attention: true
        max_context_length: 8192
      
      phi-3-mini:
        format: "int8"        # 8-bit for better quality
        use_flash_attention: true
        max_context_length: 4096
      
      tinyllama:
        format: "fp16"        # Small enough for fp16
        max_context_length: 2048
  
  # Memory management
  memory:
    max_models_in_vram: 2     # Maximum concurrent models
    offload_strategy: "lru"   # Least Recently Used
    preload_on_startup: ["qwen3-7b"]
  
  # Inference optimization
  inference:
    use_speculative_decoding: true
    draft_model: "tinyllama"
    kv_cache_reuse: true
    max_batch_size: 1
```

### استراتژی ۳: Task-Based Model Routing

```python
# src/aria/core/llm/router.py
"""
Task-Based LLM Router.

Routes tasks to appropriate models based on complexity.
"""

from enum import Enum
from typing import Any
from pydantic import BaseModel, Field

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class TaskComplexity(str, Enum):
    """Task complexity levels."""
    TRIVIAL = "trivial"       # Classification, extraction
    SIMPLE = "simple"         # Single-step reasoning
    MODERATE = "moderate"     # Multi-step with context
    COMPLEX = "complex"       # Planning, multi-domain reasoning


class ModelTier(str, Enum):
    """Model tiers for routing."""
    TINY = "tiny"             # TinyLlama, Gemma 2B
    SMALL = "small"           # Phi-3 Mini
    MEDIUM = "medium"         # Qwen3 7B
    LARGE = "large"           # Cloud API (optional)


class RoutingDecision(BaseModel):
    """Decision from LLM router."""
    task_complexity: TaskComplexity
    selected_tier: ModelTier
    selected_model: str
    reason: str
    estimated_latency_ms: int
    fallback_model: str | None = None


class LLMRouter:
    """
    Routes tasks to appropriate LLM based on complexity.
    
    Principles:
    1. Use smallest model that can complete task
    2. Fast classification → small model always
    3. Complex reasoning → medium model
    4. Never use large model if local can work
    """
    
    # Model mapping
    TIER_TO_MODEL = {
        ModelTier.TINY: "tinyllama",
        ModelTier.SMALL: "phi-3-mini",
        ModelTier.MEDIUM: "qwen3-7b",
        ModelTier.LARGE: "gpt-4o-mini",  # External, optional
    }
    
    # Complexity to tier mapping
    COMPLEXITY_TO_TIER = {
        TaskComplexity.TRIVIAL: ModelTier.TINY,
        TaskComplexity.SIMPLE: ModelTier.SMALL,
        TaskComplexity.MODERATE: ModelTier.MEDIUM,
        TaskComplexity.COMPLEX: ModelTier.MEDIUM,  # Default to local
    }
    
    # Estimated latencies (ms)
    ESTIMATED_LATENCY = {
        ModelTier.TINY: 100,
        ModelTier.SMALL: 300,
        ModelTier.MEDIUM: 800,
        ModelTier.LARGE: 2000,
    }
    
    def __init__(self, allow_cloud: bool = False):
        self._allow_cloud = allow_cloud
        self._complexity_classifier = ComplexityClassifier()
    
    async def route(
        self,
        task: str,
        context: dict[str, Any] | None = None,
    ) -> RoutingDecision:
        """
        Route task to appropriate model.
        
        Args:
            task: Task description or prompt
            context: Additional context
        
        Returns:
            RoutingDecision with model selection
        """
        # Step 1: Classify complexity
        complexity = await self._complexity_classifier.classify(task, context)
        
        # Step 2: Map to tier
        tier = self.COMPLEXITY_TO_TIER[complexity]
        
        # Step 3: Check if we should escalate to cloud
        if complexity == TaskComplexity.COMPLEX and self._allow_cloud:
            # Check if local model is struggling
            # This could be based on recent failures or explicit flags
            tier = ModelTier.LARGE
        
        # Step 4: Get model
        model = self.TIER_TO_MODEL[tier]
        
        # Step 5: Determine fallback
        fallback = None
        if tier != ModelTier.LARGE:
            # Fallback to next tier up
            tier_order = list(ModelTier)
            current_idx = tier_order.index(tier)
            if current_idx < len(tier_order) - 1:
                fallback = self.TIER_TO_MODEL[tier_order[current_idx + 1]]
        
        decision = RoutingDecision(
            task_complexity=complexity,
            selected_tier=tier,
            selected_model=model,
            reason=f"Complexity {complexity.value} → Tier {tier.value}",
            estimated_latency_ms=self.ESTIMATED_LATENCY[tier],
            fallback_model=fallback,
        )
        
        logger.info(
            "LLM routing decision",
            complexity=complexity.value,
            model=model,
            estimated_latency=decision.estimated_latency_ms,
        )
        
        return decision


class ComplexityClassifier:
    """
    Classifies task complexity for routing.
    
    Uses simple heuristics + optional tiny model.
    """
    
    # Patterns for complexity detection
    TRIVIAL_PATTERNS = [
        "classify", "extract", "parse", "yes or no",
        "true or false", "which", "select",
    ]
    
    SIMPLE_PATTERNS = [
        "summarize", "describe", "explain briefly",
        "what is", "define",
    ]
    
    COMPLEX_PATTERNS = [
        "plan", "design", "analyze", "compare",
        "step by step", "reasoning", "multiple",
    ]
    
    async def classify(
        self,
        task: str,
        context: dict[str, Any] | None = None,
    ) -> TaskComplexity:
        """Classify task complexity."""
        task_lower = task.lower()
        
        # Pattern matching (fast)
        for pattern in self.TRIVIAL_PATTERNS:
            if pattern in task_lower:
                return TaskComplexity.TRIVIAL
        
        for pattern in self.SIMPLE_PATTERNS:
            if pattern in task_lower:
                return TaskComplexity.SIMPLE
        
        for pattern in self.COMPLEX_PATTERNS:
            if pattern in task_lower:
                return TaskComplexity.COMPLEX
        
        # Length heuristic
        if len(task) < 50:
            return TaskComplexity.SIMPLE
        elif len(task) < 200:
            return TaskComplexity.MODERATE
        else:
            return TaskComplexity.COMPLEX
```

### استراتژی ۴: Speculative Decoding

```python
# src/aria/core/llm/speculative.py
"""
Speculative Decoding for faster inference.

Uses a small draft model to generate candidates,
then verifies with the main model.
"""

from typing import AsyncGenerator
from pydantic import BaseModel

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class SpeculativeConfig(BaseModel):
    """Configuration for speculative decoding."""
    draft_model: str = "tinyllama"
    main_model: str = "qwen3-7b"
    speculation_length: int = 4      # Tokens to speculate ahead
    acceptance_threshold: float = 0.8  # Probability threshold


class SpeculativeDecoder:
    """
    Speculative decoding for 2-3x speedup.
    
    How it works:
    1. Draft model generates K tokens quickly
    2. Main model verifies in parallel
    3. Accept matching tokens, reject rest
    4. Result: main model quality, draft model speed
    """
    
    def __init__(self, config: SpeculativeConfig):
        self._config = config
        self._draft_client = None
        self._main_client = None
    
    async def initialize(self):
        """Initialize both models."""
        from aria.core.llm.client import get_llm_client
        
        self._draft_client = get_llm_client(self._config.draft_model)
        self._main_client = get_llm_client(self._config.main_model)
    
    async def generate(
        self,
        prompt: str,
        max_tokens: int = 256,
    ) -> AsyncGenerator[str, None]:
        """
        Generate tokens using speculative decoding.
        
        Yields tokens as they're verified.
        """
        current_prompt = prompt
        total_tokens = 0
        
        while total_tokens < max_tokens:
            # Step 1: Draft generates K tokens
            draft_tokens = await self._draft_generate(
                current_prompt,
                self._config.speculation_length,
            )
            
            if not draft_tokens:
                break
            
            # Step 2: Main model verifies
            accepted = await self._verify_tokens(
                current_prompt,
                draft_tokens,
            )
            
            # Step 3: Yield accepted tokens
            for token in accepted:
                yield token
                total_tokens += 1
                
                if total_tokens >= max_tokens:
                    break
            
            # Update prompt for next iteration
            current_prompt += "".join(accepted)
            
            # If all rejected, generate one token with main model
            if not accepted:
                main_token = await self._main_generate(current_prompt, 1)
                if main_token:
                    yield main_token[0]
                    current_prompt += main_token[0]
                    total_tokens += 1
    
    async def _draft_generate(self, prompt: str, n_tokens: int) -> list[str]:
        """Generate tokens with draft model."""
        # Implementation depends on Ollama client
        pass
    
    async def _main_generate(self, prompt: str, n_tokens: int) -> list[str]:
        """Generate tokens with main model."""
        # Implementation depends on Ollama client
        pass
    
    async def _verify_tokens(
        self,
        prompt: str,
        draft_tokens: list[str],
    ) -> list[str]:
        """
        Verify draft tokens with main model.
        
        Returns accepted tokens (prefix that matches).
        """
        # Get main model's probability for each draft token
        accepted = []
        
        for i, token in enumerate(draft_tokens):
            test_prompt = prompt + "".join(draft_tokens[:i])
            prob = await self._get_token_probability(test_prompt, token)
            
            if prob >= self._config.acceptance_threshold:
                accepted.append(token)
            else:
                # Stop at first rejection
                break
        
        return accepted
    
    async def _get_token_probability(self, prompt: str, token: str) -> float:
        """Get probability of token given prompt."""
        # Implementation depends on Ollama client
        # Would use logprobs endpoint if available
        return 0.9  # Placeholder
```

### استراتژی ۵: KV-Cache Reuse

```python
# src/aria/core/llm/cache.py
"""
KV-Cache Management for efficient inference.

Reuses key-value caches across similar prompts.
"""

from datetime import datetime, timedelta
from typing import Any
from pydantic import BaseModel, Field
from hashlib import sha256


class CacheEntry(BaseModel):
    """A cached KV state."""
    cache_id: str
    prompt_hash: str
    prompt_prefix: str
    kv_state: Any  # The actual cache (model-specific)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_used: datetime = Field(default_factory=datetime.utcnow)
    use_count: int = 0


class KVCacheManager:
    """
    Manages KV caches for prompt prefixes.
    
    Benefits:
    - System prompts cached → fast second call
    - Similar prompts share context
    - Reduced computation and latency
    """
    
    def __init__(self, max_entries: int = 10):
        self._caches: dict[str, CacheEntry] = {}
        self._max_entries = max_entries
        self._ttl = timedelta(minutes=30)
    
    def _hash_prompt(self, prompt: str) -> str:
        """Hash a prompt for cache key."""
        return sha256(prompt.encode()).hexdigest()[:16]
    
    async def get_cache(self, prompt_prefix: str) -> CacheEntry | None:
        """
        Get cached KV state for a prompt prefix.
        
        If the new prompt starts with a cached prefix,
        we can reuse the KV state.
        """
        prompt_hash = self._hash_prompt(prompt_prefix)
        
        if prompt_hash in self._caches:
            entry = self._caches[prompt_hash]
            
            # Check TTL
            if datetime.utcnow() - entry.created_at > self._ttl:
                del self._caches[prompt_hash]
                return None
            
            # Update usage
            entry.last_used = datetime.utcnow()
            entry.use_count += 1
            
            return entry
        
        return None
    
    async def store_cache(
        self,
        prompt_prefix: str,
        kv_state: Any,
    ) -> str:
        """Store a KV cache entry."""
        prompt_hash = self._hash_prompt(prompt_prefix)
        
        # Evict if full
        if len(self._caches) >= self._max_entries:
            await self._evict_lru()
        
        entry = CacheEntry(
            cache_id=prompt_hash,
            prompt_hash=prompt_hash,
            prompt_prefix=prompt_prefix,
            kv_state=kv_state,
        )
        
        self._caches[prompt_hash] = entry
        
        return prompt_hash
    
    async def _evict_lru(self) -> None:
        """Evict least recently used cache."""
        if not self._caches:
            return
        
        lru_key = min(
            self._caches.keys(),
            key=lambda k: self._caches[k].last_used
        )
        
        del self._caches[lru_key]
    
    def find_matching_prefix(self, prompt: str) -> tuple[CacheEntry | None, str]:
        """
        Find the longest cached prefix that matches the prompt.
        
        Returns:
            Tuple of (cache_entry, remaining_prompt)
        """
        best_match: CacheEntry | None = None
        best_length = 0
        
        for entry in self._caches.values():
            if prompt.startswith(entry.prompt_prefix):
                if len(entry.prompt_prefix) > best_length:
                    best_match = entry
                    best_length = len(entry.prompt_prefix)
        
        if best_match:
            remaining = prompt[len(best_match.prompt_prefix):]
            return best_match, remaining
        
        return None, prompt
```

### فایل config برای LLM Optimization

```yaml
# config/llm_optimization.yaml
llm_optimization:
  
  # Model tiers
  tiers:
    tiny:
      models: ["tinyllama"]
      max_context: 2048
      quantization: "fp16"
    
    small:
      models: ["phi-3-mini"]
      max_context: 4096
      quantization: "int8"
    
    medium:
      models: ["qwen3-7b", "aya-expanse-8b"]
      max_context: 8192
      quantization: "int4"
    
    large:
      models: ["gpt-4o-mini", "claude-haiku"]
      max_context: 128000
      enabled: false  # Disabled by default
  
  # Routing configuration
  routing:
    default_tier: "medium"
    enable_speculative: true
    enable_cache: true
    
    # Task type overrides
    task_types:
      classification: "tiny"
      extraction: "small"
      planning: "medium"
      coding: "medium"
  
  # Speculative decoding
  speculative:
    enabled: true
    draft_model: "tinyllama"
    speculation_length: 4
    acceptance_threshold: 0.85
  
  # Cache settings
  cache:
    enabled: true
    max_entries: 20
    ttl_minutes: 30
    cache_system_prompts: true
  
  # Resource limits
  resources:
    max_vram_gb: 8
    max_ram_gb: 16
    max_concurrent_models: 2
    offload_to_cpu: true
```

---

## ✅ چک‌لیست تکمیل فاز

### Windows Reliability 🆕
- [ ] `src/aria/core/hand/windows/uiref_resolver.py` — UIRef resolution
- [ ] `src/aria/core/hand/windows/reliability.py` — Reliability guard
- [ ] Multiple fallback strategies
- [ ] Pre-action validation
- [ ] Integration با Trust Envelope
- [ ] Integration با Failure Taxonomy

### Core Schemas
- [ ] `src/aria/core/schemas/execution.py` — CapabilityCall, ExecutionResult
- [ ] Trust context fields
- [ ] ETAC context fields
- [ ] Windows-specific observation fields

### Hand Executor
- [ ] `src/aria/core/hand/executor.py` — HandExecutor
- [ ] Trust-aware execution
- [ ] Failure classification
- [ ] Why NOT? integration
- [ ] Idempotency

### Local LLM Optimization 🆕
- [ ] `src/aria/core/llm/router.py` — Task-based LLM routing
- [ ] `src/aria/core/llm/speculative.py` — Speculative decoding
- [ ] `src/aria/core/llm/cache.py` — KV-cache management
- [ ] `ComplexityClassifier` — Task complexity detection
- [ ] Integration با Brain برای automatic model selection
- [ ] Fallback mechanism به مدل‌های بزرگ‌تر
- [ ] Resource monitoring و dynamic offloading

### Config
- [ ] `config/windows_reliability.yaml`
- [ ] `config/llm_optimization.yaml` — 🆕 LLM optimization config

---

## 📎 خروجی‌های فاز

```
src/aria/core/
├── hand/
│   ├── executor.py           # Hand Executor
│   └── windows/
│       ├── __init__.py
│       ├── uiref_resolver.py # 🆕 UIRef resolution
│       └── reliability.py    # 🆕 Reliability guard
├── llm/                      # 🆕 LLM Optimization
│   ├── __init__.py
│   ├── router.py             # Task-based routing
│   ├── speculative.py        # Speculative decoding
│   └── cache.py              # KV-cache management
└── schemas/
    └── execution.py          # CapabilityCall, ExecutionResult

config/
├── windows_reliability.yaml  # 🆕 Windows config
└── llm_optimization.yaml     # 🆕 LLM optimization config
```

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 31 | Phase 15 (Trust Envelope) | Phase 32 (Observability Completion) |
| | Phase 16 (ETAC) | |
| | Phase 29 (MCP/Plugins & Learning Guardrails) | |

---

## ➡️ فاز بعدی

[Phase 32: Observability Completion](phase-32-observability-completion.md)
