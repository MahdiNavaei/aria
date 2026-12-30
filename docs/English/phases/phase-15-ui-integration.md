---
title: "Phase 15: UI Integration & WebSocket"
version: v1
date: "2026-02-04"
status: pending
priority: critical
---

# Phase 15: UI Integration & WebSocket

## 🎯 Phase Goal

Fully connect **Streamlit UI** to **FastAPI Backend** via:
- **WebSocket Manager** for receiving real-time events
- **API Client** for sending commands to backend
- **HITL Integration** for human-in-the-loop
- **Keyboard Shortcuts** for power users

> ⚠️ **Critical Priority:** Without this phase, UI is display-only with no connection to Brain/Hand.

## 📋 Prerequisites and Setup

### Pre-start Checklist

```bash
# ✅ Phases 0-14 must be completed
python -c "from aria.core.brain import Brain; print('Brain OK')"
python -c "from aria.core.hand import get_hand; print('Hand OK')"
python -c "from aria.api.main import app; print('API OK')"
python -c "from aria.ui.app import main; print('UI OK')"

# ✅ Docker services must be running
docker compose ps  # redis, redpanda must be running
```

### Create folder structure

```bash
# Create new directories
mkdir -p src/aria/ui/websocket
mkdir -p src/aria/ui/api
mkdir -p src/aria/ui/hooks
mkdir -p src/aria/ui/utils

touch src/aria/ui/websocket/__init__.py
touch src/aria/ui/websocket/manager.py
touch src/aria/ui/websocket/handlers.py

touch src/aria/ui/api/__init__.py
touch src/aria/ui/api/client.py
touch src/aria/ui/api/models.py

touch src/aria/ui/utils/shortcuts.py
touch src/aria/ui/utils/state_sync.py
```

### Required Python packages

```bash
# WebSocket client
pip install websockets>=12.0
pip install aiohttp>=3.9.0

# Streamlit components
pip install streamlit-javascript>=0.1.5
pip install streamlit-autorefresh>=1.0.1
```

### Environment Variables

```bash
# Add to .env
# UI Connection
UI_WS_URL=ws://localhost:8000/ws
UI_API_URL=http://localhost:8000/api
UI_RECONNECT_INTERVAL=5000
UI_HEARTBEAT_INTERVAL=30000

# HITL Settings
HITL_TIMEOUT_SECONDS=300
HITL_AUTO_SKIP_ON_TIMEOUT=false
```

### Required config files

```yaml
# config/ui.yaml
ui:
  websocket:
    url: ${UI_WS_URL:ws://localhost:8000/ws}
    reconnect_interval_ms: ${UI_RECONNECT_INTERVAL:5000}
    heartbeat_interval_ms: ${UI_HEARTBEAT_INTERVAL:30000}
    max_reconnect_attempts: 10
    
  api:
    base_url: ${UI_API_URL:http://localhost:8000/api}
    timeout_ms: 30000
    retry_attempts: 3
    
  hitl:
    timeout_seconds: ${HITL_TIMEOUT_SECONDS:300}
    auto_skip_on_timeout: ${HITL_AUTO_SKIP_ON_TIMEOUT:false}
    show_countdown: true
    
  features:
    live_browser_view: true
    activity_log: true
    hitl_panel: true
    chat_interface: true
    keyboard_shortcuts: true
```

### Files that must exist from previous phases

```
WorkFinder/
├── src/aria/
│   ├── core/
│   │   ├── brain/          # from Phase 3
│   │   ├── hand/           # from Phase 5
│   │   └── events/         # from Phase 1
│   ├── api/
│   │   ├── main.py         # from Phase 0
│   │   └── routes/         # from previous phases
│   ├── ui/
│   │   ├── app.py          # from Phase 8
│   │   ├── pages/          # from Phase 8
│   │   ├── components/     # from Phase 8
│   │   └── i18n/           # from Phase 8
│   └── adapters/
│       ├── kafka/          # from Phase 1
│       └── redis/          # from Phase 1
├── config/
│   └── ui.yaml             # ← we create this
└── .env
```

## 🔗 Reference Projects for This Phase

| Project | Type | Purpose |
|-------|-----|--------|
| **Streamlit WebSocket** | 💡 Idea | Real-time updates in Streamlit |
| **FastAPI WebSocket** | 📚 Docs | Server-side WebSocket handling |
| **browser-use Web UI** | 💡 Idea | Live browser view integration |
| **Magentic-UI** | 💡 Idea | HITL panel patterns |

---

## Step ۱: WebSocket Manager (UI Side)

### Description
Manage WebSocket connection from UI to receive real-time events from Backend.

### Tasks
1. WebSocketManager class
2. Auto-reconnect logic
3. Message parsing and routing
4. Heartbeat mechanism

