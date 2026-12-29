---
title: "Phase 29: MCP, Plugins & Learning Guardrails"
version: v2
date: "2026-02-05"
status: pending
priority: high
depends_on: ["phase-19", "phase-20", "phase-28"]
enables: ["phase-30", "phase-31"]
---

# فاز ۲۹: MCP, Plugins & Learning Guardrails 🔄

## 🎯 هدف فاز

پیاده‌سازی کامل:
- **MCP Infrastructure** — ARIAMCPClient و Dynamic Tool Discovery
- **Cursor Plugin** — پلاگین برای IDE Cursor
- **Desktop Plugin** — پلاگین برای اتوماسیون دسکتاپ
- **Task Router** — مسیریابی task ها به domain مناسب
- 🆕 **Learning Guardrails** — یکپارچه با Trust, ETAC, Teacher, Failure Taxonomy

> 🔌 **اهمیت:** این فاز extensibility و safety یادگیری را با سیستم‌های جدید یکپارچه می‌کند.

---

## 🆕 بخش ۱: Learning Guardrails (یکپارچه‌سازی)

### مفهوم کلیدی

Learning Guardrails الان با سیستم‌های زیر یکپارچه است:
- **Trust Envelope (Phase 15)**: محدودیت‌های یادگیری بر اساس سطح اعتماد
- **ETAC (Phase 16)**: ثبت تصمیمات routing برای یادگیری
- **Why NOT? (Phase 17)**: توضیح عدم یادگیری
- **Replay (Phase 18)**: بازپخش برای تایید یادگیری
- **Failure Taxonomy (Phase 19)**: شناسایی خطاهای یادگیری
- **Teacher Feedback (Phase 20)**: تایید یادگیری توسط Teacher LLM

### پرامپت Codex

```
Create integrated Learning Guardrails in src/aria/core/learning/guardrails.py:

```python
# src/aria/core/learning/guardrails.py
"""
Learning Guardrails for ARIA.

Integrates with:
- Trust Envelope: Learning constraints based on trust level
- ETAC: Tool activation records for learning signals
- Teacher Feedback: External validation before learning
- Failure Taxonomy: Detecting learning-related failures
- Deterministic Replay: Verifying learned behaviors

CRITICAL RULES (from learning-loop.md):
1. Never learn from a single successful trace
2. Multi-trace validation required (min 3)
3. Quarantine new learnings until validated
4. Negative learning from confirmed failures
5. Teacher approval for promotion to active
"""

from enum import Enum
from datetime import datetime, timedelta
from typing import Any
from pydantic import BaseModel, Field
from uuid import uuid4

from aria.utils.logging import get_logger
from aria.utils.events import emit_event
from aria.core.trust import get_trust_envelope, TrustLevel
from aria.core.trust.constraints import LearningConstraints, get_learning_constraints_for_level
from aria.teacher import get_teacher_analyzer, LearningAction
from aria.failures import get_analyzer as get_failure_analyzer
from aria.replay import get_replay_engine

logger = get_logger(__name__)


class LearningState(str, Enum):
    """States of a learned item."""
    CANDIDATE = "candidate"       # Just observed, not yet validated
    VALIDATING = "validating"     # Being validated (multi-trace)
    QUARANTINED = "quarantined"   # Awaiting review
    ACTIVE = "active"             # Actively used
    AGING = "aging"               # Not recently used, confidence decaying
    RETIRED = "retired"           # No longer used


class LearningSource(str, Enum):
    """Where learning came from."""
    EXECUTION = "execution"       # From successful execution
    TEACHER = "teacher"           # From Teacher feedback
    HUMAN = "human"               # From human demonstration
    ROLLBACK = "rollback"         # From rollback (negative learning)


