---
title: "Phase 25: UI Integration + Interaction Contract + State Ownership"
version: v2
date: "2026-02-05"
status: pending
priority: critical
depends_on: ["phase-24"]
enables: ["phase-26", "phase-32"]
---

# فاز ۲۵: UI Integration + Contracts 🔄

> **یادداشت معماری:** مسیر runtime UI پروژه `frontend/` (Next.js) است؛ ارجاع‌های `src/aria/ui/react/components/*` در این سند legacy/design-spec محسوب می‌شوند.

## 🎯 هدف فاز

اتصال کامل **UI Streamlit** به **Backend FastAPI** با:
- **WebSocket Manager** برای دریافت real-time events
- **API Client** برای ارسال commands
- **HITL Integration** برای human-in-the-loop
- **Keyboard Shortcuts** برای power users
- 🆕 **UI Interaction Contract** — قرارداد تعاملات مجاز/غیرمجاز
- 🆕 **UI State Ownership** — UI مالک state نیست

> ⚠️ **اولویت بحرانی:** بدون این فاز، UI فقط نمایشی است و هیچ ارتباطی با Brain/Hand ندارد.

---

## 🆕 گام ۰: UI Design Principles (قبل از کدنویسی)

### UI Interaction Contract

قبل از شروع کدنویسی، باید بدانیم UI چه کارهایی **مجاز** و چه کارهایی **غیرمجاز** است.

#### Allowed Interactions (تعاملات مجاز)

```yaml
# config/ui_contract.yaml
allowed_interactions:
  user_initiated:
    - start_task:
        description: "شروع task جدید با هدف مشخص"
        requires_input: ["goal"]
        triggers_event: "user.start_requested"
    
    - pause_task:
        description: "توقف موقت task در حال اجرا"
        precondition: "task.status == running"
        triggers_event: "user.pause_requested"
    
    - resume_task:
        description: "ادامه task متوقف شده"
        precondition: "task.status == paused"
        triggers_event: "user.resume_requested"
    
    - stop_task:
        description: "توقف کامل task"
        precondition: "task.status in [running, paused]"
        triggers_event: "user.stop_requested"
        requires_confirmation: true
    
    - hitl_respond:
        description: "پاسخ به درخواست HITL"
        precondition: "hitl_request.active == true"
        valid_actions: ["done", "skip", "abort", "retry"]
        timeout_seconds: 300
    
    - send_chat:
        description: "ارسال پیام chat"
        max_length: 2000
        rate_limit: "10/minute"
    
    - change_settings:
        description: "تغییر تنظیمات UI"
        scope: "ui_only"  # فقط UI، نه system state

  observation_only:
    - view_screenshot: "مشاهده screenshot فعلی"
    - view_activity_log: "مشاهده لاگ فعالیت‌ها"
    - view_plan_steps: "مشاهده مراحل plan"
    - view_status: "مشاهده وضعیت agent"
    - view_metrics: "مشاهده متریک‌ها"
```

#### Forbidden Interactions (تعاملات غیرمجاز)

```yaml
forbidden_interactions:
  never_allowed:
    - direct_action_execution:
        reason: "UI نباید مستقیماً action اجرا کند"
        correct_approach: "فقط intent را به Brain ارسال کن"
    
    - direct_state_modification:
        reason: "UI نباید state سیستم را تغییر دهد"
        correct_approach: "فقط از API برای درخواست تغییر استفاده کن"
    
    - bypass_safety_checks:
        reason: "UI نباید safety checks را دور بزند"
        correct_approach: "همیشه از safety gate عبور کن"
    
    - force_trust_level:
        reason: "UI نباید trust level را force کند"
        correct_approach: "Trust توسط سیستم مدیریت می‌شود"
    
    - ignore_hitl_timeout:
        reason: "UI نباید timeout HITL را نادیده بگیرد"
        correct_approach: "پس از timeout، سیستم تصمیم می‌گیرد"

  conditional_restrictions:
    - bulk_operations:
        when: "trust_level == LOW"
        restriction: "عملیات دسته‌ای غیرفعال"
    
    - auto_approve:
        when: "task.is_destructive == true"
        restriction: "تایید خودکار غیرفعال"
```

### UI State Ownership Principle

```
┌─────────────────────────────────────────────────────────────────┐
│                    UI State Ownership                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ❌ UI is NOT the owner of:                                       │
│     • Task state (running, paused, stopped)                      │
│     • Plan state (current step, total steps)                     │
│     • Trust level                                                │
│     • Execution results                                          │
│     • Learning decisions                                         │
│                                                                   │
│  ✅ UI IS the owner of:                                           │
│     • Display preferences (theme, language)                      │
│     • Local UI state (collapsed panels, scroll position)         │
│     • Cached data for display only                               │
│     • User input buffers (before submission)                     │
│                                                                   │
│  📐 Rule:                                                         │
│     UI = Mirror of Backend State                                 │
│     UI reflects, UI does not dictate                             │
└─────────────────────────────────────────────────────────────────┘
```

### پرامپت Codex برای UI Contract Validator

```
Create UI Contract Validator in src/aria/ui/contract/validator.py:

```python
# src/aria/ui/contract/__init__.py
"""
UI Interaction Contract for ARIA.

Defines what UI is allowed and not allowed to do.
"""

from .validator import UIContractValidator, get_contract_validator
from .actions import UIAction, validate_action

__all__ = [
    "UIContractValidator",
    "get_contract_validator",
    "UIAction",
    "validate_action",
]
```

```python
# src/aria/ui/contract/validator.py
"""
UI Contract Validator.

Validates UI actions against the interaction contract.
"""

from enum import Enum
from datetime import datetime, timedelta
from typing import Any
from collections import defaultdict
from pydantic import BaseModel, Field

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class UIActionType(str, Enum):
    """Types of UI actions."""
    START_TASK = "start_task"
    PAUSE_TASK = "pause_task"
    RESUME_TASK = "resume_task"
    STOP_TASK = "stop_task"
    HITL_RESPOND = "hitl_respond"
    SEND_CHAT = "send_chat"
    CHANGE_SETTINGS = "change_settings"
    # Observation actions (always allowed)
    VIEW_SCREENSHOT = "view_screenshot"
    VIEW_ACTIVITY_LOG = "view_activity_log"
    VIEW_PLAN_STEPS = "view_plan_steps"
    VIEW_STATUS = "view_status"


class ValidationResult(BaseModel):
    """Result of contract validation."""
    allowed: bool
    action: UIActionType
    reason: str | None = None
    warnings: list[str] = Field(default_factory=list)


class UIContractValidator:
    """
    Validates UI actions against the interaction contract.
    
    Ensures:
    - Only allowed actions are permitted
    - Preconditions are met
    - Rate limits are respected
    - State ownership rules are enforced
    """
    
    def __init__(self):
        # Rate limiting
        self._action_counts: dict[str, list[datetime]] = defaultdict(list)
        self._rate_limits = {
            UIActionType.SEND_CHAT: (10, 60),  # 10 per 60 seconds
            UIActionType.START_TASK: (5, 60),
        }
        
        # Valid HITL actions
        self._valid_hitl_actions = {"done", "skip", "abort", "retry"}
    
    def validate(
        self,
        action: UIActionType,
        context: dict[str, Any],
    ) -> ValidationResult:
        """
        Validate an action against the contract.
        
        Args:
            action: The action to validate
            context: Current system context (task_status, hitl_active, etc.)
        
        Returns:
            ValidationResult with allowed/denied and reason
        """
        # Observation actions are always allowed
        if action in [
            UIActionType.VIEW_SCREENSHOT,
            UIActionType.VIEW_ACTIVITY_LOG,
            UIActionType.VIEW_PLAN_STEPS,
            UIActionType.VIEW_STATUS,
        ]:
            return ValidationResult(allowed=True, action=action)
        
        # Check rate limit
        rate_result = self._check_rate_limit(action)
        if not rate_result.allowed:
            return rate_result
        
        # Check preconditions
        precondition_result = self._check_preconditions(action, context)
        if not precondition_result.allowed:
            return precondition_result
        
        # Check specific action requirements
        specific_result = self._check_specific_requirements(action, context)
        if not specific_result.allowed:
            return specific_result
        
        # Record action for rate limiting
        self._record_action(action)
        
        return ValidationResult(allowed=True, action=action)
    
    def _check_rate_limit(self, action: UIActionType) -> ValidationResult:
        """Check if action exceeds rate limit."""
        if action not in self._rate_limits:
            return ValidationResult(allowed=True, action=action)
        
        max_count, window_seconds = self._rate_limits[action]
        window_start = datetime.utcnow() - timedelta(seconds=window_seconds)
        
        # Count recent actions
        recent = [
            t for t in self._action_counts[action.value]
            if t > window_start
        ]
        
        if len(recent) >= max_count:
            return ValidationResult(
                allowed=False,
                action=action,
                reason=f"Rate limit exceeded: {max_count} per {window_seconds}s",
            )
        
        return ValidationResult(allowed=True, action=action)
    
    def _check_preconditions(
        self,
        action: UIActionType,
        context: dict[str, Any],
    ) -> ValidationResult:
        """Check action preconditions."""
        task_status = context.get("task_status", "idle")
        hitl_active = context.get("hitl_active", False)
        
        if action == UIActionType.PAUSE_TASK:
            if task_status != "running":
                return ValidationResult(
                    allowed=False,
                    action=action,
                    reason="Cannot pause: task is not running",
                )
        
        elif action == UIActionType.RESUME_TASK:
            if task_status != "paused":
                return ValidationResult(
                    allowed=False,
                    action=action,
                    reason="Cannot resume: task is not paused",
                )
        
        elif action == UIActionType.STOP_TASK:
            if task_status not in ["running", "paused"]:
                return ValidationResult(
                    allowed=False,
                    action=action,
                    reason="Cannot stop: no active task",
                )
        
        elif action == UIActionType.HITL_RESPOND:
            if not hitl_active:
                return ValidationResult(
                    allowed=False,
                    action=action,
                    reason="No active HITL request",
                )
        
        return ValidationResult(allowed=True, action=action)
    
    def _check_specific_requirements(
        self,
        action: UIActionType,
        context: dict[str, Any],
    ) -> ValidationResult:
        """Check action-specific requirements."""
        if action == UIActionType.START_TASK:
            goal = context.get("goal")
            if not goal or len(goal.strip()) < 10:
                return ValidationResult(
                    allowed=False,
                    action=action,
                    reason="Goal must be at least 10 characters",
                )
        
        elif action == UIActionType.HITL_RESPOND:
            hitl_action = context.get("hitl_action")
            if hitl_action not in self._valid_hitl_actions:
                return ValidationResult(
                    allowed=False,
                    action=action,
                    reason=f"Invalid HITL action. Must be one of: {self._valid_hitl_actions}",
                )
        
        elif action == UIActionType.SEND_CHAT:
            message = context.get("message", "")
            if len(message) > 2000:
                return ValidationResult(
                    allowed=False,
                    action=action,
                    reason="Message exceeds 2000 character limit",
                )
        
        return ValidationResult(allowed=True, action=action)
    
    def _record_action(self, action: UIActionType) -> None:
        """Record action for rate limiting."""
        self._action_counts[action.value].append(datetime.utcnow())
        
        # Cleanup old entries
        window_start = datetime.utcnow() - timedelta(seconds=120)
        self._action_counts[action.value] = [
            t for t in self._action_counts[action.value]
            if t > window_start
        ]


# Singleton
_validator: UIContractValidator | None = None


def get_contract_validator() -> UIContractValidator:
    """Get the contract validator."""
    global _validator
    if _validator is None:
        _validator = UIContractValidator()
    return _validator


def validate_action(
    action: UIActionType,
    context: dict[str, Any],
) -> ValidationResult:
    """Convenience function to validate an action."""
    return get_contract_validator().validate(action, context)
```
```

---

## 📋 پیش‌نیازها و Setup

### چک‌لیست قبل از شروع

```bash
# ✅ فاز ۰ تا ۱۷ تکمیل شده باشند
python -c "from aria.core.brain import Brain; print('Brain OK')"
python -c "from aria.core.hand import get_hand; print('Hand OK')"
python -c "from aria.api.main import app; print('API OK')"
python -c "from aria.ui.app import main; print('UI OK')"
python -c "from aria.inspector import get_inspector; print('Why NOT OK')"

# ✅ سرویس‌های Docker اجرا باشند
docker compose ps  # redis, redpanda باید running باشند
```

### ایجاد ساختار فولدرها

```bash
# ایجاد دایرکتوری‌های جدید
mkdir -p src/aria/ui/websocket
mkdir -p src/aria/ui/api
mkdir -p src/aria/ui/contract
mkdir -p src/aria/ui/hooks
mkdir -p src/aria/ui/utils

touch src/aria/ui/websocket/__init__.py
touch src/aria/ui/websocket/manager.py
touch src/aria/ui/websocket/handlers.py

touch src/aria/ui/api/__init__.py
touch src/aria/ui/api/client.py

touch src/aria/ui/contract/__init__.py
touch src/aria/ui/contract/validator.py

touch src/aria/ui/utils/shortcuts.py
touch src/aria/ui/utils/state_sync.py
```

### Environment Variables

```bash
# اضافه کنید به .env
# UI Connection
UI_WS_URL=ws://localhost:8000/ws
UI_API_URL=http://localhost:8000/api
UI_RECONNECT_INTERVAL=5000
UI_HEARTBEAT_INTERVAL=30000

# HITL Settings
HITL_TIMEOUT_SECONDS=300
HITL_AUTO_SKIP_ON_TIMEOUT=false
```

---

## گام ۱: WebSocket Manager (UI Side)

### پرامپت Codex

```
Create WebSocket Manager for ARIA UI in src/aria/ui/websocket/manager.py:

Reference: Docs/Persian/ui-design.md section 6

The WebSocket Manager handles real-time communication between UI and Backend.
It receives events from Kafka through the API WebSocket endpoint.

```python
"""
WebSocket Manager for ARIA UI.

Handles:
- Connection to FastAPI WebSocket endpoint
- Auto-reconnect on disconnect
- Message parsing and routing
- Heartbeat for connection health
- Contract validation before sending

Example:
    manager = WebSocketManager(session_id="sess_123")
    await manager.connect()
    
    # Register handlers
    manager.on("screenshot", handle_screenshot)
    manager.on("execution", handle_execution)
    manager.on("hitl_request", handle_hitl)
    
    # Start receiving
    await manager.start_receiving()
"""