### Codex Prompt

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
        self._heartbeat_task: asyncio.Task | None = None
        self._receive_task: asyncio.Task | None = None
        
        # State change callbacks
        self._on_state_change: list[Callable[[ConnectionState], None]] = []
    
    @property
    def state(self) -> ConnectionState:
        """Current connection state."""
        return self._state
    
    @property
    def is_connected(self) -> bool:
        """Check if connected."""
        return self._state == ConnectionState.CONNECTED
    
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
        """
        Establish WebSocket connection.
        
        Returns:
            True if connected successfully
        """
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
        
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
        if self._receive_task:
            self._receive_task.cancel()
        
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
        
        # Exponential backoff: 5s, 10s, 20s, 40s...
        wait_time = self.reconnect_interval * (2 ** (self._reconnect_count - 1))
        wait_time = min(wait_time, 60)  # Max 60 seconds
        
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
        
        Args:
            message_type: Type of message (command, chat, hitl_response, etc.)
            data: Message payload
        
        Returns:
            True if sent successfully
        """
        if not self.is_connected:
            logger.warning("Cannot send: not connected")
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
    
    # Convenience methods for common message types
    
    async def send_command(self, command: str, goal: str | None = None) -> bool:
        """Send command (start, pause, resume, stop)."""
        data = {"command": command}
        if goal:
            data["goal"] = goal
        return await self.send("command", data)
    
    async def send_chat(self, content: str) -> bool:
        """Send chat message."""
        return await self.send("chat", {"content": content})
    
    async def send_hitl_response(
        self,
        request_id: str,
        action: str,
        data: dict[str, Any] | None = None
    ) -> bool:
        """Send HITL response."""
        return await self.send("hitl_response", {
            "request_id": request_id,
            "action": action,
            "data": data or {}
        })
    
    async def send_click(
        self,
        x: int,
        y: int,
        semantic_label: str | None = None
    ) -> bool:
        """Send click action for learning."""
        return await self.send("click", {
            "x": x,
            "y": y,
            "semantic_label": semantic_label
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

Also update src/aria/ui/websocket/__init__.py:

```python
from .manager import (
    WebSocketManager,
    WSMessage,
    WSMessageType,
    ConnectionState,
    get_ws_manager,
    cleanup_ws_manager,
)

__all__ = [
    "WebSocketManager",
    "WSMessage",
    "WSMessageType",
    "ConnectionState",
    "get_ws_manager",
    "cleanup_ws_manager",
]
```

Create tests/unit/ui/test_websocket_manager.py with tests for:
- Connection establishment
- Auto-reconnect logic
- Message parsing
- Handler registration and dispatch
- State change callbacks
```

---

## Step ۲: WebSocket Handlers

### Description
Different handlers for processing messages received from WebSocket.

### Tasks
1. Screenshot handler
2. Execution handler
3. HITL request handler
4. Status handler

### Codex Prompt

```
Create WebSocket handlers for ARIA UI in src/aria/ui/websocket/handlers.py:

Reference: Docs/Persian/ui-design.md sections 3 and 6

These handlers process incoming WebSocket messages and update UI state.

```python
"""
WebSocket message handlers for ARIA UI.

Each handler processes a specific message type and updates the UI state.