class LearnedItem(BaseModel):
    """
    A piece of learned knowledge.
    
    Could be:
    - A skill (how to do something)
    - A pattern (what to expect)
    - A constraint (what not to do)
    """
    item_id: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Classification
    item_type: str  # "skill", "pattern", "constraint"
    domain: str     # "job_apply", "cursor", "desktop"
    
    # Content
    name: str
    description: str
    content: dict[str, Any]  # The actual learned data
    
    # State
    state: LearningState = LearningState.CANDIDATE
    
    # Validation
    validation_traces: list[str] = Field(default_factory=list)
    required_validations: int = 3
    
    # Confidence
    confidence: float = 0.5  # 0-1
    last_used: datetime | None = None
    use_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    
    # Source
    source: LearningSource = LearningSource.EXECUTION
    source_trace_id: str | None = None
    teacher_feedback_id: str | None = None
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        total = self.success_count + self.failure_count
        if total == 0:
            return 0.0
        return self.success_count / total
    
    @property
    def is_validated(self) -> bool:
        """Check if item has enough validations."""
        return len(self.validation_traces) >= self.required_validations
    
    def add_validation(self, trace_id: str, success: bool) -> None:
        """Add a validation trace."""
        if success:
            self.validation_traces.append(trace_id)
            self.success_count += 1
        else:
            self.failure_count += 1