import asyncio
import json
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Awaitable
from dataclasses import dataclass, field

import websockets
from websockets.client import WebSocketClientProtocol

from aria.config import get_settings
from aria.utils.logging import get_logger
from aria.ui.contract import validate_action, UIActionType

logger = get_logger(__name__)


class ConnectionState(str, Enum):
    """WebSocket connection states."""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    RECONNECTING = "reconnecting"
    FAILED = "failed"


class WSMessageType(str, Enum):
    """Server → Client message types."""
    SCREENSHOT = "screenshot"
    EXECUTION = "execution"
    OBSERVATION = "observation"
    PLAN = "plan"
    HITL_REQUEST = "hitl_request"
    STATUS = "status"
    CHAT = "chat"
    ERROR = "error"
    HEARTBEAT = "heartbeat"
    # 🆕 Why NOT? responses
    WHY_NOT = "why_not"


@dataclass
class WSMessage:
    """Parsed WebSocket message."""
    type: WSMessageType
    data: dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    @classmethod
    def from_json(cls, raw: str) -> "WSMessage":
        """Parse from JSON string."""
        parsed = json.loads(raw)
        return cls(
            type=WSMessageType(parsed["type"]),
            data=parsed.get("data", {}),
            timestamp=datetime.fromisoformat(parsed.get("timestamp", datetime.utcnow().isoformat()))
        )


MessageHandler = Callable[[WSMessage], Awaitable[None]]


class WebSocketManager:
    """
    Manages WebSocket connection from UI to Backend.
    
    Features:
    - Auto-reconnect with exponential backoff
    - Message type routing
    - Heartbeat monitoring
    - Connection state tracking
    - 🆕 Contract validation for outgoing messages
    """
    
    def __init__(
        self,
        session_id: str,
        ws_url: str | None = None
    ):
        settings = get_settings()
        self.session_id = session_id
        self.ws_url = ws_url or f"{settings.ui.websocket.url}/session/{session_id}"
        self.reconnect_interval = settings.ui.websocket.reconnect_interval_ms / 1000
        self.heartbeat_interval = settings.ui.websocket.heartbeat_interval_ms / 1000
        self.max_reconnect_attempts = settings.ui.websocket.max_reconnect_attempts
        
        self._ws: WebSocketClientProtocol | None = None
        self._state = ConnectionState.DISCONNECTED
        self._handlers: dict[WSMessageType, list[MessageHandler]] = {}
        self._reconnect_count = 0
        self._running = False
        
        # State change callbacks
        self._on_state_change: list[Callable[[ConnectionState], None]] = []
        
        # 🆕 Track current context for validation
        self._current_context: dict[str, Any] = {}
    
    @property
    def state(self) -> ConnectionState:
        """Current connection state."""
        return self._state
    
    @property
    def is_connected(self) -> bool:
        """Check if connected."""
        return self._state == ConnectionState.CONNECTED
    
    def update_context(self, context: dict[str, Any]) -> None:
        """Update current context for contract validation."""
        self._current_context.update(context)
    
    def on(self, message_type: WSMessageType | str, handler: MessageHandler) -> None:
        """Register handler for message type."""
        if isinstance(message_type, str):
            message_type = WSMessageType(message_type)
        
        if message_type not in self._handlers:
            self._handlers[message_type] = []
        self._handlers[message_type].append(handler)
    
    def on_state_change(self, callback: Callable[[ConnectionState], None]) -> None:
        """Register callback for state changes."""
        self._on_state_change.append(callback)
    
    def _set_state(self, state: ConnectionState) -> None:
        """Update state and notify callbacks."""
        if self._state != state:
            self._state = state
            logger.info("WebSocket state changed", state=state.value, session=self.session_id)
            for callback in self._on_state_change:
                try:
                    callback(state)
                except Exception as e:
                    logger.error("State change callback error", error=str(e))
    
    async def connect(self) -> bool:
        """Establish WebSocket connection."""
        if self._state == ConnectionState.CONNECTED:
            return True
        
        self._set_state(ConnectionState.CONNECTING)
        
        try:
            self._ws = await websockets.connect(
                self.ws_url,
                ping_interval=self.heartbeat_interval,
                ping_timeout=10
            )
            self._set_state(ConnectionState.CONNECTED)
            self._reconnect_count = 0
            
            logger.info("WebSocket connected", url=self.ws_url, session=self.session_id)
            return True
            
        except Exception as e:
            logger.error("WebSocket connection failed", error=str(e), url=self.ws_url)
            self._set_state(ConnectionState.DISCONNECTED)
            return False
    
    async def disconnect(self) -> None:
        """Close WebSocket connection."""
        self._running = False
        
        if self._ws:
            await self._ws.close()
            self._ws = None
        
        self._set_state(ConnectionState.DISCONNECTED)
        logger.info("WebSocket disconnected", session=self.session_id)
    
    async def start_receiving(self) -> None:
        """Start receiving messages (blocking)."""
        self._running = True
        
        while self._running:
            if not self.is_connected:
                if not await self._reconnect():
                    break
                continue
            
            try:
                raw_message = await self._ws.recv()
                message = WSMessage.from_json(raw_message)
                await self._dispatch(message)
                
            except websockets.ConnectionClosed:
                logger.warning("WebSocket connection closed", session=self.session_id)
                self._set_state(ConnectionState.DISCONNECTED)
                
            except json.JSONDecodeError as e:
                logger.error("Invalid JSON message", error=str(e))
                
            except Exception as e:
                logger.error("Error receiving message", error=str(e))
    
    async def _dispatch(self, message: WSMessage) -> None:
        """Dispatch message to registered handlers."""
        # 🆕 Update context from certain message types
        if message.type == WSMessageType.STATUS:
            self.update_context({
                "task_status": message.data.get("status"),
            })
        elif message.type == WSMessageType.HITL_REQUEST:
            self.update_context({"hitl_active": True})
        
        handlers = self._handlers.get(message.type, [])
        
        for handler in handlers:
            try:
                await handler(message)
            except Exception as e:
                logger.error(
                    "Handler error",
                    message_type=message.type.value,
                    error=str(e)
                )
    
    async def _reconnect(self) -> bool:
        """Attempt to reconnect with exponential backoff."""
        if self._reconnect_count >= self.max_reconnect_attempts:
            logger.error("Max reconnect attempts reached", session=self.session_id)
            self._set_state(ConnectionState.FAILED)
            return False
        
        self._set_state(ConnectionState.RECONNECTING)
        self._reconnect_count += 1
        
        wait_time = self.reconnect_interval * (2 ** (self._reconnect_count - 1))
        wait_time = min(wait_time, 60)
        
        logger.info(
            "Reconnecting",
            attempt=self._reconnect_count,
            wait_seconds=wait_time,
            session=self.session_id
        )
        
        await asyncio.sleep(wait_time)
        return await self.connect()
    
    async def send(self, message_type: str, data: dict[str, Any]) -> bool:
        """
        Send message to server.
        
        🆕 Now validates against UI contract before sending.
        """
        if not self.is_connected:
            logger.warning("Cannot send: not connected")
            return False
        
        # 🆕 Validate action against contract
        action_type = self._map_message_to_action(message_type)
        if action_type:
            validation = validate_action(action_type, {**self._current_context, **data})
            if not validation.allowed:
                logger.warning(
                    "Action blocked by contract",
                    action=action_type.value,
                    reason=validation.reason,
                )
                return False
        
        try:
            message = json.dumps({
                "type": message_type,
                "data": data,
                "timestamp": datetime.utcnow().isoformat()
            })
            await self._ws.send(message)
            return True
            
        except Exception as e:
            logger.error("Error sending message", error=str(e))
            return False
    
    def _map_message_to_action(self, message_type: str) -> UIActionType | None:
        """Map outgoing message type to action type for validation."""
        mapping = {
            "command": {
                "start": UIActionType.START_TASK,
                "pause": UIActionType.PAUSE_TASK,
                "resume": UIActionType.RESUME_TASK,
                "stop": UIActionType.STOP_TASK,
            },
            "chat": UIActionType.SEND_CHAT,
            "hitl_response": UIActionType.HITL_RESPOND,
        }
        return mapping.get(message_type)
    
    # Convenience methods
    async def send_command(self, command: str, goal: str | None = None) -> bool:
        """Send command (start, pause, resume, stop)."""
        data = {"command": command}
        if goal:
            data["goal"] = goal
        return await self.send("command", data)
    
    async def send_chat(self, content: str) -> bool:
        """Send chat message."""
        return await self.send("chat", {"content": content, "message": content})
    
    async def send_hitl_response(
        self,
        request_id: str,
        action: str,
        data: dict[str, Any] | None = None
    ) -> bool:
        """Send HITL response."""
        self.update_context({"hitl_active": False, "hitl_action": action})
        return await self.send("hitl_response", {
            "request_id": request_id,
            "action": action,
            "data": data or {}
        })


# Singleton for session
_managers: dict[str, WebSocketManager] = {}


def get_ws_manager(session_id: str) -> WebSocketManager:
    """Get or create WebSocket manager for session."""
    if session_id not in _managers:
        _managers[session_id] = WebSocketManager(session_id)
    return _managers[session_id]


def cleanup_ws_manager(session_id: str) -> None:
    """Cleanup WebSocket manager for session."""
    if session_id in _managers:
        del _managers[session_id]
```
```

---

## گام ۲: WebSocket Handlers

*(ادامه از فاز قبلی - بدون تغییر عمده)*

### پرامپت Codex

```
Create WebSocket handlers for ARIA UI in src/aria/ui/websocket/handlers.py:

Reference: Docs/Persian/ui-design.md sections 3 and 6

These handlers process incoming WebSocket messages and update UI state.
UI is a MIRROR of backend state - it reflects, not dictates.

```python
"""
WebSocket message handlers for ARIA UI.

Each handler processes a specific message type and updates the UI state.
IMPORTANT: UI state is a MIRROR of backend state. UI reflects, not dictates.

Message Types:
- screenshot: Update live browser view
- execution: Add to activity log
- observation: Update current page info
- plan: Update step panel
- hitl_request: Show HITL panel
- status: Update header status
- chat: Add assistant message
- error: Show error notification
- why_not: Show Why NOT? explanation
"""

from datetime import datetime
from typing import Any
import base64

import streamlit as st

from aria.ui.websocket.manager import WSMessage, WSMessageType
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class UIStateKeys:
    """
    Streamlit session state keys.
    
    Note: These are MIRRORS of backend state.
    The backend is the source of truth.
    """
    # Mirror of backend state (read-only conceptually)
    SCREENSHOT = "live_screenshot"
    SCREENSHOT_URL = "live_screenshot_url"
    ACTIVITY_LOG = "activity_log"
    CURRENT_STEP = "current_step"
    TOTAL_STEPS = "total_steps"
    AGENT_STATUS = "agent_status"
    HITL_REQUEST = "hitl_request"
    CHAT_MESSAGES = "chat_messages"
    CURRENT_URL = "current_url"
    BLOCKERS = "blockers"
    ERROR_MESSAGE = "error_message"
    
    # 🆕 Why NOT? state
    WHY_NOT_RESPONSE = "why_not_response"
    
    # UI-local state (UI owns these)
    THEME = "ui_theme"
    LANGUAGE = "ui_language"
    COLLAPSED_PANELS = "collapsed_panels"


def init_ui_state() -> None:
    """Initialize UI state with defaults."""
    # Backend-mirrored state (defaults until backend sends)
    mirror_defaults = {
        UIStateKeys.SCREENSHOT: None,
        UIStateKeys.SCREENSHOT_URL: "",
        UIStateKeys.ACTIVITY_LOG: [],
        UIStateKeys.CURRENT_STEP: 0,
        UIStateKeys.TOTAL_STEPS: 0,
        UIStateKeys.AGENT_STATUS: "idle",
        UIStateKeys.HITL_REQUEST: None,
        UIStateKeys.CHAT_MESSAGES: [],
        UIStateKeys.CURRENT_URL: "",
        UIStateKeys.BLOCKERS: [],
        UIStateKeys.ERROR_MESSAGE: None,
        UIStateKeys.WHY_NOT_RESPONSE: None,
    }
    
    # UI-local state (UI owns these)
    local_defaults = {
        UIStateKeys.THEME: "light",
        UIStateKeys.LANGUAGE: "fa",
        UIStateKeys.COLLAPSED_PANELS: set(),
    }
    
    for key, default in {**mirror_defaults, **local_defaults}.items():
        if key not in st.session_state:
            st.session_state[key] = default


async def handle_screenshot(message: WSMessage) -> None:
    """Handle screenshot message - MIRROR update."""
    data = message.data
    
    try:
        image_data = base64.b64decode(data["base64"])
        st.session_state[UIStateKeys.SCREENSHOT] = image_data
        st.session_state[UIStateKeys.SCREENSHOT_URL] = data.get("url", "")
        logger.debug("Screenshot updated", url=data.get("url"))
    except Exception as e:
        logger.error("Error handling screenshot", error=str(e))


async def handle_execution(message: WSMessage) -> None:
    """Handle execution event - MIRROR update."""
    data = message.data
    
    entry = {
        "timestamp": message.timestamp.strftime("%H:%M:%S"),
        "capability": data.get("capability", "unknown"),
        "success": data.get("success", False),
        "error": data.get("error"),
        "duration_ms": data.get("duration_ms", 0),
        "icon": "✓" if data.get("success") else "✗",
    }
    
    log = st.session_state.get(UIStateKeys.ACTIVITY_LOG, [])
    log.append(entry)
    st.session_state[UIStateKeys.ACTIVITY_LOG] = log[-100:]
    
    logger.debug("Execution logged", capability=entry["capability"], success=entry["success"])


async def handle_observation(message: WSMessage) -> None:
    """Handle observation event - MIRROR update."""
    data = message.data
    
    st.session_state[UIStateKeys.CURRENT_URL] = data.get("current_url", "")
    st.session_state[UIStateKeys.BLOCKERS] = data.get("blockers", [])
    
    logger.debug("Observation updated", url=data.get("current_url"))


async def handle_plan(message: WSMessage) -> None:
    """Handle plan event - MIRROR update."""
    data = message.data
    
    st.session_state[UIStateKeys.CURRENT_STEP] = data.get("current_step_index", 0) + 1
    st.session_state[UIStateKeys.TOTAL_STEPS] = data.get("total_steps", 0)
    
    if "steps" in data:
        st.session_state["plan_steps"] = data["steps"]
    
    logger.debug(
        "Plan updated",
        step=st.session_state[UIStateKeys.CURRENT_STEP],
        total=st.session_state[UIStateKeys.TOTAL_STEPS]
    )