Message Types:
- screenshot: Update live browser view
- execution: Add to activity log
- observation: Update current page info
- plan: Update step panel
- hitl_request: Show HITL panel
- status: Update header status
- chat: Add assistant message
- error: Show error notification
"""

from datetime import datetime
from typing import Any
import base64

import streamlit as st

from aria.ui.websocket.manager import WSMessage, WSMessageType
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class UIStateKeys:
    """Streamlit session state keys."""
    SCREENSHOT = "live_screenshot"
    SCREENSHOT_URL = "live_screenshot_url"
    ACTIVITY_LOG = "activity_log"
    CURRENT_STEP = "current_step"
    TOTAL_STEPS = "total_steps"
    AGENT_STATUS = "agent_status"
    HITL_REQUEST = "hitl_request"
    CHAT_MESSAGES = "chat_messages"
    CURRENT_URL = "current_url"
    PAGE_SIGNATURE = "page_signature"
    BLOCKERS = "blockers"
    ERROR_MESSAGE = "error_message"


def init_ui_state() -> None:
    """Initialize UI state with defaults."""
    defaults = {
        UIStateKeys.SCREENSHOT: None,
        UIStateKeys.SCREENSHOT_URL: "",
        UIStateKeys.ACTIVITY_LOG: [],
        UIStateKeys.CURRENT_STEP: 0,
        UIStateKeys.TOTAL_STEPS: 0,
        UIStateKeys.AGENT_STATUS: "idle",
        UIStateKeys.HITL_REQUEST: None,
        UIStateKeys.CHAT_MESSAGES: [],
        UIStateKeys.CURRENT_URL: "",
        UIStateKeys.PAGE_SIGNATURE: "",
        UIStateKeys.BLOCKERS: [],
        UIStateKeys.ERROR_MESSAGE: None,
    }
    
    for key, default in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default


async def handle_screenshot(message: WSMessage) -> None:
    """
    Handle screenshot message.
    
    Updates live browser view with new screenshot.
    
    Data:
        base64: Base64 encoded image
        url: Current page URL
        timestamp: When screenshot was taken
    """
    data = message.data
    
    try:
        # Decode base64 image
        image_data = base64.b64decode(data["base64"])
        
        # Update session state
        st.session_state[UIStateKeys.SCREENSHOT] = image_data
        st.session_state[UIStateKeys.SCREENSHOT_URL] = data.get("url", "")
        
        logger.debug("Screenshot updated", url=data.get("url"))
        
    except Exception as e:
        logger.error("Error handling screenshot", error=str(e))


async def handle_execution(message: WSMessage) -> None:
    """
    Handle execution event.
    
    Adds entry to activity log.
    
    Data:
        execution_id: Unique execution ID
        capability: Capability that was executed
        success: Whether execution succeeded
        error: Error details if failed
        duration_ms: Execution duration
    """
    data = message.data
    
    # Create log entry
    entry = {
        "timestamp": message.timestamp.strftime("%H:%M:%S"),
        "capability": data.get("capability", "unknown"),
        "success": data.get("success", False),
        "error": data.get("error"),
        "duration_ms": data.get("duration_ms", 0),
        "icon": "✓" if data.get("success") else "✗",
    }
    
    # Add to activity log (keep last 100 entries)
    log = st.session_state.get(UIStateKeys.ACTIVITY_LOG, [])
    log.append(entry)
    st.session_state[UIStateKeys.ACTIVITY_LOG] = log[-100:]
    
    logger.debug("Execution logged", capability=entry["capability"], success=entry["success"])


async def handle_observation(message: WSMessage) -> None:
    """
    Handle observation event.
    
    Updates current page information.
    
    Data:
        current_url: Current page URL
        page_signature: Page signature for matching
        blockers: Detected blockers (captcha, login, etc.)
        screenshot_ref: Reference to screenshot
    """
    data = message.data
    
    st.session_state[UIStateKeys.CURRENT_URL] = data.get("current_url", "")
    st.session_state[UIStateKeys.PAGE_SIGNATURE] = data.get("page_signature", "")
    st.session_state[UIStateKeys.BLOCKERS] = data.get("blockers", [])
    
    logger.debug("Observation updated", url=data.get("current_url"))


async def handle_plan(message: WSMessage) -> None:
    """
    Handle plan event.
    
    Updates step panel with current plan progress.
    
    Data:
        plan_id: Plan identifier
        total_steps: Total number of steps
        current_step_index: Current step (0-based)
        current_capability: Current capability name
        steps: List of all steps with status
    """
    data = message.data
    
    st.session_state[UIStateKeys.CURRENT_STEP] = data.get("current_step_index", 0) + 1
    st.session_state[UIStateKeys.TOTAL_STEPS] = data.get("total_steps", 0)
    
    # Store full plan for step panel
    if "steps" in data:
        st.session_state["plan_steps"] = data["steps"]
    
    logger.debug(
        "Plan updated",
        step=st.session_state[UIStateKeys.CURRENT_STEP],
        total=st.session_state[UIStateKeys.TOTAL_STEPS]
    )


async def handle_hitl_request(message: WSMessage) -> None:
    """
    Handle HITL request.
    
    Shows HITL panel requesting user action.
    
    Data:
        request_id: Unique request ID
        request_type: Type (captcha, login, confirm_submit, etc.)
        message: Message to show user
        options: Available actions
        timeout_seconds: Time before auto-skip
        screenshot_ref: Screenshot for context
    """
    data = message.data
    
    st.session_state[UIStateKeys.HITL_REQUEST] = {
        "request_id": data.get("request_id"),
        "type": data.get("request_type"),
        "message": data.get("message", "Agent needs your help"),
        "options": data.get("options", ["done", "skip", "abort"]),
        "timeout": data.get("timeout_seconds", 300),
        "received_at": datetime.utcnow(),
    }
    
    # Update status to waiting
    st.session_state[UIStateKeys.AGENT_STATUS] = "waiting_human"
    
    logger.info("HITL request received", type=data.get("request_type"))


async def handle_status(message: WSMessage) -> None:
    """
    Handle status update.
    
    Updates agent status in header.
    
    Data:
        status: Current status (idle, running, paused, waiting_human, error)
        step: Current step number
        total_steps: Total steps in plan
        domain: Current domain (job_apply, cursor, desktop)
    """
    data = message.data
    
    st.session_state[UIStateKeys.AGENT_STATUS] = data.get("status", "idle")
    
    if "step" in data:
        st.session_state[UIStateKeys.CURRENT_STEP] = data["step"]
    if "total_steps" in data:
        st.session_state[UIStateKeys.TOTAL_STEPS] = data["total_steps"]
    if "domain" in data:
        st.session_state["current_domain"] = data["domain"]
    
    logger.debug("Status updated", status=data.get("status"))


async def handle_chat(message: WSMessage) -> None:
    """
    Handle chat message from assistant.
    
    Adds message to chat history.
    
    Data:
        role: Always "assistant"
        content: Message content
    """
    data = message.data
    
    chat_entry = {
        "role": data.get("role", "assistant"),
        "content": data.get("content", ""),
        "timestamp": message.timestamp.strftime("%H:%M:%S"),
    }
    
    messages = st.session_state.get(UIStateKeys.CHAT_MESSAGES, [])
    messages.append(chat_entry)
    st.session_state[UIStateKeys.CHAT_MESSAGES] = messages[-50:]  # Keep last 50
    
    logger.debug("Chat message received")


async def handle_error(message: WSMessage) -> None:
    """
    Handle error message.
    
    Shows error notification to user.
    
    Data:
        code: Error code
        message: Error message
        recoverable: Whether error is recoverable
    """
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
}


def register_all_handlers(ws_manager) -> None:
    """Register all handlers with WebSocket manager."""
    for message_type, handler in HANDLERS.items():
        ws_manager.on(message_type, handler)
```
```

---

## Step ۳: API Client

### Description
HTTP client for sending requests to Backend API.

### Tasks
1. AsyncAPIClient class
2. Task management endpoints
3. Session management endpoints
4. HITL response endpoint

### Codex Prompt

```
Create API Client for ARIA UI in src/aria/ui/api/client.py:

Reference: Docs/Persian/ui-design.md and api structure

The API Client handles HTTP requests from UI to Backend.

```python
"""
API Client for ARIA UI.

Provides async HTTP client for communicating with Backend API.