class LearningGuardrails:
    """
    Central controller for all learning in ARIA.
    
    Enforces:
    1. Trust-based constraints
    2. Multi-trace validation
    3. Teacher approval
    4. Confidence decay
    5. Rollback mechanisms
    """
    
    def __init__(self):
        self._trust_envelope = get_trust_envelope()
        self._teacher_analyzer = get_teacher_analyzer()
        self._failure_analyzer = get_failure_analyzer()
        self._replay_engine = get_replay_engine()
        
        self._items: dict[str, LearnedItem] = {}
        self._pending_validations: dict[str, list[str]] = {}  # item_id -> trace_ids
    
    async def propose_learning(
        self,
        item_type: str,
        name: str,
        content: dict[str, Any],
        source_trace_id: str,
        domain: str = "job_apply",
    ) -> LearnedItem | None:
        """
        Propose a new learning item.
        
        This does NOT immediately learn - it creates a CANDIDATE.
        
        Returns None if learning is blocked by constraints.
        """
        # 1. Check trust-based constraints
        constraints = self._get_learning_constraints()
        
        if not constraints.allow_new_skill_creation and item_type == "skill":
            logger.warning(
                "Learning blocked: new skill creation not allowed",
                trust_level=self._trust_envelope.level.value,
            )
            emit_event("learning.blocked", {
                "reason": "trust_constraint",
                "item_type": item_type,
                "name": name,
            })
            return None
        
        # 2. Create candidate item
        item = LearnedItem(
            item_type=item_type,
            domain=domain,
            name=name,
            description=f"Learned from trace {source_trace_id}",
            content=content,
            state=LearningState.CANDIDATE,
            source=LearningSource.EXECUTION,
            source_trace_id=source_trace_id,
        )
        
        # 3. Apply learning rate multiplier
        item.confidence = 0.5 * constraints.max_learning_rate_multiplier
        
        # 4. Quarantine if required
        if constraints.quarantine_new_skills_by_default:
            item.state = LearningState.QUARANTINED
        
        # 5. Store
        self._items[item.item_id] = item
        
        emit_event("learning.proposed", {
            "item_id": item.item_id,
            "item_type": item_type,
            "name": name,
            "state": item.state.value,
        })
        
        logger.info(
            "Learning proposed",
            item_id=item.item_id,
            item_type=item_type,
            name=name,
            state=item.state.value,
        )
        
        return item
    
    async def validate_learning(
        self,
        item_id: str,
        trace_id: str,
        success: bool,
    ) -> bool:
        """
        Add validation for a learning item.
        
        Multi-trace validation is REQUIRED.
        """
        item = self._items.get(item_id)
        if not item:
            return False
        
        item.add_validation(trace_id, success)
        
        # Check if ready for promotion
        if item.is_validated and item.state == LearningState.CANDIDATE:
            item.state = LearningState.VALIDATING
            
            # Request Teacher feedback
            await self._request_teacher_review(item)
        
        emit_event("learning.validation_added", {
            "item_id": item_id,
            "trace_id": trace_id,
            "success": success,
            "total_validations": len(item.validation_traces),
            "required": item.required_validations,
        })
        
        return True
    
    async def _request_teacher_review(self, item: LearnedItem) -> None:
        """Request Teacher LLM review for promotion."""
        if not item.source_trace_id:
            return
        
        try:
            feedback, decision = await self._teacher_analyzer.analyze_trace(
                item.source_trace_id,
                task_description=f"Learning validation for: {item.name}",
            )
            
            item.teacher_feedback_id = feedback.feedback_id
            
            if decision.action == LearningAction.PROMOTE:
                await self.promote_learning(item.item_id)
            elif decision.action == LearningAction.REJECT:
                await self.quarantine_learning(item.item_id, "Teacher rejected")
            elif decision.action == LearningAction.PARTIAL:
                # Partial learning - reduce confidence
                item.confidence *= decision.learning_weight
                item.state = LearningState.QUARANTINED
            else:
                # HOLD - keep in validating state
                item.state = LearningState.QUARANTINED
                
        except Exception as e:
            logger.error(f"Teacher review failed: {e}", item_id=item.item_id)
            item.state = LearningState.QUARANTINED
    
    async def promote_learning(self, item_id: str) -> bool:
        """
        Promote a validated item to ACTIVE.
        
        Requires:
        1. Sufficient validations
        2. Teacher approval (or high confidence)
        3. Trust level allows promotion
        """
        item = self._items.get(item_id)
        if not item:
            return False
        
        constraints = self._get_learning_constraints()
        
        if not constraints.allow_golden_trace_promotion:
            logger.warning(
                "Promotion blocked: not allowed by trust constraints",
                item_id=item_id,
            )
            return False
        
        if not item.is_validated:
            logger.warning(
                "Promotion blocked: insufficient validations",
                item_id=item_id,
                validations=len(item.validation_traces),
                required=item.required_validations,
            )
            return False
        
        item.state = LearningState.ACTIVE
        item.confidence = min(1.0, item.confidence * 1.2)  # Boost confidence
        
        emit_event("learning.promoted", {
            "item_id": item_id,
            "name": item.name,
            "confidence": item.confidence,
        })
        
        logger.info(
            "Learning promoted to ACTIVE",
            item_id=item_id,
            name=item.name,
            confidence=item.confidence,
        )
        
        return True
    
    async def quarantine_learning(
        self,
        item_id: str,
        reason: str,
    ) -> bool:
        """Quarantine a learning item for review."""
        item = self._items.get(item_id)
        if not item:
            return False
        
        item.state = LearningState.QUARANTINED
        
        emit_event("learning.quarantined", {
            "item_id": item_id,
            "name": item.name,
            "reason": reason,
        })
        
        logger.warning(
            "Learning quarantined",
            item_id=item_id,
            name=item.name,
            reason=reason,
        )
        
        return True
    
    async def record_usage(
        self,
        item_id: str,
        success: bool,
    ) -> None:
        """Record usage of a learned item."""
        item = self._items.get(item_id)
        if not item:
            return
        
        item.use_count += 1
        item.last_used = datetime.utcnow()
        
        if success:
            item.success_count += 1
            # Small confidence boost
            item.confidence = min(1.0, item.confidence + 0.01)
        else:
            item.failure_count += 1
            # Larger confidence penalty
            item.confidence = max(0.0, item.confidence - 0.05)
            
            # Check for quarantine threshold
            if item.success_rate < 0.5 and item.use_count >= 5:
                await self.quarantine_learning(
                    item_id,
                    f"Low success rate: {item.success_rate:.1%}",
                )
    
    async def apply_decay(self) -> None:
        """
        Apply confidence decay to aging items.
        
        Items not used recently lose confidence.
        """
        now = datetime.utcnow()
        decay_threshold = timedelta(hours=24)
        
        for item in self._items.values():
            if item.state != LearningState.ACTIVE:
                continue
            
            if item.last_used and now - item.last_used > decay_threshold:
                # Apply decay
                hours_since_use = (now - item.last_used).total_seconds() / 3600
                decay = 0.01 * (hours_since_use / 24)  # 1% per day
                item.confidence = max(0.0, item.confidence - decay)
                
                # Transition to AGING if confidence drops
                if item.confidence < 0.3:
                    item.state = LearningState.AGING
                    emit_event("learning.aging", {
                        "item_id": item.item_id,
                        "name": item.name,
                        "confidence": item.confidence,
                    })
    
    async def rollback_learning(
        self,
        item_id: str,
        reason: str,
    ) -> bool:
        """
        Rollback a learned item (negative learning).
        
        This creates a CONSTRAINT to prevent similar actions.
        """
        item = self._items.get(item_id)
        if not item:
            return False
        
        # Retire the item
        item.state = LearningState.RETIRED
        
        # Create negative constraint
        constraint = LearnedItem(
            item_type="constraint",
            domain=item.domain,
            name=f"NOT_{item.name}",
            description=f"Learned NOT to do: {item.name}. Reason: {reason}",
            content={
                "original_item_id": item_id,
                "original_content": item.content,
                "rollback_reason": reason,
            },
            state=LearningState.ACTIVE,
            source=LearningSource.ROLLBACK,
            confidence=0.9,  # High confidence in constraints
        )
        
        self._items[constraint.item_id] = constraint
        
        emit_event("learning.rollback", {
            "item_id": item_id,
            "constraint_id": constraint.item_id,
            "reason": reason,
        })
        
        logger.warning(
            "Learning rolled back",
            item_id=item_id,
            constraint_id=constraint.item_id,
            reason=reason,
        )
        
        return True
    
    def _get_learning_constraints(self) -> LearningConstraints:
        """Get current learning constraints from Trust Envelope."""
        return get_learning_constraints_for_level(self._trust_envelope.level)
    
    def get_active_items(
        self,
        item_type: str | None = None,
        domain: str | None = None,
    ) -> list[LearnedItem]:
        """Get active learned items."""
        result = []
        for item in self._items.values():
            if item.state != LearningState.ACTIVE:
                continue
            if item_type and item.item_type != item_type:
                continue
            if domain and item.domain != domain:
                continue
            result.append(item)
        return result
    
    def get_constraints(
        self,
        domain: str | None = None,
    ) -> list[LearnedItem]:
        """Get active constraints (negative learnings)."""
        return [
            item for item in self._items.values()
            if item.item_type == "constraint"
            and item.state == LearningState.ACTIVE
            and (domain is None or item.domain == domain)
        ]