async def handle_hitl_request(message: WSMessage) -> None:
    """Handle HITL request - MIRROR update."""
    data = message.data
    
    st.session_state[UIStateKeys.HITL_REQUEST] = {
        "request_id": data.get("request_id"),
        "type": data.get("request_type"),
        "message": data.get("message", "Agent needs your help"),
        "options": data.get("options", ["done", "skip", "abort"]),
        "timeout": data.get("timeout_seconds", 300),
        "received_at": datetime.utcnow(),
    }
    
    st.session_state[UIStateKeys.AGENT_STATUS] = "waiting_human"
    
    logger.info("HITL request received", type=data.get("request_type"))


async def handle_status(message: WSMessage) -> None:
    """Handle status update - MIRROR update."""
    data = message.data
    
    st.session_state[UIStateKeys.AGENT_STATUS] = data.get("status", "idle")
    
    if "step" in data:
        st.session_state[UIStateKeys.CURRENT_STEP] = data["step"]
    if "total_steps" in data:
        st.session_state[UIStateKeys.TOTAL_STEPS] = data["total_steps"]
    
    logger.debug("Status updated", status=data.get("status"))


async def handle_chat(message: WSMessage) -> None:
    """Handle chat message - MIRROR update."""
    data = message.data
    
    chat_entry = {
        "role": data.get("role", "assistant"),
        "content": data.get("content", ""),
        "timestamp": message.timestamp.strftime("%H:%M:%S"),
    }
    
    messages = st.session_state.get(UIStateKeys.CHAT_MESSAGES, [])
    messages.append(chat_entry)
    st.session_state[UIStateKeys.CHAT_MESSAGES] = messages[-50:]
    
    logger.debug("Chat message received")


async def handle_error(message: WSMessage) -> None:
    """Handle error message - MIRROR update."""
    data = message.data
    
    st.session_state[UIStateKeys.ERROR_MESSAGE] = {
        "code": data.get("code", "UNKNOWN"),
        "message": data.get("message", "An error occurred"),
        "recoverable": data.get("recoverable", False),
        "timestamp": message.timestamp,
    }
    
    if not data.get("recoverable"):
        st.session_state[UIStateKeys.AGENT_STATUS] = "error"
    
    logger.error("Error received", code=data.get("code"), message=data.get("message"))


async def handle_why_not(message: WSMessage) -> None:
    """Handle Why NOT? response - MIRROR update."""
    data = message.data
    
    st.session_state[UIStateKeys.WHY_NOT_RESPONSE] = {
        "action": data.get("action"),
        "summary": data.get("summary"),
        "reasons": data.get("reasons", []),
        "suggestions": data.get("suggestions", []),
        "timestamp": message.timestamp,
    }
    
    logger.info("Why NOT? response received", action=data.get("action"))


# Handler registry
HANDLERS = {
    WSMessageType.SCREENSHOT: handle_screenshot,
    WSMessageType.EXECUTION: handle_execution,
    WSMessageType.OBSERVATION: handle_observation,
    WSMessageType.PLAN: handle_plan,
    WSMessageType.HITL_REQUEST: handle_hitl_request,
    WSMessageType.STATUS: handle_status,
    WSMessageType.CHAT: handle_chat,
    WSMessageType.ERROR: handle_error,
    WSMessageType.WHY_NOT: handle_why_not,
}


def register_all_handlers(ws_manager) -> None:
    """Register all handlers with WebSocket manager."""
    for message_type, handler in HANDLERS.items():
        ws_manager.on(message_type, handler)
```
```

---

## 🆕 بخش جدید: ARIA UI Wireframe v2 (Interactive, Professional)

### اصول طراحی UI کلاس جهانی

> **هدف:** UI ما باید هم‌سطح Datadog، Sentry، Linear، GitHub Actions باشد — نه consumer apps.

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    ARIA UI Design Principles                             │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  1️⃣ CALMNESS (آرامش)                                                     │
│     ┌─────────────────────────────────────────────────────────────────┐ │
│     │ ❌ BAD: Animation بی‌دلیل، رنگ‌های flashy، notifications زیاد   │ │
│     │ ✅ GOOD: حرکت با هدف، رنگ‌های محافظه‌کار، notification مهم     │ │
│     │                                                                   │ │
│     │ قاعده: اگر کاربر نگاه نمی‌کرد، چیزی از دست نمی‌داد؟             │ │
│     │ → اگر آره، آن element لازم نیست                                  │ │
│     └─────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  2️⃣ PREDICTABILITY (پیش‌بینی‌پذیری)                                      │
│     ┌─────────────────────────────────────────────────────────────────┐ │
│     │ ❌ BAD: دکمه‌ای که هربار جای متفاوتی است                         │ │
│     │ ✅ GOOD: Layout ثابت، behavior یکسان، transitions قابل پیش‌بینی  │ │
│     │                                                                   │ │
│     │ قاعده: کاربر باید بتواند بدون نگاه کردن action بزند              │ │
│     └─────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  3️⃣ SAFETY VISIBILITY (دید امنیت)                                       │
│     ┌─────────────────────────────────────────────────────────────────┐ │
│     │ ❌ BAD: Trust level پنهان، safety warnings در footer             │ │
│     │ ✅ GOOD: Trust indicator همیشه visible، warnings برجسته         │ │
│     │                                                                   │ │
│     │ قاعده: کاربر همیشه بداند agent چقدر confident است               │ │
│     └─────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  4️⃣ PROGRESSIVE DISCLOSURE (افشای تدریجی)                               │
│     ┌─────────────────────────────────────────────────────────────────┐ │
│     │ ❌ BAD: همه اطلاعات یکجا، UI شلوغ                                │ │
│     │ ✅ GOOD: اطلاعات اصلی visible، جزئیات در expand                  │ │
│     │                                                                   │ │
│     │ سطوح:                                                             │ │
│     │ • L1: وضعیت فعلی (running/stopped)                               │ │
│     │ • L2: مرحله فعلی و پیشرفت                                        │ │
│     │ • L3: جزئیات execution (در panel جدا)                           │ │
│     │ • L4: Raw logs (برای developers)                                 │ │
│     └─────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
```

### ساختار Wireframe

```
┌─────────────────────────────────────────────────────────────────────────┐
│ ┌───────────────────────────────────────────────────────────────────┐   │
│ │ HEADER: Status Bar                                      [Trust: H] │   │
│ │ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐  │   │
│ │ │ 🟢 Running  │ │ Step 3/7   │ │ Job: Apply  │ │ ⏱️ 45s      │  │   │
│ │ └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘  │   │
│ └───────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│ ┌─────────────────────────────────┐ ┌─────────────────────────────────┐│
│ │ MAIN PANEL (60%)                │ │ SIDE PANEL (40%)               ││
│ │                                  │ │                                 ││
│ │ ┌──────────────────────────────┐│ │ ┌─────────────────────────────┐││
│ │ │ 📺 SCREENSHOT                ││ │ │ 📋 PLAN STEPS               │││
│ │ │                              ││ │ │ ✓ Step 1: Navigate         │││
│ │ │ [Live view of agent action]  ││ │ │ ✓ Step 2: Find form        │││
│ │ │                              ││ │ │ ▶ Step 3: Fill name        │││
│ │ │                              ││ │ │ ○ Step 4: Fill email       │││
│ │ │                              ││ │ │ ○ Step 5: Upload resume    │││
│ │ └──────────────────────────────┘│ │ └─────────────────────────────┘││
│ │                                  │ │                                 ││
│ │ ┌──────────────────────────────┐│ │ ┌─────────────────────────────┐││
│ │ │ 💬 ACTIVITY LOG              ││ │ │ 🔍 WHY NOT? (if applicable) │││
│ │ │ 12:34:56 Clicked "Apply Now" ││ │ │                             │││
│ │ │ 12:34:58 Analyzing form...   ││ │ │ Action: click submit        │││
│ │ │ 12:35:01 Typing in name field││ │ │ Blocked: Trust LOW          │││
│ │ └──────────────────────────────┘│ │ └─────────────────────────────┘││
│ └─────────────────────────────────┘ └─────────────────────────────────┘│
│                                                                          │
│ ┌───────────────────────────────────────────────────────────────────┐   │
│ │ FOOTER: Action Bar                                                 │   │
│ │ ┌─────────┐ ┌─────────┐ ┌─────────┐         ┌─────────────────┐  │   │
│ │ │ ⏸ Pause │ │ ⏹ Stop  │ │ 💬 Chat │         │ ⌨️ Ctrl+Space   │  │   │
│ │ └─────────┘ └─────────┘ └─────────┘         └─────────────────┘  │   │
│ └───────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
```

### HITL Request Panel (Modal)

```
┌─────────────────────────────────────────────────────────────────────────┐
│                                                                          │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │ ⚠️ HUMAN INPUT REQUIRED                                            │  │
│  │                                                                     │  │
│  │ Agent needs your help with:                                        │  │
│  │ ┌─────────────────────────────────────────────────────────────────┐│  │
│  │ │ "Please solve the CAPTCHA shown on screen"                      ││  │
│  │ └─────────────────────────────────────────────────────────────────┘│  │
│  │                                                                     │  │
│  │ [Screenshot of CAPTCHA area]                                       │  │
│  │                                                                     │  │
│  │ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐              │  │
│  │ │ ✓ Done   │ │ ⏭ Skip   │ │ 🔄 Retry │ │ ✕ Abort  │              │  │
│  │ └──────────┘ └──────────┘ └──────────┘ └──────────┘              │  │
│  │                                                                     │  │
│  │ ⏱️ Timeout in: 4:32                                                │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 🆕 بخش جدید: UX Anti-patterns for Agentic Systems

### چیزهایی که هرگز نباید در UI باشند

> **این لیست قفل شده است.** اگر کسی بخواهد این‌ها را اضافه کند، باید توجیه قوی داشته باشد.

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    UX Anti-patterns (FORBIDDEN)                          │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  1️⃣ AUTO-CONFIRM DESTRUCTIVE ACTIONS                                    │
│     ┌─────────────────────────────────────────────────────────────────┐ │
│     │ ❌ NEVER: "Agent will submit in 5 seconds... [Cancel]"          │ │
│     │ ✅ ALWAYS: "Agent wants to submit. [Confirm] [Cancel]"          │ │
│     │                                                                   │ │
│     │ چرا: کاربر ممکن است نگاه نکند و action انجام شود                │ │
│     └─────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  2️⃣ HIDDEN CONTROLS                                                      │
│     ┌─────────────────────────────────────────────────────────────────┐ │
│     │ ❌ NEVER: "Pause" در menu                                        │ │
│     │ ✅ ALWAYS: "Pause" در action bar اصلی                           │ │
│     │                                                                   │ │
│     │ چرا: در emergency، کاربر باید بتواند فوری متوقف کند            │ │
│     └─────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  3️⃣ CONFIDENCE THEATER                                                   │
│     ┌─────────────────────────────────────────────────────────────────┐ │
│     │ ❌ NEVER: "Agent is 99% confident!" (بدون معنی)                  │ │
│     │ ✅ ALWAYS: "Trust: HIGH (based on 15 successful similar tasks)" │ │
│     │                                                                   │ │
│     │ چرا: اعداد بدون context گمراه‌کننده هستند                       │ │
│     └─────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  4️⃣ FAKE PROGRESS                                                        │
│     ┌─────────────────────────────────────────────────────────────────┐ │
│     │ ❌ NEVER: Progress bar که smooth حرکت می‌کند (fake)             │ │
│     │ ✅ ALWAYS: Progress واقعی (step 3/7) یا spinner صادقانه         │ │
│     │                                                                   │ │
│     │ چرا: کاربر نباید احساس کند سیستم زودتر تمام می‌شود              │ │
│     └─────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  5️⃣ NOTIFICATION SPAM                                                    │
│     ┌─────────────────────────────────────────────────────────────────┐ │
│     │ ❌ NEVER: Toast برای هر action ("Clicked button!")              │ │
│     │ ✅ ALWAYS: فقط برای state changes مهم یا errors                 │ │
│     │                                                                   │ │
│     │ چرا: notification fatigue باعث می‌شود کاربر مهم را نادیده بگیرد │ │
│     └─────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  6️⃣ ANTHROPOMORPHIZATION                                                 │
│     ┌─────────────────────────────────────────────────────────────────┐ │
│     │ ❌ NEVER: "I'm thinking..." "I feel confident" "I want to..."   │ │
│     │ ✅ ALWAYS: "Processing..." "Confidence: HIGH" "Next action: ..."│ │
│     │                                                                   │ │
│     │ چرا: agent انسان نیست و نباید وانمود کند                        │ │
│     └─────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  7️⃣ HIDDEN FAILURES                                                      │
│     ┌─────────────────────────────────────────────────────────────────┐ │
│     │ ❌ NEVER: Retry در پس‌زمینه بدون اطلاع کاربر                     │ │
│     │ ✅ ALWAYS: "Action failed. Retrying (2/3)..." visible           │ │
│     │                                                                   │ │
│     │ چرا: کاربر باید بداند چه اتفاقی می‌افتد                         │ │
│     └─────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  8️⃣ MAGIC MODE                                                           │
│     ┌─────────────────────────────────────────────────────────────────┐ │
│     │ ❌ NEVER: "Auto mode" که همه چیز را خودکار انجام می‌دهد         │ │
│     │ ✅ ALWAYS: کنترل granular با default های معقول                  │ │
│     │                                                                   │ │
│     │ چرا: autonomy بدون کنترل خطرناک است                             │ │
│     └─────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  9️⃣ OPTIMISTIC UI FOR CRITICAL ACTIONS                                   │
│     ┌─────────────────────────────────────────────────────────────────┐ │
│     │ ❌ NEVER: نشان دادن "Submitted!" قبل از confirmation واقعی      │ │
│     │ ✅ ALWAYS: "Submitting..." → "Submitted ✓" بعد از success واقعی │ │
│     │                                                                   │ │
│     │ چرا: کاربر نباید فکر کند کار انجام شده در حالی که نشده          │ │
│     └─────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  🔟 DARK PATTERNS                                                         │
│     ┌─────────────────────────────────────────────────────────────────┐ │
│     │ ❌ NEVER: Default بر روی انتخاب ناامن                            │ │
│     │ ❌ NEVER: پنهان کردن دکمه cancel/stop                            │ │
│     │ ❌ NEVER: Confirm-shaming ("Are you sure you want to stop?")    │ │
│     │                                                                   │ │
│     │ چرا: اعتماد کاربر مهم‌تر از metrics است                         │ │
│     └─────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
```

### چک‌لیست قبل از هر تغییر UI

```yaml
# قبل از merge هر PR که UI را تغییر می‌دهد:
ui_review_checklist:
  safety:
    - [ ] آیا دکمه Stop همیشه visible است؟
    - [ ] آیا action های destructive confirmation دارند؟
    - [ ] آیا Trust level نمایش داده می‌شود؟
  
  honesty:
    - [ ] آیا progress واقعی است (نه fake)؟
    - [ ] آیا error ها به کاربر نشان داده می‌شوند؟
    - [ ] آیا retry ها visible هستند؟
  
  calmness:
    - [ ] آیا notification های غیرضروری حذف شده‌اند؟
    - [ ] آیا animation ها با هدف هستند؟
    - [ ] آیا رنگ‌ها محافظه‌کار هستند؟
  
  predictability:
    - [ ] آیا layout ثابت است؟
    - [ ] آیا behavior یکسان است؟
    - [ ] آیا shortcuts document شده‌اند؟