Endpoints:
- POST /api/tasks - Start new task
- GET /api/tasks/{task_id} - Get task status
- POST /api/sessions - Create session
- GET /api/sessions/{session_id} - Get session
- PATCH /api/sessions/{session_id} - Update session (pause/resume)
- DELETE /api/sessions/{session_id} - End session
- POST /api/hitl/{request_id}/respond - Respond to HITL request
"""

import asyncio
from typing import Any
from dataclasses import dataclass
from enum import Enum

import httpx

from aria.config import get_settings
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class TaskCommand(str, Enum):
    """Task commands."""
    START = "start"
    PAUSE = "pause"
    RESUME = "resume"
    STOP = "stop"


class HITLAction(str, Enum):
    """HITL response actions."""
    DONE = "done"
    SKIP = "skip"
    ABORT = "abort"
    RETRY = "retry"


@dataclass
class APIResponse:
    """Standardized API response."""
    success: bool
    data: dict[str, Any] | None
    error: str | None
    status_code: int


class AsyncAPIClient:
    """
    Async HTTP client for ARIA Backend API.
    
    Features:
    - Retry logic with exponential backoff
    - Timeout handling
    - Error normalization
    """
    
    def __init__(
        self,
        base_url: str | None = None,
        timeout: float | None = None
    ):
        settings = get_settings()
        self.base_url = base_url or settings.ui.api.base_url
        self.timeout = timeout or (settings.ui.api.timeout_ms / 1000)
        self.retry_attempts = settings.ui.api.retry_attempts
        
        self._client: httpx.AsyncClient | None = None
    
    async def __aenter__(self) -> "AsyncAPIClient":
        """Context manager entry."""
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout
        )
        return self
    
    async def __aexit__(self, *args) -> None:
        """Context manager exit."""
        if self._client:
            await self._client.aclose()
    
    async def _request(
        self,
        method: str,
        path: str,
        **kwargs
    ) -> APIResponse:
        """Make HTTP request with retry logic."""
        if not self._client:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout
            )
        
        last_error = None
        
        for attempt in range(self.retry_attempts):
            try:
                response = await self._client.request(method, path, **kwargs)
                
                if response.status_code >= 500:
                    # Server error, retry
                    last_error = f"Server error: {response.status_code}"
                    await asyncio.sleep(2 ** attempt)
                    continue
                
                # Parse response
                try:
                    data = response.json()
                except Exception:
                    data = {"raw": response.text}
                
                if response.is_success:
                    return APIResponse(
                        success=True,
                        data=data,
                        error=None,
                        status_code=response.status_code
                    )
                else:
                    return APIResponse(
                        success=False,
                        data=None,
                        error=data.get("detail", str(data)),
                        status_code=response.status_code
                    )
                    
            except httpx.TimeoutException:
                last_error = "Request timeout"
                await asyncio.sleep(2 ** attempt)
                
            except httpx.ConnectError:
                last_error = "Connection failed"
                await asyncio.sleep(2 ** attempt)
                
            except Exception as e:
                last_error = str(e)
                break
        
        return APIResponse(
            success=False,
            data=None,
            error=last_error,
            status_code=0
        )
    
    # ===== Task Endpoints =====
    
    async def start_task(
        self,
        goal: str,
        domain: str = "job_apply",
        profile_id: str | None = None
    ) -> APIResponse:
        """
        Start a new task.
        
        Args:
            goal: Task goal description
            domain: Domain (job_apply, cursor, desktop)
            profile_id: Optional profile ID
        
        Returns:
            APIResponse with task_id and session_id
        """
        return await self._request(
            "POST",
            "/tasks",
            json={
                "goal": goal,
                "domain": domain,
                "profile_id": profile_id
            }
        )
    
    async def get_task(self, task_id: str) -> APIResponse:
        """Get task status."""
        return await self._request("GET", f"/tasks/{task_id}")
    
    async def cancel_task(self, task_id: str) -> APIResponse:
        """Cancel a running task."""
        return await self._request("DELETE", f"/tasks/{task_id}")
    
    # ===== Session Endpoints =====
    
    async def create_session(
        self,
        domain: str = "job_apply"
    ) -> APIResponse:
        """
        Create new session.
        
        Returns:
            APIResponse with session_id
        """
        return await self._request(
            "POST",
            "/sessions",
            json={"domain": domain}
        )
    
    async def get_session(self, session_id: str) -> APIResponse:
        """Get session details."""
        return await self._request("GET", f"/sessions/{session_id}")
    
    async def pause_session(self, session_id: str) -> APIResponse:
        """Pause running session."""
        return await self._request(
            "PATCH",
            f"/sessions/{session_id}",
            json={"command": "pause"}
        )
    
    async def resume_session(self, session_id: str) -> APIResponse:
        """Resume paused session."""
        return await self._request(
            "PATCH",
            f"/sessions/{session_id}",
            json={"command": "resume"}
        )
    
    async def stop_session(self, session_id: str) -> APIResponse:
        """Stop and end session."""
        return await self._request("DELETE", f"/sessions/{session_id}")
    
    # ===== HITL Endpoints =====
    
    async def respond_to_hitl(
        self,
        request_id: str,
        action: HITLAction | str,
        data: dict[str, Any] | None = None
    ) -> APIResponse:
        """
        Respond to HITL request.
        
        Args:
            request_id: HITL request ID
            action: Response action (done, skip, abort, retry)
            data: Additional data (e.g., coordinates for click)
        
        Returns:
            APIResponse
        """
        if isinstance(action, HITLAction):
            action = action.value
        
        return await self._request(
            "POST",
            f"/hitl/{request_id}/respond",
            json={
                "action": action,
                "data": data or {}
            }
        )
    
    # ===== Health Check =====
    
    async def health_check(self) -> APIResponse:
        """Check API health."""
        return await self._request("GET", "/health")
    
    # ===== Chat Endpoint =====
    
    async def send_chat(
        self,
        session_id: str,
        message: str
    ) -> APIResponse:
        """
        Send chat message.
        
        Args:
            session_id: Session ID
            message: User message
        
        Returns:
            APIResponse with assistant reply
        """
        return await self._request(
            "POST",
            f"/sessions/{session_id}/chat",
            json={"message": message}
        )


# Singleton
_client: AsyncAPIClient | None = None


def get_api_client() -> AsyncAPIClient:
    """Get API client singleton."""
    global _client
    if _client is None:
        _client = AsyncAPIClient()
    return _client


async def close_api_client() -> None:
    """Close API client."""
    global _client
    if _client and _client._client:
        await _client._client.aclose()
        _client = None
```

Also create src/aria/ui/api/__init__.py:

```python
from .client import (
    AsyncAPIClient,
    APIResponse,
    TaskCommand,
    HITLAction,
    get_api_client,
    close_api_client,
)

__all__ = [
    "AsyncAPIClient",
    "APIResponse",
    "TaskCommand",
    "HITLAction",
    "get_api_client",
    "close_api_client",
]
```
```

---

## Step ۴: Backend WebSocket Endpoint

### Description
WebSocket endpoint in FastAPI for sending events to UI.

### Tasks
1. WebSocket endpoint in API
2. Session management
3. Kafka consumer for events
4. Message broadcasting

### Codex Prompt

```
Create WebSocket endpoint for ARIA API in src/aria/api/routes/websocket.py:

Reference: Docs/Persian/ui-design.md section 6

The WebSocket endpoint streams events from Kafka to connected UI clients.

```python
"""
WebSocket endpoint for ARIA API.