# Singleton
_guardrails: LearningGuardrails | None = None


def get_learning_guardrails() -> LearningGuardrails:
    """Get the learning guardrails."""
    global _guardrails
    if _guardrails is None:
        _guardrails = LearningGuardrails()
    return _guardrails
```
```

---

## بخش ۲: MCP Infrastructure

### گام ۱: ARIAMCPClient

```python
# src/aria/core/mcp/client.py
"""
ARIA MCP Client for dynamic tool discovery.

Connects to MCP servers and discovers available tools.
Now integrated with ETAC for tool routing validation.
"""

import asyncio
from typing import Any
from mcp import Client, ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters

from aria.config import get_settings
from aria.utils.logging import get_logger
from aria.routing import get_router  # 🆕 ETAC integration

logger = get_logger(__name__)


class ARIAMCPClient:
    """
    MCP Client for ARIA.
    
    Features:
    - Connect to multiple MCP servers
    - Dynamic tool discovery
    - Tool invocation
    - 🆕 ETAC-aware routing validation
    """
    
    def __init__(self):
        self.sessions: dict[str, ClientSession] = {}
        self.tools: dict[str, dict] = {}  # tool_name -> {server, schema}
    
    async def connect(self, server_name: str, command: list[str]) -> bool:
        """Connect to MCP server."""
        try:
            server_params = StdioServerParameters(
                command=command[0],
                args=command[1:] if len(command) > 1 else []
            )
            
            session = await Client(server_params).connect()
            self.sessions[server_name] = session
            
            # Discover tools
            tools = await session.list_tools()
            for tool in tools:
                self.tools[f"{server_name}.{tool.name}"] = {
                    "server": server_name,
                    "schema": tool.inputSchema,
                    "description": tool.description
                }
            
            logger.info(f"Connected to MCP server: {server_name}", tools=len(tools))
            return True
            
        except Exception as e:
            logger.error(f"MCP connection failed: {e}")
            return False
    
    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any]
    ) -> Any:
        """Call a tool on MCP server."""
        if "." in tool_name:
            server_name, local_name = tool_name.split(".", 1)
        else:
            tool_info = self.tools.get(tool_name)
            if not tool_info:
                raise ValueError(f"Unknown tool: {tool_name}")
            server_name = tool_info["server"]
            local_name = tool_name.split(".")[-1]
        
        session = self.sessions.get(server_name)
        if not session:
            raise ValueError(f"Not connected to server: {server_name}")
        
        result = await session.call_tool(local_name, arguments)
        return result
    
    def get_available_tools(self) -> list[str]:
        """Get list of available tools."""
        return list(self.tools.keys())
    
    async def disconnect_all(self) -> None:
        """Disconnect from all servers."""
        for name, session in self.sessions.items():
            await session.close()
        self.sessions.clear()
        self.tools.clear()


_mcp_client: ARIAMCPClient | None = None

def get_mcp_client() -> ARIAMCPClient:
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = ARIAMCPClient()
    return _mcp_client
```