```

---

## 🆕 بخش جدید: User Onboarding & First-Run Experience

### 🎯 هدف این بخش

اولین تجربه کاربر با ARIA تعیین‌کننده اعتماد و ادامه استفاده است. یک Onboarding خوب باید:
- **فوری ارزش** نشان دهد
- **گیج‌کننده نباشد**
- **قابل Skip** باشد
- بر **action** متمرکز باشد

### اصول طراحی Onboarding

```
┌─────────────────────────────────────────────────────────────────────────┐
│              User Onboarding Principles                                  │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  1️⃣ RELEVANT (مرتبط)                                                    │
│     فقط چیزهایی نشان بده که الان لازم است                               │
│     ✅ "Create your profile to start applying"                          │
│     ❌ "Here are 20 features you might use someday"                     │
│                                                                           │
│  2️⃣ NON-DISTRACTING (بدون حواس‌پرتی)                                    │
│     یک چیز در هر لحظه                                                    │
│     ✅ یک modal با یک action                                             │
│     ❌ چند tooltip همزمان                                                │
│                                                                           │
│  3️⃣ OPTIONAL (اختیاری)                                                  │
│     کاربر باید بتواند skip کند                                          │
│     ✅ "Skip for now" همیشه visible                                      │
│     ❌ Force کاربر به کامل کردن onboarding                               │
│                                                                           │
│  4️⃣ BENEFIT-FOCUSED (متمرکز بر فایده)                                   │
│     چرا این کار را انجام بده، نه چگونه                                   │
│     ✅ "Add skills to get better job matches"                           │
│     ❌ "Click here, then there, then fill this form"                    │
│                                                                           │
│  5️⃣ COHERENT (منسجم)                                                    │
│     با بقیه UI هماهنگ باشد                                               │
│     ✅ استفاده از همان design system                                     │
│     ❌ UI متفاوت فقط برای onboarding                                     │
│                                                                           │
└─────────────────────────────────────────────────────────────────────────┘
```

### First-Run Experience Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│              ARIA First-Run Flow                                         │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  STEP 1: WELCOME (5 seconds)                                             │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │                                                                     │  │
│  │           Welcome to ARIA                                          │  │
│  │                                                                     │  │
│  │   Your AI assistant for job applications.                          │  │
│  │   ARIA helps you apply smarter, not harder.                        │  │
│  │                                                                     │  │
│  │                    [Get Started]   [Skip Tour]                     │  │
│  │                                                                     │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                                                           │
│  STEP 2: PROFILE SETUP (optional, 2 min)                                 │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │                                                                     │  │
│  │   Let's set up your profile                                        │  │
│  │                                                                     │  │
│  │   ARIA uses your profile to:                                       │  │
│  │   ✓ Match you with relevant jobs                                   │  │
│  │   ✓ Auto-fill applications                                         │  │
│  │   ✓ Write personalized cover letters                               │  │
│  │                                                                     │  │
│  │   ○ Upload Resume (PDF)                                            │  │
│  │   ○ Import from LinkedIn                                           │  │
│  │   ○ Fill manually                                                  │  │
│  │                                                                     │  │
│  │                    [Continue]   [Skip for now]                     │  │
│  │                                                                     │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                                                           │
│  STEP 3: FIRST ACTION (immediate value)                                  │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │                                                                     │  │
│  │   Try your first job match                                         │  │
│  │                                                                     │  │
│  │   Paste a job URL to see how ARIA analyzes it:                     │  │
│  │                                                                     │  │
│  │   ┌─────────────────────────────────────────────────────────────┐ │  │
│  │   │ https://linkedin.com/jobs/...                                │ │  │
│  │   └─────────────────────────────────────────────────────────────┘ │  │
│  │                                                                     │  │
│  │                    [Analyze Job]                                   │  │
│  │                                                                     │  │
│  │   Or explore the dashboard                                         │  │
│  │                                                                     │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                                                           │
│  STEP 4: SAFETY INTRODUCTION (critical, 30 seconds)                      │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │                                                                     │  │
│  │   🛡️ You're always in control                                       │  │
│  │                                                                     │  │
│  │   ARIA will ALWAYS ask before:                                     │  │
│  │   • Submitting an application                                      │  │
│  │   • Sending any message                                            │  │
│  │   • Making changes on websites                                     │  │
│  │                                                                     │  │
│  │   Look for this icon: [⏸️ PAUSE] to stop anytime.                  │  │
│  │                                                                     │  │
│  │                    [I understand]                                  │  │
│  │                                                                     │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                                                           │
└─────────────────────────────────────────────────────────────────────────┘
```

### گام ۱۰: Onboarding State Management

```
Create Onboarding Manager in src/aria/ui/onboarding/manager.py:

```python
# src/aria/ui/onboarding/__init__.py
"""
User Onboarding for ARIA.

Components:
- OnboardingManager: Track onboarding progress
- OnboardingStep: Individual step handling
- FirstRunDetector: Detect new users
"""

from .manager import (
    OnboardingManager,
    OnboardingStep,
    OnboardingState,
    get_onboarding_manager,
)
from .steps import ONBOARDING_STEPS

__all__ = [
    "OnboardingManager",
    "OnboardingStep",
    "OnboardingState",
    "get_onboarding_manager",
    "ONBOARDING_STEPS",
]
```

```python
# src/aria/ui/onboarding/manager.py
"""
Onboarding Manager for ARIA.

Tracks user's onboarding progress and provides contextual help.
"""

from enum import Enum
from datetime import datetime
from typing import Any, Callable
from pydantic import BaseModel, Field
from uuid import uuid4
import json
from pathlib import Path

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class OnboardingStepId(str, Enum):
    """Onboarding step identifiers."""
    WELCOME = "welcome"
    PROFILE_SETUP = "profile_setup"
    FIRST_ACTION = "first_action"
    SAFETY_INTRO = "safety_intro"
    DASHBOARD_TOUR = "dashboard_tour"
    COMPLETE = "complete"


class StepStatus(str, Enum):
    """Status of an onboarding step."""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    SKIPPED = "skipped"


class OnboardingStep(BaseModel):
    """Definition of an onboarding step."""
    step_id: OnboardingStepId
    title: str
    description: str
    
    # Display
    is_required: bool = False
    estimated_time_seconds: int = 30
    
    # Order
    order: int = 0
    depends_on: list[OnboardingStepId] = Field(default_factory=list)
    
    # Content
    content_type: str = "modal"  # modal, tooltip, fullscreen
    content_data: dict[str, Any] = Field(default_factory=dict)
    
    # Actions
    primary_action: str = "Continue"
    secondary_action: str | None = "Skip for now"


class StepProgress(BaseModel):
    """Progress for a single step."""
    step_id: OnboardingStepId
    status: StepStatus = StepStatus.NOT_STARTED
    
    started_at: datetime | None = None
    completed_at: datetime | None = None
    
    # For steps with sub-tasks
    sub_tasks_completed: list[str] = Field(default_factory=list)
    
    # User interaction
    user_action: str | None = None  # "completed", "skipped"


class OnboardingState(BaseModel):
    """Full onboarding state for a user."""
    user_id: str
    
    # Overall progress
    is_completed: bool = False
    is_dismissed: bool = False  # User chose to skip all
    
    # Step progress
    current_step: OnboardingStepId = OnboardingStepId.WELCOME
    steps: dict[OnboardingStepId, StepProgress] = Field(default_factory=dict)
    
    # Timestamps
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    last_seen_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Metrics
    total_time_seconds: int = 0
    steps_completed: int = 0
    steps_skipped: int = 0


class OnboardingManager:
    """
    Manages user onboarding flow.
    
    Features:
    - Track progress across sessions
    - Provide contextual help
    - Support skip/resume
    """
    
    def __init__(self, storage_path: str = "data/onboarding"):
        self._storage_path = Path(storage_path)
        self._storage_path.mkdir(parents=True, exist_ok=True)
        
        self._states: dict[str, OnboardingState] = {}
        self._step_definitions: dict[OnboardingStepId, OnboardingStep] = {}
        self._step_handlers: dict[OnboardingStepId, Callable] = {}
    
    def register_step(self, step: OnboardingStep) -> None:
        """Register an onboarding step."""
        self._step_definitions[step.step_id] = step
    
    def register_step_handler(
        self,
        step_id: OnboardingStepId,
        handler: Callable[[str], bool]
    ) -> None:
        """Register a handler for step completion validation."""
        self._step_handlers[step_id] = handler
    
    def is_first_run(self, user_id: str) -> bool:
        """Check if this is user's first run."""
        state = self._load_state(user_id)
        if state is None:
            return True
        return not state.is_completed and not state.is_dismissed
    
    def get_current_step(self, user_id: str) -> OnboardingStep | None:
        """Get the current onboarding step for user."""
        state = self._get_or_create_state(user_id)
        
        if state.is_completed or state.is_dismissed:
            return None
        
        return self._step_definitions.get(state.current_step)
    
    def start_step(self, user_id: str, step_id: OnboardingStepId) -> bool:
        """Start an onboarding step."""
        state = self._get_or_create_state(user_id)
        
        if step_id not in state.steps:
            state.steps[step_id] = StepProgress(step_id=step_id)
        
        progress = state.steps[step_id]
        progress.status = StepStatus.IN_PROGRESS
        progress.started_at = datetime.utcnow()
        
        state.current_step = step_id
        state.last_seen_at = datetime.utcnow()
        
        self._save_state(user_id, state)
        
        logger.info(f"User {user_id} started onboarding step: {step_id}")
        return True
    
    def complete_step(
        self,
        user_id: str,
        step_id: OnboardingStepId,
        skipped: bool = False
    ) -> OnboardingStepId | None:
        """
        Complete an onboarding step and return next step.
        
        Returns None if onboarding is complete.
        """
        state = self._get_or_create_state(user_id)
        
        if step_id not in state.steps:
            state.steps[step_id] = StepProgress(step_id=step_id)
        
        progress = state.steps[step_id]
        progress.status = StepStatus.SKIPPED if skipped else StepStatus.COMPLETED
        progress.completed_at = datetime.utcnow()
        progress.user_action = "skipped" if skipped else "completed"
        
        # Update metrics
        if skipped:
            state.steps_skipped += 1
        else:
            state.steps_completed += 1
        
        if progress.started_at:
            elapsed = (progress.completed_at - progress.started_at).seconds
            state.total_time_seconds += elapsed
        
        # Find next step
        next_step = self._find_next_step(state)
        
        if next_step:
            state.current_step = next_step
        else:
            state.is_completed = True
            state.completed_at = datetime.utcnow()
            state.current_step = OnboardingStepId.COMPLETE
        
        self._save_state(user_id, state)
        
        logger.info(
            f"User {user_id} {'skipped' if skipped else 'completed'} "
            f"step: {step_id}, next: {next_step}"
        )
        
        return next_step
    
    def dismiss_onboarding(self, user_id: str) -> None:
        """User chose to skip all onboarding."""
        state = self._get_or_create_state(user_id)
        state.is_dismissed = True
        state.completed_at = datetime.utcnow()
        self._save_state(user_id, state)
        
        logger.info(f"User {user_id} dismissed onboarding")
    
    def get_progress(self, user_id: str) -> dict[str, Any]:
        """Get onboarding progress for UI display."""
        state = self._get_or_create_state(user_id)
        
        total_steps = len(self._step_definitions)
        completed_steps = state.steps_completed + state.steps_skipped
        
        return {
            "is_completed": state.is_completed,
            "is_dismissed": state.is_dismissed,
            "current_step": state.current_step.value,
            "progress_percent": round(completed_steps / max(total_steps, 1) * 100),
            "steps_completed": state.steps_completed,
            "steps_skipped": state.steps_skipped,
            "total_steps": total_steps,
            "time_spent_seconds": state.total_time_seconds,
        }
    
    def _find_next_step(self, state: OnboardingState) -> OnboardingStepId | None:
        """Find the next step based on dependencies and progress."""
        # Get steps in order
        ordered_steps = sorted(
            self._step_definitions.values(),
            key=lambda s: s.order
        )
        
        for step in ordered_steps:
            step_progress = state.steps.get(step.step_id)
            
            # Skip already completed/skipped
            if step_progress and step_progress.status in [
                StepStatus.COMPLETED,
                StepStatus.SKIPPED
            ]:
                continue
            
            # Check dependencies
            deps_met = all(
                state.steps.get(dep, StepProgress(step_id=dep)).status
                in [StepStatus.COMPLETED, StepStatus.SKIPPED]
                for dep in step.depends_on
            )
            
            if deps_met:
                return step.step_id
        
        return None
    
    def _get_or_create_state(self, user_id: str) -> OnboardingState:
        """Get or create onboarding state for user."""
        if user_id in self._states:
            return self._states[user_id]
        
        state = self._load_state(user_id)
        if state is None:
            state = OnboardingState(user_id=user_id)
        
        self._states[user_id] = state
        return state
    
    def _load_state(self, user_id: str) -> OnboardingState | None:
        """Load state from storage."""
        path = self._storage_path / f"{user_id}.json"
        if not path.exists():
            return None
        
        try:
            with open(path) as f:
                data = json.load(f)
            return OnboardingState(**data)
        except Exception as e:
            logger.error(f"Failed to load onboarding state: {e}")
            return None
    
    def _save_state(self, user_id: str, state: OnboardingState) -> None:
        """Save state to storage."""
        path = self._storage_path / f"{user_id}.json"
        
        with open(path, "w") as f:
            json.dump(state.model_dump(mode="json"), f, indent=2, default=str)