Streams events from Kafka to UI clients.

Endpoints:
- wss://host:port/ws/session/{session_id} (TLS for remote connections; plaintext is restricted to local loopback)

Features:
- Per-session event filtering
- Heartbeat for connection health
- Graceful disconnect handling
"""

import asyncio
import json
from datetime import datetime
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from aiokafka import AIOKafkaConsumer

from aria.config import get_settings
from aria.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


class ConnectionManager:
    """Manages WebSocket connections per session."""
    
    def __init__(self):
        # session_id -> WebSocket
        self.active_connections: dict[str, WebSocket] = {}
        # session_id -> Kafka consumer task
        self.consumer_tasks: dict[str, asyncio.Task] = {}
    
    async def connect(self, session_id: str, websocket: WebSocket) -> None:
        """Accept connection and start streaming."""
        await websocket.accept()
        self.active_connections[session_id] = websocket
        
        # Start Kafka consumer for this session
        task = asyncio.create_task(
            self._stream_events(session_id, websocket)
        )
        self.consumer_tasks[session_id] = task
        
        logger.info("WebSocket connected", session_id=session_id)
    
    async def disconnect(self, session_id: str) -> None:
        """Cleanup on disconnect."""
        # Cancel consumer task
        if session_id in self.consumer_tasks:
            self.consumer_tasks[session_id].cancel()
            del self.consumer_tasks[session_id]
        
        # Remove connection
        if session_id in self.active_connections:
            del self.active_connections[session_id]
        
        logger.info("WebSocket disconnected", session_id=session_id)
    
    async def send_message(
        self,
        session_id: str,
        message_type: str,
        data: dict[str, Any]
    ) -> bool:
        """Send message to specific session."""
        websocket = self.active_connections.get(session_id)
        if not websocket:
            return False
        
        try:
            await websocket.send_json({
                "type": message_type,
                "data": data,
                "timestamp": datetime.utcnow().isoformat()
            })
            return True
        except Exception as e:
            logger.error("Error sending message", error=str(e), session_id=session_id)
            return False
    
    async def _stream_events(
        self,
        session_id: str,
        websocket: WebSocket
    ) -> None:
        """Stream Kafka events to WebSocket."""
        settings = get_settings()
        
        consumer = AIOKafkaConsumer(
            "agent.plan.v1",
            "hand.execution.v1",
            "hand.observation.v1",
            "agent.error.v1",
            bootstrap_servers=settings.kafka.bootstrap_servers,
            group_id=f"ui-ws-{session_id}",
            auto_offset_reset="latest",
            enable_auto_commit=True
        )
        
        try:
            await consumer.start()
            logger.info("Kafka consumer started", session_id=session_id)
            
            async for message in consumer:
                try:
                    event = json.loads(message.value.decode())
                    
                    # Filter by session
                    if event.get("session_id") != session_id:
                        continue
                    
                    # Map topic to UI message type
                    ui_message = self._map_to_ui_message(
                        message.topic,
                        event
                    )
                    
                    if ui_message:
                        await websocket.send_json(ui_message)
                        
                except json.JSONDecodeError:
                    logger.error("Invalid JSON in Kafka message")
                except Exception as e:
                    logger.error("Error processing event", error=str(e))
                    
        except asyncio.CancelledError:
            logger.info("Consumer cancelled", session_id=session_id)
        finally:
            await consumer.stop()
    
    def _map_to_ui_message(
        self,
        topic: str,
        event: dict[str, Any]
    ) -> dict[str, Any] | None:
        """Map Kafka event to UI message format."""
        topic_to_type = {
            "agent.plan.v1": "plan",
            "hand.execution.v1": "execution",
            "hand.observation.v1": "observation",
            "agent.error.v1": "error",
        }
        
        message_type = topic_to_type.get(topic)
        if not message_type:
            return None
        
        # Extract relevant data based on type
        if message_type == "plan":
            data = {
                "plan_id": event.get("plan_id"),
                "total_steps": event.get("total_steps"),
                "current_step_index": event.get("current_step_index", 0),
                "steps": event.get("steps", [])
            }
        elif message_type == "execution":
            data = {
                "execution_id": event.get("execution_id"),
                "capability": event.get("capability"),
                "success": event.get("success"),
                "error": event.get("error"),
                "duration_ms": event.get("duration_ms")
            }
        elif message_type == "observation":
            data = {
                "current_url": event.get("current_url"),
                "page_signature": event.get("page_signature"),
                "blockers": event.get("blockers", []),
                "screenshot_ref": event.get("screenshot_ref")
            }
        elif message_type == "error":
            data = {
                "code": event.get("error", {}).get("code"),
                "message": event.get("error", {}).get("message"),
                "recoverable": event.get("error", {}).get("recoverable", False)
            }
        else:
            data = event
        
        return {
            "type": message_type,
            "data": data,
            "timestamp": event.get("produced_at", datetime.utcnow().isoformat())
        }


# Global manager
manager = ConnectionManager()


@router.websocket("/ws/session/{session_id}")
async def websocket_session(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint for session events.
    
    Streams:
    - plan: Current plan and step updates
    - execution: Capability execution results
    - observation: Page observations
    - error: Error events
    - screenshot: Live browser screenshots
    - hitl_request: HITL requests
    - status: Agent status updates
    """
    await manager.connect(session_id, websocket)
    
    try:
        while True:
            # Receive messages from client
            data = await websocket.receive_json()
            
            message_type = data.get("type")
            payload = data.get("data", {})
            
            if message_type == "command":
                await handle_command(session_id, payload)
            elif message_type == "chat":
                await handle_chat(session_id, payload)
            elif message_type == "hitl_response":
                await handle_hitl_response(session_id, payload)
            elif message_type == "click":
                await handle_click(session_id, payload)
            elif message_type == "ping":
                await websocket.send_json({"type": "pong"})
            else:
                logger.warning("Unknown message type", type=message_type)
                
    except WebSocketDisconnect:
        await manager.disconnect(session_id)
    except Exception as e:
        logger.error("WebSocket error", error=str(e), session_id=session_id)
        await manager.disconnect(session_id)