---

## بخش ۳: Plugins (Cursor & Desktop)

### گام ۲: CursorPlugin

```python
# src/aria/plugins/cursor/plugin.py
"""
Cursor Plugin for ARIA.

Provides capabilities for IDE automation.
"""

from typing import Any
from aria.core.brain.contracts import CapabilityCall, ExecutionResult
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class CursorPlugin:
    """Plugin for Cursor IDE automation."""
    
    CAPABILITIES = [
        "cursor.editor.open_file",
        "cursor.editor.edit_code",
        "cursor.terminal.run_command",
        "cursor.chat.send_message",
    ]
    
    def __init__(self):
        self._mcp_client = None
    
    async def initialize(self) -> bool:
        """Initialize plugin."""
        from aria.core.mcp import get_mcp_client
        self._mcp_client = get_mcp_client()
        
        # Connect to Cursor MCP server
        return await self._mcp_client.connect(
            "cursor",
            ["node", "cursor-mcp-server.js"]
        )
    
    async def execute(self, call: CapabilityCall) -> ExecutionResult:
        """Execute capability."""
        try:
            result = await self._mcp_client.call_tool(
                call.name,
                call.parameters
            )
            return ExecutionResult(
                execution_id=call.execution_id,
                capability=call.name,
                success=True,
                result=result,
            )
        except Exception as e:
            return ExecutionResult(
                execution_id=call.execution_id,
                capability=call.name,
                success=False,
                error=str(e),
            )
```

### گام ۳: DesktopPlugin

```python
# src/aria/plugins/desktop/plugin.py
"""
Desktop Plugin for ARIA.

Provides capabilities for Windows desktop automation.
"""

from typing import Any
from aria.core.brain.contracts import CapabilityCall, ExecutionResult
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class DesktopPlugin:
    """Plugin for Windows desktop automation."""
    
    CAPABILITIES = [
        "desktop.app.launch",
        "desktop.app.close",
        "desktop.excel.open_workbook",
        "desktop.excel.write_cell",
        "desktop.excel.read_cell",
        "desktop.window.focus",
        "desktop.window.minimize",
    ]
    
    def __init__(self):
        self._automation = None
    
    async def initialize(self) -> bool:
        """Initialize plugin."""
        try:
            from pywinauto import Application
            self._automation = Application
            return True
        except ImportError:
            logger.error("pywinauto not installed")
            return False
    
    async def execute(self, call: CapabilityCall) -> ExecutionResult:
        """Execute capability."""
        try:
            handler = getattr(self, f"_handle_{call.name.replace('.', '_')}", None)
            if not handler:
                raise ValueError(f"Unknown capability: {call.name}")
            
            result = await handler(call.parameters)
            return ExecutionResult(
                execution_id=call.execution_id,
                capability=call.name,
                success=True,
                result=result,
            )
        except Exception as e:
            return ExecutionResult(
                execution_id=call.execution_id,
                capability=call.name,
                success=False,
                error=str(e),
            )
    
    async def _handle_desktop_app_launch(self, params: dict) -> dict:
        """Launch an application."""
        app_path = params.get("path")
        app = self._automation(backend="uia").start(app_path)
        return {"pid": app.process}
    
    async def _handle_desktop_excel_open_workbook(self, params: dict) -> dict:
        """Open Excel workbook."""
        import openpyxl
        path = params.get("path")
        wb = openpyxl.load_workbook(path)
        return {"sheets": wb.sheetnames}
```

---

## بخش ۴: Task Router

### گام ۴: TaskRouter (یکپارچه با ETAC)