_manager: OnboardingManager | None = None


def get_onboarding_manager() -> OnboardingManager:
    global _manager
    if _manager is None:
        _manager = OnboardingManager()
        # Register default steps
        from .steps import ONBOARDING_STEPS
        for step in ONBOARDING_STEPS:
            _manager.register_step(step)
    return _manager
```

### گام ۱۱: Onboarding Steps Definition

```
Create step definitions in src/aria/ui/onboarding/steps.py:

```python
# src/aria/ui/onboarding/steps.py
"""
Onboarding step definitions for ARIA.
"""

from .manager import OnboardingStep, OnboardingStepId


ONBOARDING_STEPS = [
    OnboardingStep(
        step_id=OnboardingStepId.WELCOME,
        title="Welcome to ARIA",
        description="Your AI assistant for job applications",
        order=1,
        estimated_time_seconds=10,
        content_type="fullscreen",
        content_data={
            "headline": "Welcome to ARIA",
            "subheadline": "Your AI assistant for job applications.",
            "benefits": [
                "Apply to jobs 10x faster",
                "Get matched with relevant positions",
                "Never miss a deadline",
            ],
            "cta": "Get Started",
            "skip_cta": "Skip Tour",
        },
    ),
    OnboardingStep(
        step_id=OnboardingStepId.PROFILE_SETUP,
        title="Set up your profile",
        description="Help ARIA understand your skills and preferences",
        order=2,
        estimated_time_seconds=120,
        depends_on=[OnboardingStepId.WELCOME],
        content_type="modal",
        content_data={
            "headline": "Let's set up your profile",
            "explanation": "ARIA uses your profile to match you with relevant jobs and auto-fill applications.",
            "options": [
                {
                    "id": "resume",
                    "label": "Upload Resume (PDF)",
                    "icon": "📄",
                    "action": "upload_resume",
                },
                {
                    "id": "linkedin",
                    "label": "Import from LinkedIn",
                    "icon": "💼",
                    "action": "import_linkedin",
                },
                {
                    "id": "manual",
                    "label": "Fill manually",
                    "icon": "✏️",
                    "action": "manual_entry",
                },
            ],
        },
        primary_action="Continue",
        secondary_action="Skip for now",
    ),
    OnboardingStep(
        step_id=OnboardingStepId.FIRST_ACTION,
        title="Try your first job match",
        description="See how ARIA analyzes job postings",
        order=3,
        estimated_time_seconds=60,
        depends_on=[OnboardingStepId.WELCOME],  # Profile is optional
        content_type="modal",
        content_data={
            "headline": "Try your first job match",
            "explanation": "Paste a job URL to see how ARIA analyzes it:",
            "input_placeholder": "https://linkedin.com/jobs/...",
            "action": "analyze_job",
            "example_urls": [
                "linkedin.com/jobs/...",
                "indeed.com/viewjob?...",
                "glassdoor.com/job-listing/...",
            ],
        },
        primary_action="Analyze Job",
        secondary_action="Explore Dashboard",
    ),
    OnboardingStep(
        step_id=OnboardingStepId.SAFETY_INTRO,
        title="You're always in control",
        description="Understand how ARIA keeps you safe",
        order=4,
        is_required=True,  # This one is required
        estimated_time_seconds=30,
        depends_on=[OnboardingStepId.WELCOME],
        content_type="modal",
        content_data={
            "headline": "🛡️ You're always in control",
            "safety_promises": [
                {
                    "icon": "✓",
                    "text": "ARIA will ALWAYS ask before submitting an application",
                },
                {
                    "icon": "✓",
                    "text": "ARIA will ALWAYS ask before sending any message",
                },
                {
                    "icon": "✓",
                    "text": "ARIA will ALWAYS ask before making changes on websites",
                },
            ],
            "pause_instruction": 'Look for this icon: [⏸️ PAUSE] to stop anytime.',
            "trust_explanation": "ARIA shows a Trust Level to indicate how confident it is about actions.",
        },
        primary_action="I understand",
        secondary_action=None,  # No skip for safety
    ),
    OnboardingStep(
        step_id=OnboardingStepId.DASHBOARD_TOUR,
        title="Quick Dashboard Tour",
        description="Learn the main features",
        order=5,
        estimated_time_seconds=45,
        depends_on=[OnboardingStepId.SAFETY_INTRO],
        content_type="tooltip_sequence",
        content_data={
            "tooltips": [
                {
                    "target": "#agent-status",
                    "title": "Agent Status",
                    "text": "See what ARIA is doing right now",
                    "position": "bottom",
                },
                {
                    "target": "#action-bar",
                    "title": "Controls",
                    "text": "Pause, Stop, or adjust ARIA anytime",
                    "position": "top",
                },
                {
                    "target": "#activity-log",
                    "title": "Activity Log",
                    "text": "Every action ARIA takes is logged here",
                    "position": "left",
                },
                {
                    "target": "#trust-level",
                    "title": "Trust Level",
                    "text": "Shows how confident ARIA is",
                    "position": "bottom",
                },
            ],
        },
        primary_action="Got it!",
        secondary_action="Skip Tour",
    ),
]
```

### گام ۱۲: Setup Wizard UI (راهنمای راه‌اندازی)

#### چرا این مهم است؟

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Setup Wizard UI                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ❌ بدون Setup Wizard:                                                     │
│     - کاربر نمی‌داند از کجا شروع کند                                       │
│     - Configuration پیچیده است                                            │
│     - First-run experience ضعیف                                            │
│                                                                             │
│  ✅ با Setup Wizard:                                                       │
│     - Step-by-step configuration                                           │
│     - Visual progress indicator                                             │
│     - Validation در هر step                                               │
│     - Skip option برای power users                                         │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### پرامپت Codex برای Setup Wizard UI

```
Create Setup Wizard UI components in src/aria/ui/react/components/SetupWizard.tsx:

Goal:
Step-by-step setup wizard for first-time users.

Requirements:
1. SetupWizard Component:
   - Steps: Welcome, Profile, Skills, Preferences, First Task
   - Progress indicator (1/5, 2/5, etc.)
   - Back/Next navigation
   - Skip option
   - Validation per step

2. Wizard Steps:
   - Welcome: Introduction to ARIA
   - Profile: Resume upload / LinkedIn import / Manual entry
   - Skills: Skill assessment / Auto-detect from resume
   - Preferences: Trust level, notification settings
   - First Task: Guided first job application

3. State Management:
   - Current step index
   - Step data (form values)
   - Validation errors
   - Completion status

4. Integration:
   - Calls OnboardingManager API
   - Saves progress
   - Can resume later if skipped

Context:
- React/TypeScript
- Uses existing OnboardingManager backend
- Responsive design
- RTL support

Code style:
- Functional components
- Hooks (useState, useEffect)
- TypeScript interfaces
- Error handling
```

```tsx
// src/aria/ui/react/components/SetupWizard.tsx
import React, { useState } from 'react';

interface WizardStep {
  id: string;
  title: string;
  component: React.ComponentType<WizardStepProps>;
  validation?: (data: any) => boolean;
}

interface WizardStepProps {
  data: any;
  onChange: (data: any) => void;
  onNext: () => void;
  onBack: () => void;
  onSkip: () => void;
}

export const SetupWizard: React.FC = () => {
  const [currentStep, setCurrentStep] = useState(0);
  const [stepData, setStepData] = useState<Record<string, any>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});
  
  const steps: WizardStep[] = [
    { id: 'welcome', title: 'Welcome', component: WelcomeStep },
    { id: 'profile', title: 'Profile Setup', component: ProfileStep },
    { id: 'skills', title: 'Skills', component: SkillsStep },
    { id: 'preferences', title: 'Preferences', component: PreferencesStep },
    { id: 'first-task', title: 'First Task', component: FirstTaskStep },
  ];
  
  const handleNext = () => {
    const step = steps[currentStep];
    if (step.validation && !step.validation(stepData[step.id])) {
      setErrors({ [step.id]: 'Please complete this step' });
      return;
    }
    
    setErrors({});
    if (currentStep < steps.length - 1) {
      setCurrentStep(currentStep + 1);
    } else {
      handleComplete();
    }
  };
  
  const handleBack = () => {
    if (currentStep > 0) {
      setCurrentStep(currentStep - 1);
      setErrors({});
    }
  };
  
  const handleSkip = async () => {
    await fetch('/api/onboarding/skip', { method: 'POST' });
    // Close wizard
  };
  
  const handleComplete = async () => {
    await fetch('/api/onboarding/complete', {
      method: 'POST',
      body: JSON.stringify(stepData),
    });
    // Close wizard
  };
  
  const handleStepDataChange = (stepId: string, data: any) => {
    setStepData({ ...stepData, [stepId]: data });
  };
  
  const CurrentStepComponent = steps[currentStep].component;
  
  return (
    <div className="setup-wizard-overlay">
      <div className="setup-wizard-modal">
        {/* Progress indicator */}
        <div className="wizard-progress">
          <div className="progress-bar">
            <div 
              className="progress-fill" 
              style={{ width: `${((currentStep + 1) / steps.length) * 100}%` }}
            />
          </div>
          <span className="progress-text">
            Step {currentStep + 1} of {steps.length}
          </span>
        </div>
        
        {/* Current step */}
        <CurrentStepComponent
          data={stepData[steps[currentStep].id] || {}}
          onChange={(data) => handleStepDataChange(steps[currentStep].id, data)}
          onNext={handleNext}
          onBack={handleBack}
          onSkip={handleSkip}
        />
        
        {/* Navigation */}
        <div className="wizard-actions">
          {currentStep > 0 && (
            <button onClick={handleBack} className="btn-secondary">
              Back
            </button>
          )}
          <div className="wizard-actions-right">
            <button onClick={handleSkip} className="btn-link">
              Skip for now
            </button>
            <button onClick={handleNext} className="btn-primary">
              {currentStep === steps.length - 1 ? 'Complete' : 'Next'}
            </button>
          </div>
        </div>
        
        {/* Errors */}
        {errors[steps[currentStep].id] && (
          <div className="wizard-error">
            {errors[steps[currentStep].id]}
          </div>
        )}
      </div>
    </div>
  );
};

// Step components
const WelcomeStep: React.FC<WizardStepProps> = ({ onNext, onSkip }) => (
  <div className="wizard-step welcome-step">
    <h2>Welcome to ARIA</h2>
    <p>Your AI assistant for job applications</p>
    <p>ARIA helps you apply smarter, not harder.</p>
    <div className="welcome-benefits">
      <div className="benefit-item">✓ Auto-fill applications</div>
      <div className="benefit-item">✓ Match with relevant jobs</div>
      <div className="benefit-item">✓ Write personalized cover letters</div>
    </div>
  </div>
);

const ProfileStep: React.FC<WizardStepProps> = ({ data, onChange, onNext }) => {
  const [profileMethod, setProfileMethod] = useState<'upload' | 'linkedin' | 'manual'>('upload');
  
  return (
    <div className="wizard-step profile-step">
      <h2>Set up your profile</h2>
      <p>ARIA uses your profile to match you with relevant jobs</p>
      
      <div className="profile-options">
        <button
          className={`option-card ${profileMethod === 'upload' ? 'active' : ''}`}
          onClick={() => setProfileMethod('upload')}
        >
          <span className="icon">📄</span>
          <span>Upload Resume (PDF)</span>
        </button>
        <button
          className={`option-card ${profileMethod === 'linkedin' ? 'active' : ''}`}
          onClick={() => setProfileMethod('linkedin')}
        >
          <span className="icon">💼</span>
          <span>Import from LinkedIn</span>
        </button>
        <button
          className={`option-card ${profileMethod === 'manual' ? 'active' : ''}`}
          onClick={() => setProfileMethod('manual')}
        >
          <span className="icon">✏️</span>
          <span>Fill manually</span>
        </button>
      </div>
      
      {profileMethod === 'upload' && (
        <div className="upload-area">
          <input type="file" accept=".pdf" onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) onChange({ resume_file: file });
          }} />
        </div>
      )}
      
      {profileMethod === 'linkedin' && (
        <button onClick={() => window.open('/api/auth/linkedin', '_blank')}>
          Connect LinkedIn
        </button>
      )}
      
      {profileMethod === 'manual' && (
        <div className="manual-form">
          <input placeholder="Full Name" />
          <input placeholder="Email" />
          <textarea placeholder="Skills (comma-separated)" />
        </div>
      )}
    </div>
  );
};

const SkillsStep: React.FC<WizardStepProps> = ({ data, onChange }) => (
  <div className="wizard-step skills-step">
    <h2>Your Skills</h2>
    <p>ARIA will use these to match you with jobs</p>
    <textarea
      placeholder="Python, React, Machine Learning..."
      value={data.skills || ''}
      onChange={(e) => onChange({ skills: e.target.value })}
    />
  </div>
);

const PreferencesStep: React.FC<WizardStepProps> = ({ data, onChange }) => (
  <div className="wizard-step preferences-step">
    <h2>Preferences</h2>
    <div className="preference-group">
      <label>Trust Level</label>
      <select
        value={data.trust_level || 'assist'}
        onChange={(e) => onChange({ trust_level: e.target.value })}
      >
        <option value="observe">Observe (Most cautious)</option>
        <option value="assist">Assist (Recommended)</option>
        <option value="act">Act (More autonomous)</option>
      </select>
    </div>
    <div className="preference-group">
      <label>
        <input
          type="checkbox"
          checked={data.notifications || false}
          onChange={(e) => onChange({ notifications: e.target.checked })}
        />
        Enable notifications
      </label>
    </div>
  </div>
);

const FirstTaskStep: React.FC<WizardStepProps> = ({ data, onChange, onNext }) => (
  <div className="wizard-step first-task-step">
    <h2>Try your first job match</h2>
    <p>Paste a job URL to see how ARIA analyzes it</p>
    <input
      type="url"
      placeholder="https://linkedin.com/jobs/..."
      value={data.job_url || ''}
      onChange={(e) => onChange({ job_url: e.target.value })}
    />
    <button onClick={onNext} disabled={!data.job_url}>
      Analyze Job
    </button>
  </div>
);
```

---

### گام ۱۳: Guided First Task (راهنمای اولین Task)