async def handle_command(session_id: str, payload: dict) -> None:
    """Handle command from UI."""
    from aria.adapters.kafka import get_event_bus
    
    command = payload.get("command")
    goal = payload.get("goal")
    
    event_bus = get_event_bus()
    
    if command == "start":
        await event_bus.publish("agent.command.v1", {
            "command": "start",
            "session_id": session_id,
            "goal": goal,
            "produced_at": datetime.utcnow().isoformat()
        })
    elif command == "pause":
        await event_bus.publish("agent.command.v1", {
            "command": "pause",
            "session_id": session_id,
            "produced_at": datetime.utcnow().isoformat()
        })
    elif command == "resume":
        await event_bus.publish("agent.command.v1", {
            "command": "resume",
            "session_id": session_id,
            "produced_at": datetime.utcnow().isoformat()
        })
    elif command == "stop":
        await event_bus.publish("agent.command.v1", {
            "command": "stop",
            "session_id": session_id,
            "produced_at": datetime.utcnow().isoformat()
        })


async def handle_chat(session_id: str, payload: dict) -> None:
    """Handle chat message from UI."""
    # TODO: Route to Brain for processing
    content = payload.get("content", "")
    logger.info("Chat received", session_id=session_id, content=content[:50])


async def handle_hitl_response(session_id: str, payload: dict) -> None:
    """Handle HITL response from UI."""
    from aria.adapters.kafka import get_event_bus
    
    event_bus = get_event_bus()
    
    await event_bus.publish("human.action.v1", {
        "session_id": session_id,
        "action_type": "hitl_response",
        "request_id": payload.get("request_id"),
        "action": payload.get("action"),
        "data": payload.get("data", {}),
        "produced_at": datetime.utcnow().isoformat()
    })


async def handle_click(session_id: str, payload: dict) -> None:
    """Handle click action from UI (for learning)."""
    from aria.adapters.kafka import get_event_bus
    
    event_bus = get_event_bus()
    
    await event_bus.publish("human.action.v1", {
        "session_id": session_id,
        "action_type": "click",
        "coordinates": {"x": payload.get("x"), "y": payload.get("y")},
        "semantic_label": payload.get("semantic_label"),
        "produced_at": datetime.utcnow().isoformat()
    })


# Screenshot streaming task
async def start_screenshot_stream(
    session_id: str,
    page,
    interval_ms: int = 500
) -> None:
    """Stream screenshots to WebSocket."""
    while session_id in manager.active_connections:
        try:
            screenshot = await page.screenshot(
                type="jpeg",
                quality=70,
                full_page=False
            )
            
            import base64
            screenshot_b64 = base64.b64encode(screenshot).decode()
            
            await manager.send_message(session_id, "screenshot", {
                "base64": screenshot_b64,
                "url": page.url,
                "timestamp": datetime.utcnow().isoformat()
            })
            
        except Exception as e:
            logger.debug("Screenshot error", error=str(e))
        
        await asyncio.sleep(interval_ms / 1000)
```

Add to src/aria/api/main.py:

```python
from aria.api.routes.websocket import router as ws_router

app.include_router(ws_router, tags=["websocket"])
```
```

---

## Step 5: UI Integration in app.py

### Description
Integrate WebSocket and API Client in Streamlit app.

### Tasks
1. WebSocket connection on startup
2. Use API Client for commands
3. Update handlers for state management
4. Error handling

### Codex Prompt

```
Update ARIA UI app.py to integrate WebSocket and API Client in src/aria/ui/app.py:

Reference: Existing app.py structure and new websocket/api modules

Add WebSocket connection and API client integration.

Key changes:
1. Initialize WebSocket connection on session start
2. Use API client for task commands
3. Update UI state from WebSocket messages
4. Handle connection errors gracefully

```python
# Add to imports at top of app.py
import asyncio
from aria.ui.websocket import get_ws_manager, register_all_handlers, cleanup_ws_manager
from aria.ui.websocket.handlers import init_ui_state, UIStateKeys
from aria.ui.api import get_api_client, close_api_client

# Add after session_state initialization
def init_backend_connection():
    """Initialize WebSocket and API connection."""
    if "session_id" not in st.session_state:
        st.session_state.session_id = f"sess_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    if "ws_connected" not in st.session_state:
        st.session_state.ws_connected = False
    
    if "backend_error" not in st.session_state:
        st.session_state.backend_error = None
    
    # Initialize UI state
    init_ui_state()


async def connect_websocket():
    """Connect to WebSocket and start receiving."""
    session_id = st.session_state.session_id
    ws_manager = get_ws_manager(session_id)
    
    # Register handlers
    register_all_handlers(ws_manager)
    
    # Register state change callback
    def on_state_change(state):
        st.session_state.ws_connected = state.value == "connected"
        if state.value == "failed":
            st.session_state.backend_error = "WebSocket connection failed"
    
    ws_manager.on_state_change(on_state_change)
    
    # Connect
    connected = await ws_manager.connect()
    st.session_state.ws_connected = connected
    
    if connected:
        # Start receiving in background
        asyncio.create_task(ws_manager.start_receiving())
    
    return connected


async def _handle_start_async():
    """Start task via API."""
    goal = st.session_state.get("goal_input", "")
    if not goal:
        st.warning("Please enter a goal first")
        return
    
    api_client = get_api_client()
    response = await api_client.start_task(
        goal=goal,
        domain="job_apply"
    )
    
    if response.success:
        st.session_state.task_id = response.data.get("task_id")
        st.session_state[UIStateKeys.AGENT_STATUS] = "running"
        st.success("Task started!")
    else:
        st.error(f"Failed to start task: {response.error}")