```python
# src/aria/core/router/task_router.py
"""
Task Router for ARIA.

Routes tasks to appropriate domain/plugin.
Now integrated with ETAC for consistent routing.
"""

from enum import Enum
from typing import Any

from aria.utils.logging import get_logger
from aria.routing import Intent, IntentType, get_router  # 🆕 ETAC

logger = get_logger(__name__)


class Domain(str, Enum):
    JOB_APPLY = "job_apply"
    CURSOR = "cursor"
    DESKTOP = "desktop"
    GENERIC = "generic"


class TaskRouter:
    """
    Routes tasks to appropriate domain and plugin.
    
    Integration with ETAC:
    - Uses Intent classification from ETAC
    - Respects Trust constraints
    - Records routing decisions
    """
    
    def __init__(self):
        self._etac_router = get_router()
        
        self._domain_keywords = {
            Domain.JOB_APPLY: ["apply", "job", "resume", "linkedin", "indeed"],
            Domain.CURSOR: ["code", "editor", "terminal", "debug", "ide"],
            Domain.DESKTOP: ["excel", "word", "outlook", "file", "folder"],
        }
    
    async def route_task(
        self,
        task_description: str,
        context: dict[str, Any] | None = None,
    ) -> Domain:
        """
        Route a task to the appropriate domain.
        """
        # Simple keyword matching
        task_lower = task_description.lower()
        
        for domain, keywords in self._domain_keywords.items():
            if any(kw in task_lower for kw in keywords):
                logger.info(f"Task routed to {domain.value}", task=task_description[:50])
                return domain
        
        return Domain.GENERIC
    
    def get_plugin_for_domain(self, domain: Domain):
        """Get the plugin for a domain."""
        from aria.plugins.cursor import CursorPlugin
        from aria.plugins.desktop import DesktopPlugin
        
        plugins = {
            Domain.CURSOR: CursorPlugin,
            Domain.DESKTOP: DesktopPlugin,
        }
        
        return plugins.get(domain)


_router: TaskRouter | None = None

def get_task_router() -> TaskRouter:
    global _router
    if _router is None:
        _router = TaskRouter()
    return _router
```

---

## ✅ چک‌لیست تکمیل فاز

### Learning Guardrails 🆕
- [ ] `src/aria/core/learning/guardrails.py` — Integrated guardrails
- [ ] Integration با Trust Envelope
- [ ] Integration با Teacher Feedback
- [ ] Multi-trace validation
- [ ] Confidence decay
- [ ] Rollback mechanism
- [ ] Negative learning (constraints)

### MCP
- [ ] `src/aria/core/mcp/client.py` — MCP Client
- [ ] Dynamic tool discovery
- [ ] Integration با ETAC

### Plugins
- [ ] `src/aria/plugins/cursor/plugin.py` — Cursor Plugin
- [ ] `src/aria/plugins/desktop/plugin.py` — Desktop Plugin

### Task Router
- [ ] `src/aria/core/router/task_router.py` — Task Router

### تست
- [ ] `tests/unit/learning/test_guardrails.py`
- [ ] `tests/unit/mcp/test_client.py`
- [ ] `tests/unit/plugins/test_cursor.py`
- [ ] `tests/unit/plugins/test_desktop.py`

---

## 📎 خروجی‌های فاز

```
src/aria/core/
├── learning/
│   └── guardrails.py       # 🆕 Integrated learning guardrails
├── mcp/
│   ├── __init__.py
│   └── client.py           # MCP Client
└── router/
    └── task_router.py      # Task Router

src/aria/plugins/
├── cursor/
│   ├── __init__.py
│   └── plugin.py
└── desktop/
    ├── __init__.py
    └── plugin.py
```

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 26 | Phase 19 (Failure Taxonomy) | Phase 28 (Brain↔Hand Contract) |
| | Phase 20 (Teacher Feedback) | |

---

## ➡️ فاز بعدی

[Phase 30: CLI, Deployment & Feature Flags](phase-30-cli-deployment-flags.md)

## Reality Findings (Phase 4)
- مسیرهای MCP اکنون قبل از connect/disconnect/call تحت policy wall بررسی می‌شوند.
- unknown server یا policy violation به‌صورت auditable deny ثبت می‌شود.