#### چرا این مهم است؟

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Guided First Task                                    │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ❌ بدون Guided First Task:                                                │
│     - کاربر نمی‌داند چطور شروع کند                                         │
│     - Cold start problem                                                   │
│     - Low engagement                                                       │
│                                                                             │
│  ✅ با Guided First Task:                                                  │
│     - Step-by-step guidance                                                │
│     - Real-time feedback                                                   │
│     - Success celebration                                                  │
│     - Builds confidence                                                    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### پرامپت Codex برای Guided First Task

```
Create Guided First Task component in src/aria/ui/react/components/GuidedFirstTask.tsx:

Goal:
Interactive guided experience for user's first job application.

Requirements:
1. GuidedFirstTask Component:
   - Step-by-step instructions
   - Real-time progress tracking
   - ARIA actions visible
   - Success celebration
   - Tips & hints

2. Steps:
   - Step 1: Paste job URL
   - Step 2: Review match score
   - Step 3: ARIA analyzes job
   - Step 4: ARIA fills application
   - Step 5: Review & submit
   - Step 6: Success!

3. Features:
   - Highlight current step
   - Show what ARIA is doing
   - Explain each action
   - Celebrate success

Context:
- React/TypeScript
- Real-time updates via WebSocket
- Integrates with Task View
- Onboarding completion trigger

Code style:
- Functional components
- Real-time state updates
- Animations for success
- Error handling
```

```tsx
// src/aria/ui/react/components/GuidedFirstTask.tsx
import React, { useState, useEffect } from 'react';

interface GuidedStep {
  id: string;
  title: string;
  description: string;
  status: 'pending' | 'active' | 'completed';
  action?: string; // What ARIA is doing
}

interface GuidedFirstTaskProps {
  jobUrl: string;
  onComplete: () => void;
}

export const GuidedFirstTask: React.FC<GuidedFirstTaskProps> = ({
  jobUrl,
  onComplete,
}) => {
  const [currentStep, setCurrentStep] = useState(0);
  const [steps, setSteps] = useState<GuidedStep[]>([
    {
      id: 'paste-url',
      title: 'Paste Job URL',
      description: 'We\'ll analyze this job posting',
      status: 'completed',
    },
    {
      id: 'review-match',
      title: 'Review Match Score',
      description: 'See how well you match',
      status: 'active',
    },
    {
      id: 'aria-analyzes',
      title: 'ARIA Analyzes Job',
      description: 'Extracting requirements and details',
      status: 'pending',
      action: 'Analyzing job description...',
    },
    {
      id: 'aria-fills',
      title: 'ARIA Fills Application',
      description: 'Auto-filling form fields',
      status: 'pending',
      action: 'Filling application form...',
    },
    {
      id: 'review-submit',
      title: 'Review & Submit',
      description: 'Check everything before submitting',
      status: 'pending',
    },
    {
      id: 'success',
      title: 'Success!',
      description: 'Application submitted successfully',
      status: 'pending',
    },
  ]);
  
  // Simulate step progression via WebSocket
  useEffect(() => {
    const ws = new WebSocket('/ws/task');
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'task.step_completed') {
        setSteps(prev => prev.map((step, idx) => {
          if (idx === currentStep) {
            return { ...step, status: 'completed' };
          }
          if (idx === currentStep + 1) {
            return { ...step, status: 'active' };
          }
          return step;
        }));
        setCurrentStep(prev => prev + 1);
      }
      
      if (data.type === 'task.action') {
        setSteps(prev => prev.map(step => {
          if (step.status === 'active') {
            return { ...step, action: data.action };
          }
          return step;
        }));
      }
      
      if (data.type === 'task.completed') {
        setSteps(prev => prev.map(step => {
          if (step.id === 'success') {
            return { ...step, status: 'completed' };
          }
          return step;
        }));
        setTimeout(() => onComplete(), 2000);
      }
    };
    
    return () => ws.close();
  }, [currentStep, onComplete]);
  
  return (
    <div className="guided-first-task">
      <div className="guided-header">
        <h2>Your First Job Application</h2>
        <p>Follow along as ARIA helps you apply</p>
      </div>
      
      <div className="guided-steps">
        {steps.map((step, idx) => (
          <div
            key={step.id}
            className={`guided-step ${step.status}`}
          >
            <div className="step-indicator">
              {step.status === 'completed' && '✓'}
              {step.status === 'active' && '●'}
              {step.status === 'pending' && idx + 1}
            </div>
            
            <div className="step-content">
              <h3>{step.title}</h3>
              <p>{step.description}</p>
              
              {step.action && step.status === 'active' && (
                <div className="aria-action">
                  <span className="aria-icon">🤖</span>
                  <span>{step.action}</span>
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
      
      {steps[currentStep].status === 'active' && (
        <div className="guided-tip">
          <span className="tip-icon">💡</span>
          <span>
            {currentStep === 0 && 'ARIA is analyzing the job posting...'}
            {currentStep === 1 && 'Review the match score to see how well you fit'}
            {currentStep === 2 && 'ARIA is extracting key requirements'}
            {currentStep === 3 && 'ARIA is filling the form with your information'}
            {currentStep === 4 && 'Double-check everything before submitting'}
            {currentStep === 5 && 'Congratulations! Your application was submitted'}
          </span>
        </div>
      )}
      
      {steps[currentStep].status === 'completed' && currentStep === steps.length - 1 && (
        <div className="success-celebration">
          <div className="celebration-icon">🎉</div>
          <h3>Application Submitted!</h3>
          <p>ARIA successfully submitted your application</p>
        </div>
      )}
    </div>
  );
};
```

---

## 🆕 گام ۱۴: Data Transparency UI Page

### توضیحات

پیاده‌سازی صفحه Data Transparency برای نمایش و کنترل داده‌های کاربر به صورت شفاف و قابل فهم.

### پرامپت Codex

```
Create Data Transparency UI Page in src/aria/ui/react/components/DataTransparencyPage.tsx:

Goal:
Implement a user-friendly data transparency page that shows what data ARIA stores and allows users to control it.

Requirements:
1. DataTransparencyPage Component:
   - Shows data categories (Memory, Skills, Policies, Credentials, Audit Logs)
   - Shows retention policies for each category
   - Actions: Delete my data, Reset skills, Revoke access, Export summary
   - Clear, non-technical language
   - Non-legal, user-friendly explanations

2. Data Categories Display:
   - Memory: Episodic memories, user context
   - Skills: Learned skills, confidence levels
   - Policies: Safety rules, trust settings
   - Credentials: Stored passwords, API keys (masked)
   - Audit Logs: Activity history

3. Actions:
   - Delete my data: Hard delete credentials, logical delete memory/skills
   - Reset skills: Reset all learned skills to initial state
   - Revoke access: Revoke all API access tokens
   - Export summary: Export user data summary (not full dump)

4. Integration:
   - Uses Phase 23 (Data Governance) backend APIs
   - Calls UserDataControls API
   - Shows confirmation dialogs for destructive actions
   - Updates UI after actions

5. Language:
   - No technical jargon
   - Clear explanations
   - User-friendly, not legal language
   - Explains "why" not just "what"

Context:
- React/TypeScript
- Integrates with Phase 23 Data Governance backend
- Uses existing UI design tokens
- Responsive design
- RTL support

Code style:
- Functional component
- TypeScript interfaces
- CSS modules
- Error handling
- Loading states
```

```tsx
// src/aria/ui/react/components/DataTransparencyPage.tsx
import React, { useState, useEffect } from 'react';
import './DataTransparencyPage.css';

interface DataCategory {
  id: string;
  name: string;
  description: string;
  retention_days: number | null;
  can_delete: boolean;
  deletion_type: 'hard' | 'logical' | 'redaction';
  item_count: number;
}

interface DataTransparencyPageProps {
  onActionComplete?: () => void;
}

export const DataTransparencyPage: React.FC<DataTransparencyPageProps> = ({
  onActionComplete,
}) => {
  const [categories, setCategories] = useState<DataCategory[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [confirmAction, setConfirmAction] = useState<{
    category: string;
    action: string;
  } | null>(null);

  useEffect(() => {
    loadDataCategories();
  }, []);

  const loadDataCategories = async () => {
    try {
      const response = await fetch('/api/data-governance/categories');
      const data = await response.json();
      setCategories(data.categories);
    } catch (error) {
      console.error('Failed to load data categories:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleAction = async (categoryId: string, action: string) => {
    setConfirmAction({ category: categoryId, action });
  };

  const confirmAndExecute = async () => {
    if (!confirmAction) return;

    const { category, action } = confirmAction;
    setActionLoading(`${category}-${action}`);

    try {
      let endpoint = '';
      let method = 'POST';

      switch (action) {
        case 'delete':
          endpoint = `/api/data-governance/delete/${category}`;
          break;
        case 'reset':
          endpoint = '/api/data-governance/reset-skills';
          break;
        case 'revoke':
          endpoint = '/api/data-governance/revoke-access';
          break;
        case 'export':
          endpoint = '/api/data-governance/export-summary';
          method = 'GET';
          break;
      }

      const response = await fetch(endpoint, { method });
      
      if (action === 'export') {
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'aria-data-summary.json';
        a.click();
      } else {
        const data = await response.json();
        if (data.success) {
          await loadDataCategories();
          onActionComplete?.();
        }
      }
    } catch (error) {
      console.error(`Failed to execute ${action}:`, error);
      alert(`Failed to ${action}. Please try again.`);
    } finally {
      setActionLoading(null);
      setConfirmAction(null);
    }
  };

  if (loading) {
    return <div className="data-transparency-loading">Loading...</div>;
  }

  return (
    <div className="data-transparency-page">
      <div className="transparency-header">
        <h1>Your Data & Privacy</h1>
        <p className="transparency-intro">
          ARIA stores data to help you apply for jobs. Here's what we store and how you can control it.
        </p>
      </div>

      <div className="transparency-content">
        {categories.map((category) => (
          <div key={category.id} className="data-category-card">
            <div className="category-header">
              <h3>{category.name}</h3>
              <span className="item-count">{category.item_count} items</span>
            </div>
            
            <p className="category-description">{category.description}</p>
            
            <div className="category-info">
              <div className="info-row">
                <span className="info-label">Retention:</span>
                <span className="info-value">
                  {category.retention_days
                    ? `${category.retention_days} days`
                    : 'Until you delete'}
                </span>
              </div>
              <div className="info-row">
                <span className="info-label">Deletion type:</span>
                <span className="info-value">
                  {category.deletion_type === 'hard' && 'Permanent removal'}
                  {category.deletion_type === 'logical' && 'Marked as deleted'}
                  {category.deletion_type === 'redaction' && 'Sensitive data removed'}
                </span>
              </div>
            </div>

            {category.can_delete && (
              <div className="category-actions">
                <button
                  className="btn-danger"
                  onClick={() => handleAction(category.id, 'delete')}
                  disabled={actionLoading === `${category.id}-delete`}
                >
                  {actionLoading === `${category.id}-delete` ? 'Deleting...' : 'Delete this data'}
                </button>
              </div>
            )}
          </div>
        ))}

        <div className="global-actions">
          <h3>Global Actions</h3>
          
          <div className="action-card">
            <h4>Reset All Skills</h4>
            <p>Remove all learned skills and start fresh. ARIA will need to learn again.</p>
            <button
              className="btn-secondary"
              onClick={() => handleAction('skills', 'reset')}
              disabled={actionLoading === 'skills-reset'}
            >
              {actionLoading === 'skills-reset' ? 'Resetting...' : 'Reset Skills'}
            </button>
          </div>

          <div className="action-card">
            <h4>Revoke All Access</h4>
            <p>Revoke all API tokens and external access. You'll need to reconnect services.</p>
            <button
              className="btn-secondary"
              onClick={() => handleAction('access', 'revoke')}
              disabled={actionLoading === 'access-revoke'}
            >
              {actionLoading === 'access-revoke' ? 'Revoking...' : 'Revoke Access'}
            </button>
          </div>

          <div className="action-card">
            <h4>Export Summary</h4>
            <p>Download a summary of your data (not a full dump).</p>
            <button
              className="btn-primary"
              onClick={() => handleAction('summary', 'export')}
              disabled={actionLoading === 'summary-export'}
            >
              {actionLoading === 'summary-export' ? 'Exporting...' : 'Export Summary'}
            </button>
          </div>
        </div>
      </div>

      {confirmAction && (
        <div className="confirmation-modal-overlay">
          <div className="confirmation-modal">
            <h3>Confirm Action</h3>
            <p>
              Are you sure you want to {confirmAction.action} for {confirmAction.category}?
              {confirmAction.action === 'delete' && ' This action cannot be undone.'}
            </p>
            <div className="modal-actions">
              <button
                className="btn-secondary"
                onClick={() => setConfirmAction(null)}
              >
                Cancel
              </button>
              <button
                className="btn-danger"
                onClick={confirmAndExecute}
              >
                Confirm
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
```

```css
/* src/aria/ui/react/components/DataTransparencyPage.css */
.data-transparency-page {
  max-width: 900px;
  margin: 0 auto;
  padding: var(--spacing-lg);
}

.transparency-header {
  margin-bottom: var(--spacing-xl);
}

.transparency-header h1 {
  font-size: var(--font-size-2xl);
  font-weight: var(--font-weight-semibold);
  color: var(--color-text-primary);
  margin-bottom: var(--spacing-sm);
}

.transparency-intro {
  color: var(--color-text-secondary);
  font-size: var(--font-size-base);
  line-height: 1.6;
}

.data-category-card {
  background: var(--color-bg-panel);
  border: 1px solid var(--color-border-subtle);
  border-radius: var(--radius-md);
  padding: var(--spacing-md);
  margin-bottom: var(--spacing-md);
}

.category-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--spacing-sm);
}

.category-header h3 {
  font-size: var(--font-size-lg);
  font-weight: var(--font-weight-semibold);
  color: var(--color-text-primary);
}

.item-count {
  font-size: var(--font-size-sm);
  color: var(--color-text-secondary);
}

.category-description {
  color: var(--color-text-secondary);
  margin-bottom: var(--spacing-md);
  line-height: 1.6;
}

.category-info {
  margin-bottom: var(--spacing-md);
}

.info-row {
  display: flex;
  justify-content: space-between;
  margin-bottom: var(--spacing-xs);
}

.info-label {
  font-weight: var(--font-weight-medium);
  color: var(--color-text-secondary);
}

.info-value {
  color: var(--color-text-primary);
}

.category-actions {
  margin-top: var(--spacing-md);
}

.global-actions {
  margin-top: var(--spacing-xl);
  padding-top: var(--spacing-xl);
  border-top: 1px solid var(--color-border-subtle);
}

.global-actions h3 {
  font-size: var(--font-size-lg);
  font-weight: var(--font-weight-semibold);
  margin-bottom: var(--spacing-md);
}

.action-card {
  background: var(--color-bg-panel);
  border: 1px solid var(--color-border-subtle);
  border-radius: var(--radius-md);
  padding: var(--spacing-md);
  margin-bottom: var(--spacing-md);
}

.action-card h4 {
  font-size: var(--font-size-base);
  font-weight: var(--font-weight-semibold);
  margin-bottom: var(--spacing-xs);
}

.action-card p {
  color: var(--color-text-secondary);
  margin-bottom: var(--spacing-sm);
  font-size: var(--font-size-sm);
}

.confirmation-modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.confirmation-modal {
  background: var(--color-bg-panel);
  border-radius: var(--radius-lg);
  padding: var(--spacing-lg);
  max-width: 500px;
  width: 90%;
}

.confirmation-modal h3 {
  font-size: var(--font-size-lg);
  font-weight: var(--font-weight-semibold);
  margin-bottom: var(--spacing-md);
}

.confirmation-modal p {
  color: var(--color-text-secondary);
  margin-bottom: var(--spacing-lg);
}

.modal-actions {
  display: flex;
  gap: var(--spacing-sm);
  justify-content: flex-end;
}
```