async def _handle_pause_async():
    """Pause session via API."""
    session_id = st.session_state.session_id
    api_client = get_api_client()
    
    response = await api_client.pause_session(session_id)
    
    if response.success:
        st.session_state[UIStateKeys.AGENT_STATUS] = "paused"
    else:
        st.error(f"Failed to pause: {response.error}")


async def _handle_resume_async():
    """Resume session via API."""
    session_id = st.session_state.session_id
    api_client = get_api_client()
    
    response = await api_client.resume_session(session_id)
    
    if response.success:
        st.session_state[UIStateKeys.AGENT_STATUS] = "running"
    else:
        st.error(f"Failed to resume: {response.error}")


async def _handle_stop_async():
    """Stop session via API."""
    session_id = st.session_state.session_id
    api_client = get_api_client()
    
    response = await api_client.stop_session(session_id)
    
    if response.success:
        st.session_state[UIStateKeys.AGENT_STATUS] = "idle"
        cleanup_ws_manager(session_id)
    else:
        st.error(f"Failed to stop: {response.error}")


async def _handle_hitl_response_async(action: str):
    """Send HITL response via API."""
    hitl_request = st.session_state.get(UIStateKeys.HITL_REQUEST)
    if not hitl_request:
        return
    
    api_client = get_api_client()
    
    response = await api_client.respond_to_hitl(
        request_id=hitl_request["request_id"],
        action=action
    )
    
    if response.success:
        st.session_state[UIStateKeys.HITL_REQUEST] = None
        if action != "abort":
            st.session_state[UIStateKeys.AGENT_STATUS] = "running"
    else:
        st.error(f"Failed to send response: {response.error}")


# Sync wrappers for Streamlit
def _handle_start():
    asyncio.run(_handle_start_async())

def _handle_pause():
    asyncio.run(_handle_pause_async())

def _handle_resume():
    asyncio.run(_handle_resume_async())

def _handle_stop():
    asyncio.run(_handle_stop_async())

def _handle_hitl_done():
    asyncio.run(_handle_hitl_response_async("done"))

def _handle_hitl_skip():
    asyncio.run(_handle_hitl_response_async("skip"))

def _handle_hitl_abort():
    asyncio.run(_handle_hitl_response_async("abort"))


# Update connection status indicator in header
def render_connection_status():
    """Render WebSocket connection status."""
    if st.session_state.get("ws_connected"):
        st.markdown("🟢 Connected")
    else:
        st.markdown("🔴 Disconnected")
        if st.button("Reconnect"):
            asyncio.run(connect_websocket())


# Add to main() function after init
def main():
    # ... existing code ...
    
    # Initialize backend connection
    init_backend_connection()
    
    # Try to connect WebSocket on first load
    if not st.session_state.get("ws_init_attempted"):
        st.session_state.ws_init_attempted = True
        asyncio.run(connect_websocket())
    
    # ... rest of existing code ...
```

The full integration should:
1. Connect WebSocket when UI loads
2. Update all UI components from WebSocket messages
3. Use API client for all commands (start, pause, resume, stop)
4. Handle HITL requests and responses
5. Show connection status in header
6. Handle reconnection gracefully
```

---

## Step ۶: Keyboard Shortcuts

### Description
Implement keyboard shortcuts for power users.

### Tasks
1. KeyboardShortcutManager
2. JavaScript event listeners
3. Streamlit integration
4. Help modal

### Codex Prompt

```
Create Keyboard Shortcuts for ARIA UI in src/aria/ui/utils/shortcuts.py:

Reference: Docs/Persian/ui-design.md section 8.2

Implement keyboard shortcuts for common actions.

```python
"""
Keyboard Shortcuts for ARIA UI.

Shortcuts:
- Space: Pause/Resume
- Escape: Stop task or cancel HITL
- Ctrl+Enter: Send chat message
- Ctrl+Shift+V: Toggle voice input
- F11: Toggle fullscreen
- Ctrl+H: Show help modal
- Ctrl+S: Save session (placeholder)
"""

import streamlit as st
import streamlit.components.v1 as components


SHORTCUT_MAP = {
    "Space": "pause_resume",
    "Escape": "stop_or_cancel",
    "Ctrl+Enter": "send_chat",
    "Ctrl+Shift+V": "toggle_voice",
    "F11": "toggle_fullscreen",
    "Ctrl+H": "show_help",
    "Ctrl+S": "save_session",
}


SHORTCUT_DESCRIPTIONS = {
    "Space": "Pause/Resume task",
    "Escape": "Stop task or cancel HITL",
    "Ctrl+Enter": "Send chat message",
    "Ctrl+Shift+V": "Toggle voice input",
    "F11": "Toggle fullscreen",
    "Ctrl+H": "Show keyboard shortcuts",
    "Ctrl+S": "Save current session",
}