## What Changed in Phase 4
- مسیرهای کد: `src/aria/api/routes/mcp.py`, `src/aria/core/policy_wall/rules.py`, `src/aria/core/policy_wall/engine.py`.
- تست مرجع: `tests/integration/test_phase4_unknown_mcp_requires_user.py`, `tests/integration/test_phase4_permission_denied_audit.py`.

## Risks / Mitigations
- ریسک: allowlist ناقص برای serverهای جدید.
- کنترل: update کنترل‌شده در `config/policy_wall.yaml` + review.

## Reality Findings (Phase 5)
- مسیرهای tooling execution در Hand اکنون trust-score-aware هستند و روی metadata مربوط به MCP (`mcp_server/mcp_id`) resolution انجام می‌شود.
- sandbox network policy برای endpointهای مجاز MCP از `mcp_authorized_endpoints` استفاده می‌کند.
- remote runner مسیر delegation را به‌صورت ایزوله (feature-flagged) فراهم می‌کند و evidence reference برمی‌گرداند.

## What changed in Phase 5
- فایل‌های اصلی:
  - `src/aria/core/hand/trust_score.py`
  - `src/aria/core/hand/sandbox.py`
  - `src/aria/core/hand/remote_runner.py`
  - `src/aria/config/tooling_execution.py`
  - `config/tooling_execution.yaml`

## Risks / Mitigations (Phase 5)
- ریسک: server جدید MCP بدون audit/trust کافی.
  - کنترل: unknown/low-trust => confirmation/judge gating.
- ریسک: endpoint drift در network allowlist.
  - کنترل: management policy روی `mcp_authorized_endpoints` + CI security checks.

## Test Evidence
- `tests/integration/test_phase5_remote_runner_isolation.py`
- `tests/unit/core/hand/test_trust_score_phase5.py`
- `tests/unit/core/hand/test_sandbox_phase5.py`

## Reality Findings (Phase 6)
- rollout یادگیری وابسته به posture امنیتی tooling/MCP باقی مانده و bypass ندارد.
- اگر remote runner فعال باشد، identity/mTLS/receipt checks پیش‌نیاز promotion هستند.

## What changed in Phase 6
- `src/aria/core/learning_artifacts/promotion.py` (`validate_remote_runner_security`)
- `src/aria/config/learning_artifacts.py` (`remote_runner_security`)
- `src/aria/config/tooling_execution.py` (mTLS + receipt config)

## Risks / Mitigations
- ریسک: allowlist هویت runner تنظیم نشده.
  - کنترل: enforce allowlist در production + deny-by-default برای identity ناشناخته.

## Reality Findings (Phase 6.1)
- مسیر MCP/tooling مرتبط با learning rollout همچنان بدون bypass باقی ماند و identity policy runner قبل از execution enforce می‌شود.

## What changed in Phase 6.1
- `src/aria/core/hand/remote_runner.py` (preflight allowlist + identity match)
- `src/aria/config/tooling_execution.py` + `config/tooling_execution.yaml`

## Risks / Mitigations (Phase 6.1)
- ریسک: misconfig allowlist در prod.
  - کنترل: gate fail-closed + runbook عملیاتی.

## Evidence (Phase 6.1)
- `tests/integration/test_phase6_1_remote_runner_allowlist.py`
- `scripts/ci/check_phase6_1_learning_prod_hardening.py`

## به‌روزرسانی هم‌راستا با Phase 9 (Permissions UX + Partial Grants)
### Reality Findings
- مدل state یکپارچه integration برای حالات Connected/Limited/Expired/Revoked/Error پیاده‌سازی شد.
- مسیرهای connect/reauth/revoke/expire برای UX مجوزها اضافه شدند.

### What changed in Phase 9
- `src/aria/api/routes/integrations.py`
- `contracts/ui_api/permissions_scope_map.json`
- `Docs/product/permissions_ux.md`
- `Docs/product/integration_states.md`

### Risks / Mitigations
- Risk: persistence فعلی state درون‌پردازه‌ای است.
- Mitigation: plan برای انتقال به Redis در launch checklist.

### Code/Test References
- `tests/integration/test_phase9_permissions_states.py`
- `tests/e2e/phase9/test_phase9_integration_disconnect.py`
- `tests/e2e/phase9/test_phase9_partial_grant.py`