---

### گام ۱۵: Onboarding UI Components (ادامه)

```tsx
// src/aria/ui/react/components/Onboarding.tsx
import React, { useState, useEffect } from 'react';

interface OnboardingStep {
  step_id: string;
  title: string;
  description: string;
  content_type: string;
  content_data: Record<string, any>;
  primary_action: string;
  secondary_action: string | null;
}

interface OnboardingProps {
  currentStep: OnboardingStep | null;
  onComplete: (stepId: string, skipped: boolean) => void;
  onDismiss: () => void;
}

export const OnboardingModal: React.FC<OnboardingProps> = ({
  currentStep,
  onComplete,
  onDismiss,
}) => {
  if (!currentStep) return null;

  const { content_data, primary_action, secondary_action } = currentStep;

  return (
    <div className="onboarding-overlay">
      <div className="onboarding-modal">
        {/* Progress indicator */}
        <div className="onboarding-progress">
          <span>{currentStep.title}</span>
        </div>

        {/* Content based on type */}
        <div className="onboarding-content">
          <h2>{content_data.headline}</h2>
          
          {content_data.subheadline && (
            <p className="subheadline">{content_data.subheadline}</p>
          )}

          {content_data.benefits && (
            <ul className="benefits-list">
              {content_data.benefits.map((benefit: string, idx: number) => (
                <li key={idx}>✓ {benefit}</li>
              ))}
            </ul>
          )}

          {content_data.safety_promises && (
            <ul className="safety-list">
              {content_data.safety_promises.map(
                (item: { icon: string; text: string }, idx: number) => (
                  <li key={idx}>
                    <span className="icon">{item.icon}</span>
                    <span>{item.text}</span>
                  </li>
                )
              )}
            </ul>
          )}

          {content_data.options && (
            <div className="options-grid">
              {content_data.options.map(
                (opt: { id: string; label: string; icon: string }) => (
                  <button
                    key={opt.id}
                    className="option-button"
                    onClick={() => onComplete(currentStep.step_id, false)}
                  >
                    <span className="icon">{opt.icon}</span>
                    <span>{opt.label}</span>
                  </button>
                )
              )}
            </div>
          )}

          {content_data.pause_instruction && (
            <div className="pause-instruction">
              {content_data.pause_instruction}
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="onboarding-actions">
          <button
            className="primary-button"
            onClick={() => onComplete(currentStep.step_id, false)}
          >
            {primary_action}
          </button>
          
          {secondary_action && (
            <button
              className="secondary-button"
              onClick={() => onComplete(currentStep.step_id, true)}
            >
              {secondary_action}
            </button>
          )}
        </div>

        {/* Dismiss all */}
        <button className="dismiss-button" onClick={onDismiss}>
          ✕
        </button>
      </div>
    </div>
  );
};
```

### گام ۱۳: Onboarding Configuration

```yaml
# config/onboarding.yaml
onboarding:
  enabled: true
  
  # Skip for returning users
  skip_if_profile_exists: true
  
  # Required steps (cannot be skipped)
  required_steps:
    - safety_intro
  
  # Step timing
  auto_advance_after_seconds: null  # null = never auto-advance
  
  # Analytics
  track_progress: true
  track_time_per_step: true
  
  # Display
  show_progress_indicator: true
  allow_dismiss_all: true
  
  # Contextual help after onboarding
  contextual_tips:
    enabled: true
    max_tips_per_session: 3
    
    tips:
      - trigger: "first_job_match"
        message: "Pro tip: Add more skills to get better matches!"
        dismiss_after_seconds: 10
      
      - trigger: "first_hitl_request"
        message: "ARIA is asking for your input. Take your time to review."
        dismiss_after_seconds: 15
      
      - trigger: "trust_level_low"
        message: "Trust is LOW because this is a new type of task. ARIA will ask more questions."
        dismiss_after_seconds: 10
  
  # A/B testing
  experiments:
    welcome_variant:
      enabled: false
      variants:
        - "benefits_focused"
        - "features_focused"
```

---

## 🆕 بخش جدید: Trust Calibration Engine

### 🎯 هدف این بخش

Trust (اعتماد) در ARIA باینری نیست. کاربر باید بتواند:
- سطح اعتماد را برای هر capability جداگانه تنظیم کند
- اعتماد با زمان و عملکرد تغییر کند (erosion & repair)
- حد autonomy برای هر نوع task مشخص باشد

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Trust Calibration Model                           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  Trust Level        │  Behavior                                             │
│  ──────────────────────────────────────────────────────────────────────────│
│  OBSERVE            │  Agent only watches, never acts                       │
│  ASSIST             │  Agent suggests, user decides                         │
│  ACT                │  Agent executes reversible actions                    │
│  DELEGATE           │  Full autonomy (rare, high stakes)                    │
│                                                                             │
│  ⚠️ Trust is NOT global — it's per capability!                              │
│                                                                             │
│  Example:                                                                   │
│    "Auto-fill forms"     → ACT (medium trust)                               │
│    "Submit applications" → ASSIST (low trust)                               │
│    "Send emails"         → OBSERVE (very low trust)                         │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### گام ۱۴: Trust Calibration Manager

#### پرامپت Codex برای Trust Calibration

```
Create Trust Calibration Manager in src/aria/core/trust/calibration.py:

Goal:
Trust Calibration for ARIA - per-capability, dynamic, adjustable.

Requirements:
1. TrustLevel enum: OBSERVE, ASSIST, ACT, DELEGATE
2. CapabilityTrust: trust level per capability (not global)
3. TrustCalibrationManager:
   - get_trust(capability) → TrustLevel
   - set_trust(capability, level)
   - adjust_trust(capability, delta, reason)
   - get_effective_trust(capability, context) → considers overrides
4. Trust Erosion:
   - Automatic decrease on errors, HITL interventions, overrides
   - Configurable decay rates
5. Trust Repair:
   - Gradual increase on success
   - Explicit user confirmation accelerates repair
6. Trust Overrides:
   - Temporary per-task overrides
   - Context-based overrides (e.g., "during demo" = OBSERVE)
7. Trust History:
   - Track all changes with reason
   - Support audit queries

Context:
- ARIA Phase 22 (UI Integration)
- Uses events for trust changes
- Integrates with HITL system
- Config-driven thresholds

Code style:
- Python 3.11+, async, dataclasses, Pydantic
- Full docstrings and type hints
```