def render_keyboard_shortcuts_js() -> None:
    """
    Inject JavaScript for keyboard shortcuts.
    
    This creates a hidden component that listens for key events
    and updates Streamlit session state.
    """
    js_code = """
    <script>
    // Keyboard shortcut handler for ARIA UI
    (function() {
        // Prevent multiple initializations
        if (window.ariaShortcutsInitialized) return;
        window.ariaShortcutsInitialized = true;
        
        document.addEventListener('keydown', function(e) {
            // Build key combo string
            let combo = '';
            if (e.ctrlKey) combo += 'Ctrl+';
            if (e.shiftKey) combo += 'Shift+';
            if (e.altKey) combo += 'Alt+';
            
            // Handle special keys
            if (e.key === ' ') combo += 'Space';
            else if (e.key === 'Escape') combo += 'Escape';
            else if (e.key === 'Enter') combo += 'Enter';
            else if (e.key === 'F11') combo = 'F11';
            else if (e.key.length === 1) combo += e.key.toUpperCase();
            else combo += e.key;
            
            // Check if it's a registered shortcut
            const shortcuts = {
                'Space': 'pause_resume',
                'Escape': 'stop_or_cancel',
                'Ctrl+Enter': 'send_chat',
                'Ctrl+Shift+V': 'toggle_voice',
                'F11': 'toggle_fullscreen',
                'Ctrl+H': 'show_help',
                'Ctrl+S': 'save_session'
            };
            
            if (shortcuts[combo]) {
                e.preventDefault();
                
                // Send to Streamlit via query params (workaround)
                const url = new URL(window.location);
                url.searchParams.set('shortcut', shortcuts[combo]);
                url.searchParams.set('ts', Date.now());
                window.history.replaceState({}, '', url);
                
                // Trigger Streamlit rerun
                window.parent.postMessage({
                    type: 'streamlit:componentValue',
                    data: shortcuts[combo]
                }, '*');
            }
        });
        
        console.log('ARIA keyboard shortcuts initialized');
    })();
    </script>
    """
    
    components.html(js_code, height=0, width=0)


def handle_keyboard_shortcut() -> str | None:
    """
    Check for keyboard shortcut and return action.
    
    Returns:
        Action string if shortcut was pressed, None otherwise
    """
    # Check query params for shortcut
    params = st.query_params
    shortcut = params.get("shortcut")
    
    if shortcut:
        # Clear the shortcut param
        del params["shortcut"]
        if "ts" in params:
            del params["ts"]
        return shortcut
    
    return None


def process_shortcut_action(action: str) -> None:
    """
    Process keyboard shortcut action.
    
    Args:
        action: Action string from shortcut
    """
    from aria.ui.websocket.handlers import UIStateKeys
    
    if action == "pause_resume":
        status = st.session_state.get(UIStateKeys.AGENT_STATUS, "idle")
        if status == "running":
            st.session_state.shortcut_action = "pause"
        elif status == "paused":
            st.session_state.shortcut_action = "resume"
    
    elif action == "stop_or_cancel":
        hitl_request = st.session_state.get(UIStateKeys.HITL_REQUEST)
        if hitl_request:
            st.session_state.shortcut_action = "cancel_hitl"
        else:
            st.session_state.shortcut_action = "stop"
    
    elif action == "send_chat":
        st.session_state.shortcut_action = "send_chat"
    
    elif action == "toggle_voice":
        current = st.session_state.get("voice_enabled", False)
        st.session_state.voice_enabled = not current
    
    elif action == "toggle_fullscreen":
        # Browser handles F11 natively
        pass
    
    elif action == "show_help":
        st.session_state.show_shortcuts_modal = True
    
    elif action == "save_session":
        st.session_state.shortcut_action = "save"


def render_shortcuts_help_modal() -> None:
    """Render help modal showing all keyboard shortcuts."""
    if not st.session_state.get("show_shortcuts_modal"):
        return
    
    with st.container():
        st.markdown("### ⌨️ Keyboard Shortcuts")
        st.markdown("---")
        
        for shortcut, description in SHORTCUT_DESCRIPTIONS.items():
            col1, col2 = st.columns([1, 3])
            with col1:
                st.code(shortcut)
            with col2:
                st.write(description)
        
        if st.button("Close", key="close_shortcuts_modal"):
            st.session_state.show_shortcuts_modal = False
            st.rerun()


def init_keyboard_shortcuts() -> None:
    """Initialize keyboard shortcuts system."""
    # Render JS listeners
    render_keyboard_shortcuts_js()
    
    # Check for and process shortcuts
    action = handle_keyboard_shortcut()
    if action:
        process_shortcut_action(action)
    
    # Render help modal if open
    render_shortcuts_help_modal()
```

Add to app.py main():

```python
from aria.ui.utils.shortcuts import init_keyboard_shortcuts

def main():
    # ... existing code ...
    
    # Initialize keyboard shortcuts
    init_keyboard_shortcuts()
    
    # Process pending shortcut actions
    if "shortcut_action" in st.session_state:
        action = st.session_state.shortcut_action
        del st.session_state.shortcut_action
        
        if action == "pause":
            _handle_pause()
        elif action == "resume":
            _handle_resume()
        elif action == "stop":
            _handle_stop()
        elif action == "cancel_hitl":
            _handle_hitl_abort()
        elif action == "send_chat":
            # Trigger chat send (focus input)
            st.session_state.focus_chat_input = True
    
    # ... rest of existing code ...
```
```

---

## ✅ Phase Completion Checklist

### Code
- [ ] `src/aria/ui/websocket/manager.py` — WebSocket Manager
- [ ] `src/aria/ui/websocket/handlers.py` — Message Handlers
- [ ] `src/aria/ui/api/client.py` — API Client
- [ ] `src/aria/api/routes/websocket.py` — Backend WebSocket Endpoint
- [ ] `src/aria/ui/app.py` — Integration updates
- [ ] `src/aria/ui/utils/shortcuts.py` — Keyboard Shortcuts

### Test
- [ ] `tests/unit/ui/test_websocket_manager.py`
- [ ] `tests/unit/ui/test_api_client.py`
- [ ] `tests/unit/ui/test_shortcuts.py`
- [ ] `tests/integration/test_ui_backend.py`

### Config
- [ ] `config/ui.yaml` — UI configuration

### Documentation
- [ ] Update `Docs/Persian/phases/reports/phase-15-report.md`

---

## 📤 Phase outputs

After completing this phase:

1. **UI connected to Backend** — Real-time updates from WebSocket
2. **Commands work** — Start/Pause/Resume/Stop via API
3. **HITL Integration** — User can respond to HITL requests
4. **Keyboard Shortcuts** — Power user experience
5. **Connection Status** — Visual indicator of connection health

---

## 🔗 Next phase

[Phase 16: Outcome Tracking →](phase-16-outcome-tracking.md)