```python
# src/aria/core/trust/calibration.py
"""
Trust Calibration Manager for ARIA.

Manages per-capability trust levels with erosion, repair, and overrides.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any

from pydantic import BaseModel


class TrustLevel(str, Enum):
    """Trust levels for agent autonomy."""
    
    OBSERVE = "observe"     # Agent watches only, never acts
    ASSIST = "assist"       # Agent suggests, user decides
    ACT = "act"             # Agent executes reversible actions
    DELEGATE = "delegate"   # Full autonomy (rare)
    
    @property
    def autonomy_score(self) -> float:
        """Numeric score for comparisons (0.0 to 1.0)."""
        return {
            TrustLevel.OBSERVE: 0.0,
            TrustLevel.ASSIST: 0.33,
            TrustLevel.ACT: 0.67,
            TrustLevel.DELEGATE: 1.0,
        }[self]
    
    def allows_auto_execution(self) -> bool:
        """Can agent execute without asking?"""
        return self in (TrustLevel.ACT, TrustLevel.DELEGATE)
    
    def requires_confirmation(self) -> bool:
        """Does agent need explicit user confirmation?"""
        return self in (TrustLevel.OBSERVE, TrustLevel.ASSIST)


class TrustChangeReason(str, Enum):
    """Reasons for trust level changes."""
    
    # Negative (erosion)
    ERROR_OCCURRED = "error_occurred"
    HITL_INTERVENTION = "hitl_intervention"
    USER_OVERRIDE = "user_override"
    REPEATED_FAILURE = "repeated_failure"
    UNEXPECTED_BEHAVIOR = "unexpected_behavior"
    
    # Positive (repair)
    SUCCESSFUL_COMPLETION = "successful_completion"
    USER_APPROVAL = "user_approval"
    EXPLICIT_TRUST_GRANT = "explicit_trust_grant"
    TIME_DECAY_REPAIR = "time_decay_repair"
    
    # Neutral
    USER_MANUAL_SET = "user_manual_set"
    CONTEXT_OVERRIDE = "context_override"
    INITIAL_DEFAULT = "initial_default"


@dataclass
class TrustChange:
    """Record of a trust level change."""
    
    capability: str
    old_level: TrustLevel
    new_level: TrustLevel
    reason: TrustChangeReason
    timestamp: datetime
    context: dict[str, Any] = field(default_factory=dict)
    
    @property
    def delta(self) -> float:
        """Change in autonomy score."""
        return self.new_level.autonomy_score - self.old_level.autonomy_score


class CapabilityTrust(BaseModel):
    """Trust configuration for a specific capability."""
    
    capability: str
    current_level: TrustLevel
    default_level: TrustLevel
    min_level: TrustLevel = TrustLevel.OBSERVE
    max_level: TrustLevel = TrustLevel.ACT  # Rarely DELEGATE
    
    # Erosion settings
    erosion_on_error: float = 0.1          # How much to decrease on error
    erosion_on_hitl: float = 0.05          # How much to decrease on HITL
    erosion_cooldown_seconds: int = 300    # Don't erode again within this time
    
    # Repair settings
    repair_on_success: float = 0.02        # How much to increase on success
    repair_acceleration_on_approval: float = 2.0  # Multiplier when user approves
    
    # State
    consecutive_successes: int = 0
    consecutive_failures: int = 0
    last_erosion_time: datetime | None = None
    last_repair_time: datetime | None = None
    
    class Config:
        use_enum_values = True


@dataclass
class TrustOverride:
    """Temporary trust override."""
    
    capability: str
    override_level: TrustLevel
    reason: str
    expires_at: datetime | None = None
    task_id: str | None = None  # If set, only applies to this task
    
    def is_active(self) -> bool:
        """Check if override is still active."""
        if self.expires_at is None:
            return True
        return datetime.now() < self.expires_at


class TrustCalibrationManager:
    """
    Manages trust calibration for ARIA capabilities.
    
    Trust is:
    - Per-capability (not global)
    - Dynamic (changes based on behavior)
    - Reversible (can be repaired after erosion)
    - Overridable (temporary context-based changes)
    """
    
    def __init__(self) -> None:
        self._trust_store: dict[str, CapabilityTrust] = {}
        self._overrides: list[TrustOverride] = []
        self._history: list[TrustChange] = []
        self._lock = asyncio.Lock()
    
    # ─────────────────────────────────────────────────────────────────────
    # Core Trust Operations
    # ─────────────────────────────────────────────────────────────────────
    
    async def get_trust(self, capability: str) -> TrustLevel:
        """Get current trust level for a capability."""
        trust = self._trust_store.get(capability)
        if trust is None:
            return TrustLevel.ASSIST  # Safe default
        return trust.current_level
    
    async def get_effective_trust(
        self,
        capability: str,
        task_id: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> TrustLevel:
        """
        Get effective trust level considering overrides.
        
        Priority:
        1. Task-specific override
        2. Active general override
        3. Current trust level
        """
        # Check task-specific override
        if task_id:
            for override in self._overrides:
                if (
                    override.capability == capability
                    and override.task_id == task_id
                    and override.is_active()
                ):
                    return override.override_level
        
        # Check general overrides
        for override in self._overrides:
            if (
                override.capability == capability
                and override.task_id is None
                and override.is_active()
            ):
                return override.override_level
        
        # Return base trust
        return await self.get_trust(capability)
    
    async def set_trust(
        self,
        capability: str,
        level: TrustLevel,
        reason: TrustChangeReason = TrustChangeReason.USER_MANUAL_SET,
    ) -> None:
        """Set trust level for a capability."""
        async with self._lock:
            old_level = await self.get_trust(capability)
            
            if capability not in self._trust_store:
                self._trust_store[capability] = CapabilityTrust(
                    capability=capability,
                    current_level=level,
                    default_level=level,
                )
            else:
                self._trust_store[capability].current_level = level
            
            # Record change
            self._history.append(TrustChange(
                capability=capability,
                old_level=old_level,
                new_level=level,
                reason=reason,
                timestamp=datetime.now(),
            ))
    
    # ─────────────────────────────────────────────────────────────────────
    # Trust Erosion (Automatic decrease)
    # ─────────────────────────────────────────────────────────────────────
    
    async def erode_trust(
        self,
        capability: str,
        reason: TrustChangeReason,
        severity: float = 1.0,
    ) -> TrustLevel:
        """
        Erode trust due to negative event.
        
        Args:
            capability: Which capability
            reason: Why trust is being eroded
            severity: Multiplier (1.0 = normal, 2.0 = severe)
        
        Returns:
            New trust level
        """
        async with self._lock:
            trust = self._trust_store.get(capability)
            if trust is None:
                return TrustLevel.ASSIST
            
            # Check cooldown
            if trust.last_erosion_time:
                elapsed = (datetime.now() - trust.last_erosion_time).total_seconds()
                if elapsed < trust.erosion_cooldown_seconds:
                    return trust.current_level
            
            # Calculate erosion amount
            if reason == TrustChangeReason.ERROR_OCCURRED:
                erosion = trust.erosion_on_error * severity
            elif reason == TrustChangeReason.HITL_INTERVENTION:
                erosion = trust.erosion_on_hitl * severity
            else:
                erosion = 0.05 * severity  # Default small erosion
            
            # Apply erosion
            old_level = trust.current_level
            new_score = max(
                trust.min_level.autonomy_score,
                old_level.autonomy_score - erosion,
            )
            new_level = self._score_to_level(new_score)
            
            # Update state
            trust.current_level = new_level
            trust.consecutive_failures += 1
            trust.consecutive_successes = 0
            trust.last_erosion_time = datetime.now()
            
            # Record change
            if old_level != new_level:
                self._history.append(TrustChange(
                    capability=capability,
                    old_level=old_level,
                    new_level=new_level,
                    reason=reason,
                    timestamp=datetime.now(),
                ))
            
            return new_level
    
    # ─────────────────────────────────────────────────────────────────────
    # Trust Repair (Gradual increase)
    # ─────────────────────────────────────────────────────────────────────
    
    async def repair_trust(
        self,
        capability: str,
        reason: TrustChangeReason,
        user_approved: bool = False,
    ) -> TrustLevel:
        """
        Repair trust due to positive event.
        
        Args:
            capability: Which capability
            reason: Why trust is being repaired
            user_approved: Did user explicitly approve (accelerates repair)
        
        Returns:
            New trust level
        """
        async with self._lock:
            trust = self._trust_store.get(capability)
            if trust is None:
                return TrustLevel.ASSIST
            
            # Calculate repair amount
            repair = trust.repair_on_success
            if user_approved:
                repair *= trust.repair_acceleration_on_approval
            
            # Bonus for consecutive successes
            if trust.consecutive_successes >= 3:
                repair *= 1.5
            
            # Apply repair
            old_level = trust.current_level
            new_score = min(
                trust.max_level.autonomy_score,
                old_level.autonomy_score + repair,
            )
            new_level = self._score_to_level(new_score)
            
            # Update state
            trust.current_level = new_level
            trust.consecutive_successes += 1
            trust.consecutive_failures = 0
            trust.last_repair_time = datetime.now()
            
            # Record change
            if old_level != new_level:
                self._history.append(TrustChange(
                    capability=capability,
                    old_level=old_level,
                    new_level=new_level,
                    reason=reason,
                    timestamp=datetime.now(),
                ))
            
            return new_level
    
    # ─────────────────────────────────────────────────────────────────────
    # Trust Overrides
    # ─────────────────────────────────────────────────────────────────────
    
    async def add_override(
        self,
        capability: str,
        level: TrustLevel,
        reason: str,
        duration_seconds: int | None = None,
        task_id: str | None = None,
    ) -> None:
        """Add a temporary trust override."""
        expires_at = None
        if duration_seconds:
            expires_at = datetime.now() + timedelta(seconds=duration_seconds)
        
        override = TrustOverride(
            capability=capability,
            override_level=level,
            reason=reason,
            expires_at=expires_at,
            task_id=task_id,
        )
        self._overrides.append(override)
    
    async def remove_override(
        self,
        capability: str,
        task_id: str | None = None,
    ) -> None:
        """Remove trust override."""
        self._overrides = [
            o for o in self._overrides
            if not (o.capability == capability and o.task_id == task_id)
        ]
    
    async def clear_expired_overrides(self) -> int:
        """Remove expired overrides. Returns count removed."""
        before = len(self._overrides)
        self._overrides = [o for o in self._overrides if o.is_active()]
        return before - len(self._overrides)
    
    # ─────────────────────────────────────────────────────────────────────
    # Trust History & Audit
    # ─────────────────────────────────────────────────────────────────────
    
    async def get_history(
        self,
        capability: str | None = None,
        since: datetime | None = None,
        limit: int = 100,
    ) -> list[TrustChange]:
        """Get trust change history."""
        history = self._history
        
        if capability:
            history = [h for h in history if h.capability == capability]
        
        if since:
            history = [h for h in history if h.timestamp >= since]
        
        return sorted(history, key=lambda h: h.timestamp, reverse=True)[:limit]
    
    async def get_trust_summary(self) -> dict[str, dict[str, Any]]:
        """Get summary of all trust levels."""
        return {
            cap: {
                "current_level": trust.current_level.value,
                "default_level": trust.default_level.value,
                "consecutive_successes": trust.consecutive_successes,
                "consecutive_failures": trust.consecutive_failures,
                "allows_auto": trust.current_level.allows_auto_execution(),
            }
            for cap, trust in self._trust_store.items()
        }
    
    # ─────────────────────────────────────────────────────────────────────
    # Helpers
    # ─────────────────────────────────────────────────────────────────────
    
    def _score_to_level(self, score: float) -> TrustLevel:
        """Convert autonomy score to trust level."""
        if score >= 0.9:
            return TrustLevel.DELEGATE
        elif score >= 0.5:
            return TrustLevel.ACT
        elif score >= 0.2:
            return TrustLevel.ASSIST
        else:
            return TrustLevel.OBSERVE


# ─────────────────────────────────────────────────────────────────────────────
# Default Capability Trust Configurations
# ─────────────────────────────────────────────────────────────────────────────

DEFAULT_CAPABILITY_TRUST: dict[str, CapabilityTrust] = {
    "form_fill": CapabilityTrust(
        capability="form_fill",
        current_level=TrustLevel.ACT,
        default_level=TrustLevel.ACT,
        max_level=TrustLevel.DELEGATE,
    ),
    "job_apply": CapabilityTrust(
        capability="job_apply",
        current_level=TrustLevel.ASSIST,
        default_level=TrustLevel.ASSIST,
        max_level=TrustLevel.ACT,  # Never DELEGATE for applications
    ),
    "email_send": CapabilityTrust(
        capability="email_send",
        current_level=TrustLevel.OBSERVE,
        default_level=TrustLevel.OBSERVE,
        max_level=TrustLevel.ASSIST,  # Very conservative
    ),
    "browser_navigation": CapabilityTrust(
        capability="browser_navigation",
        current_level=TrustLevel.ACT,
        default_level=TrustLevel.ACT,
        max_level=TrustLevel.DELEGATE,
    ),
    "screenshot_capture": CapabilityTrust(
        capability="screenshot_capture",
        current_level=TrustLevel.DELEGATE,  # Low risk
        default_level=TrustLevel.DELEGATE,
        max_level=TrustLevel.DELEGATE,
    ),
}


# ─────────────────────────────────────────────────────────────────────────────
# Singleton
# ─────────────────────────────────────────────────────────────────────────────

_manager: TrustCalibrationManager | None = None


def get_trust_calibration_manager() -> TrustCalibrationManager:
    global _manager
    if _manager is None:
        _manager = TrustCalibrationManager()
        # Initialize with defaults
        for cap, trust in DEFAULT_CAPABILITY_TRUST.items():
            _manager._trust_store[cap] = trust
    return _manager
```

### گام ۱۵: Trust Calibration Configuration

```yaml
# config/trust.yaml
trust:
  # Global settings
  enabled: true
  
  # Default level for unknown capabilities
  default_level: "assist"
  
  # Erosion settings (trust decrease)
  erosion:
    on_error: 0.1
    on_hitl_intervention: 0.05
    on_user_override: 0.03
    cooldown_seconds: 300  # Don't erode again within 5 min
    
    # Severe events (multiplier applied)
    severe_events:
      - "data_loss"
      - "wrong_submission"
      - "security_violation"
    severe_multiplier: 3.0
  
  # Repair settings (trust increase)
  repair:
    on_success: 0.02
    on_user_approval: 0.05
    consecutive_bonus_threshold: 3
    consecutive_bonus_multiplier: 1.5
  
  # Per-capability configurations
  capabilities:
    form_fill:
      default: "act"
      min: "observe"
      max: "delegate"
    
    job_apply:
      default: "assist"
      min: "observe"
      max: "act"  # Never delegate job applications
    
    email_send:
      default: "observe"
      min: "observe"
      max: "assist"  # Very conservative
    
    browser_navigation:
      default: "act"
      min: "assist"
      max: "delegate"
    
    screenshot_capture:
      default: "delegate"
      min: "act"
      max: "delegate"
  
  # Override policies
  overrides:
    allow_user_overrides: true
    allow_context_overrides: true
    max_override_duration_hours: 24
    
    # Predefined contexts
    contexts:
      demo_mode:
        all_capabilities: "observe"
      
      trusted_session:
        job_apply: "act"
        email_send: "assist"
  
  # UI integration
  ui:
    show_trust_indicator: true
    show_trust_explanation: true
    allow_manual_adjustment: true
    
    # Trust level colors
    colors:
      observe: "#6b7280"   # Gray
      assist: "#3b82f6"    # Blue
      act: "#10b981"       # Green
      delegate: "#8b5cf6"  # Purple
```

---

## گام ۳-۶: (ادامه از Phase 15 قبلی)

گام‌های ۳ تا ۶ از فاز قبلی (API Client, Backend WebSocket, UI Integration, Keyboard Shortcuts) بدون تغییر عمده باقی می‌مانند. تنها تغییرات:

1. **API Client**: اضافه کردن endpoint برای Why NOT?
2. **Backend WebSocket**: اضافه کردن topic برای why_not events
3. **UI Integration**: استفاده از UIContractValidator قبل از هر action

---

## ✅ چک‌لیست تکمیل فاز

### UI Design Principles 🆕
- [ ] UI Wireframe v2 مستندسازی شده
- [ ] اصول CALMNESS، PREDICTABILITY، SAFETY VISIBILITY رعایت شده
- [ ] Progressive Disclosure در طراحی لحاظ شده
- [ ] UX Anti-patterns چک‌لیست ایجاد شده
- [ ] هیچ Anti-pattern در UI وجود ندارد

### User Onboarding 🆕
- [ ] `src/aria/ui/onboarding/__init__.py` — Onboarding module
- [ ] `src/aria/ui/onboarding/manager.py` — Onboarding state manager
- [ ] `src/aria/ui/onboarding/steps.py` — Step definitions
- [ ] `src/aria/ui/react/components/Onboarding.tsx` — React components
- [ ] `src/aria/ui/react/components/SetupWizard.tsx` — 🆕 Setup Wizard UI
- [ ] `src/aria/ui/react/components/GuidedFirstTask.tsx` — 🆕 Guided First Task
- [ ] `config/onboarding.yaml` — Onboarding configuration
- [ ] First-run detection works
- [ ] Safety intro cannot be skipped
- [ ] Setup Wizard works (step-by-step configuration)
- [ ] Guided First Task works (interactive guidance)

### Trust Calibration 🆕
- [ ] `src/aria/core/trust/__init__.py` — Trust module
- [ ] `src/aria/core/trust/calibration.py` — Trust Calibration Manager
- [ ] `config/trust.yaml` — Trust configuration
- [ ] Per-capability trust levels work
- [ ] Trust erosion on errors works
- [ ] Trust repair on success works
- [ ] Trust overrides work
- [ ] Trust history/audit works

### Data Transparency UI 🆕
- [ ] `src/aria/ui/react/components/DataTransparencyPage.tsx` — Data Transparency Page
- [ ] `src/aria/ui/react/components/DataTransparencyPage.css` — Transparency Page Styles
- [ ] `src/aria/ui/api/data_controls.py` — User Data Controls API Client
- [ ] Integration with Phase 23 (Data Governance)
- [ ] Delete my data action works
- [ ] Reset skills action works
- [ ] Revoke access action works
- [ ] Export summary action works
- [ ] Clear, non-technical language
- [ ] Non-legal, user-friendly explanations

### کد اصلی
- [ ] `src/aria/ui/contract/validator.py` — UI Contract Validator 🆕
- [ ] `src/aria/ui/websocket/manager.py` — WebSocket Manager (با contract validation)
- [ ] `src/aria/ui/websocket/handlers.py` — Message Handlers (با state ownership)
- [ ] `src/aria/ui/api/client.py` — API Client
- [ ] `src/aria/api/routes/websocket.py` — Backend WebSocket Endpoint
- [ ] `src/aria/ui/app.py` — Integration updates
- [ ] `src/aria/ui/utils/shortcuts.py` — Keyboard Shortcuts

### Config
- [ ] `config/ui.yaml` — UI configuration
- [ ] `config/ui_contract.yaml` — UI interaction contract 🆕

### تست
- [ ] `tests/unit/ui/test_contract_validator.py` 🆕
- [ ] `tests/unit/ui/test_websocket_manager.py`
- [ ] `tests/unit/ui/test_api_client.py`
- [ ] `tests/integration/test_ui_backend.py`

---

## 📎 خروجی‌های فاز

```
src/aria/ui/
├── contract/
│   ├── __init__.py
│   └── validator.py      # 🆕 UI Contract Validator
├── onboarding/           # 🆕 User Onboarding
│   ├── __init__.py
│   ├── manager.py        # Onboarding state manager
│   └── steps.py          # Step definitions
├── react/
│   └── components/
│       └── Onboarding.tsx  # 🆕 Onboarding components
├── websocket/
│   ├── __init__.py
│   ├── manager.py        # WebSocket Manager
│   └── handlers.py       # Message Handlers
├── api/
│   ├── __init__.py
│   └── client.py         # API Client
└── utils/
    └── shortcuts.py      # Keyboard Shortcuts

src/aria/core/trust/      # 🆕 Trust Calibration
├── __init__.py
└── calibration.py        # Trust Calibration Manager

src/aria/ui/react/components/  # 🆕 Data Transparency
└── DataTransparencyPage.tsx   # Data Transparency UI Page

config/
├── ui.yaml
├── ui_contract.yaml      # 🆕 Interaction contract
├── onboarding.yaml       # 🆕 Onboarding config
├── trust.yaml            # 🆕 Trust calibration config
└── data_governance.yaml  # 🆕 Data Governance config (from Phase 23)

data/
├── onboarding/           # User onboarding state storage
└── trust/                # 🆕 Trust history storage
```

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 25 | Phase 24 (UI Design Spec) | Phase 26 (Outcome Tracking), Phase 32 (Observability) |

---

## ➡️ فاز بعدی

[Phase 26: Outcome Tracking](phase-26-outcome-tracking.md)
