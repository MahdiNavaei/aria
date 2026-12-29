---
title: "UI Design — طراحی رابط کاربری ARIA"
version: v1
date: "2026-02-02"
---

# UI Design

این سند **طراحی رابط کاربری (UI)** پروژهٔ ARIA را تعریف می‌کند. UI نقش حیاتی در **Human-in-the-Loop (HITL)**، **transparency**، و **control** دارد.

---

## 1) چرا UI لازم است؟

ARIA یک **دستیار شخصی AI** است که:

| نیاز | چرا UI لازم است |
|------|-----------------|
| **HITL** | agent نیاز دارد در نقاط حساس (submit، login) از کاربر تأیید بگیرد |
| **Transparency** | کاربر باید ببیند agent چه می‌کند و چرا |
| **Control** | کاربر باید بتواند pause/resume/stop کند |
| **Correction** | وقتی agent گیر کرد، کاربر باید بتواند اصلاح کند |
| **Command** | کاربر باید بتواند goal بدهد: "برو برام اپلای کن" |
| **Learning Signal** | کلیک/تایپ کاربر برای learning ثبت می‌شود |

---

## 2) UI Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              ARIA UI                                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                     Header (Status Bar)                              │   │
│  │  ┌──────────────┐  ┌───────────────────┐  ┌────────────────────┐    │   │
│  │  │ ARIA Status  │  │ Current Domain    │  │ Session Timer      │    │   │
│  │  │ ● Running    │  │ 🎯 Job-Apply      │  │ ⏱ 00:05:23         │    │   │
│  │  └──────────────┘  └───────────────────┘  └────────────────────┘    │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌───────────────────────────┐  ┌───────────────────────────────────────┐  │
│  │                           │  │                                       │  │
│  │    Live Browser View      │  │         Control Panel                 │  │
│  │                           │  │                                       │  │
│  │  ┌─────────────────────┐  │  │  ┌─────────────────────────────────┐  │  │
│  │  │                     │  │  │  │     Agent Activity Log          │  │  │
│  │  │   [Screenshot of    │  │  │  │                                 │  │  │
│  │  │    browser that     │  │  │  │  10:05:23 ✓ Opened page         │  │  │
│  │  │    agent controls]  │  │  │  │  10:05:25 ✓ Found job cards     │  │  │
│  │  │                     │  │  │  │  10:05:28 ⚠ Captcha detected    │  │  │
│  │  │   URL: linkedin.com │  │  │  │  10:05:28 🖐 Waiting for human  │  │  │
│  │  │                     │  │  │  │                                 │  │  │
│  │  └─────────────────────┘  │  │  └─────────────────────────────────┘  │  │
│  │                           │  │                                       │  │
│  │  [Click to intervene]     │  │  ┌─────────────────────────────────┐  │  │
│  │                           │  │  │     Current Step                │  │  │
│  │                           │  │  │                                 │  │  │
│  │                           │  │  │  Step 3/8: detect_apply_entry   │  │  │
│  │                           │  │  │  Status: BLOCKED (captcha)      │  │  │
│  │                           │  │  │  Confidence: 0.45               │  │  │
│  │                           │  │  │                                 │  │  │
│  │                           │  │  └─────────────────────────────────┘  │  │
│  └───────────────────────────┘  └───────────────────────────────────────┘  │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                     HITL Action Panel                                │   │
│  │                                                                      │   │
│  │  ┌────────────────────────────────────────────────────────────────┐ │   │
│  │  │ ⚠️  Agent needs your help: Captcha detected                    │ │   │
│  │  │                                                                 │ │   │
│  │  │ Please solve the captcha in the browser view above,            │ │   │
│  │  │ then click "Done" to continue.                                 │ │   │
│  │  │                                                                 │ │   │
│  │  │  [✓ Done]  [Skip this job]  [Abort session]                    │ │   │
│  │  └────────────────────────────────────────────────────────────────┘ │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                     Chat / Command Panel                             │   │
│  │                                                                      │   │
│  │  ┌────────────────────────────────────────────────────────────────┐ │   │
│  │  │ You: Find Python developer jobs in Tehran and apply            │ │   │
│  │  │ ARIA: Found 15 matching jobs. Starting application flow...     │ │   │
│  │  │ ARIA: Applied to 3 jobs. 1 requires captcha. Waiting...        │ │   │
│  │  └────────────────────────────────────────────────────────────────┘ │   │
│  │                                                                      │   │
│  │  [Type your command or question...]              [Send] [⏸ Pause]   │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 3) UI Components

### 3.1 Header (Status Bar)

| Component | Description | Data Source |
|-----------|-------------|-------------|
| **Agent Status** | Running / Paused / Waiting / Error | Brain state |
| **Current Domain** | job_apply / cursor / desktop | Active plugin |
| **Session Timer** | مدت زمان session جاری | Session start time |
| **Quick Actions** | Pause / Resume / Stop buttons | agent.command events |

### 3.2 Live Browser View

| Component | Description | Data Source |
|-----------|-------------|-------------|
| **Screenshot** | تصویر real-time از مرورگر تحت کنترل agent | Playwright screenshot stream |
| **URL Bar** | آدرس صفحهٔ فعلی | hand.observation.url |
| **Overlay** | نشان‌دادن element‌هایی که agent می‌خواهد کلیک کند | Brain plan + ui_ref |
| **Click Override** | کاربر می‌تواند مستقیم روی تصویر کلیک کند | → human.action event |

**پیاده‌سازی:**

```python
# ui/components/live_view.py
import asyncio
from playwright.async_api import Page

class LiveBrowserView:
    """Stream screenshots from Playwright to UI"""
    
    def __init__(self, page: Page, update_interval_ms: int = 500):
        self.page = page
        self.update_interval = update_interval_ms / 1000
        self.current_screenshot: bytes | None = None
    
    async def start_streaming(self, callback):
        """Start streaming screenshots to UI"""
        while True:
            try:
                self.current_screenshot = await self.page.screenshot(
                    type="jpeg",
                    quality=70,
                    full_page=False
                )
                await callback(self.current_screenshot)
            except Exception as e:
                # Page might be navigating
                pass
            await asyncio.sleep(self.update_interval)
    
    async def handle_click(self, x: int, y: int, semantic_label: str = None):
        """Handle user click on the live view → emit human.action"""
        # Get actual page dimensions
        viewport = self.page.viewport_size
        
        # Click on the page
        await self.page.mouse.click(x, y)
        
        # Emit human.action event for learning
        return {
            "action_type": "click",
            "coordinates": {"x": x, "y": y},
            "semantic_label": semantic_label,
            "viewport": viewport,
            "url": self.page.url,
            "timestamp": datetime.utcnow().isoformat()
        }
```

### 3.3 Agent Activity Log

| Field | Description | Source Event |
|-------|-------------|--------------|
| **Timestamp** | زمان اقدام | event.produced_at |
| **Icon** | ✓ success, ⚠ warning, ✗ error, 🖐 human | event.type + success |
| **Description** | توضیح اقدام | capability + context |
| **Duration** | مدت زمان اجرا | execution.duration_ms |

**Data Flow:**

```
Kafka (hand.execution.v1)
         │
         ▼
   UI WebSocket
         │
         ▼
   Activity Log Component
         │
         ▼
   [Rendered in UI]
```

### 3.4 Current Step Panel

| Field | Description |
|-------|-------------|
| **Step Number** | مرحلهٔ فعلی از plan (مثلاً 3/8) |
| **Capability** | نام capability در حال اجرا |
| **Status** | RUNNING / SUCCESS / FAILED / BLOCKED |
| **Confidence** | اطمینان agent به موفقیت (0.0-1.0) |
| **Reasoning** | توضیح Brain که چرا این step را انتخاب کرد |

### 3.5 HITL Action Panel

**وقتی نمایش داده می‌شود:**

| Trigger | Message | Actions |
|---------|---------|---------|
| **Captcha** | "Captcha detected. Please solve it." | Done, Skip, Abort |
| **Login Required** | "Login required. Please sign in." | Done, Skip, Abort |
| **High-Risk Action** | "About to submit application. Confirm?" | Approve, Edit, Reject |
| **Ambiguous State** | "Agent is unsure. Please help." | Click on correct element |
| **Form Review** | "Review filled form before submit." | Approve, Edit, Reject |

**پیاده‌سازی:**

```python
# ui/components/hitl_panel.py
from dataclasses import dataclass
from enum import Enum

class HITLRequestType(Enum):
    CAPTCHA = "captcha"
    LOGIN = "login"
    CONFIRM_SUBMIT = "confirm_submit"
    CONFIRM_FORM = "confirm_form"
    AMBIGUOUS = "ambiguous"
    CUSTOM = "custom"

@dataclass
class HITLRequest:
    request_id: str
    request_type: HITLRequestType
    message: str
    context: dict
    actions: list[str]  # ["approve", "reject", "edit", "skip"]
    screenshot_ref: str | None
    timeout_seconds: int = 300  # 5 minutes default

@dataclass
class HITLResponse:
    request_id: str
    action: str  # "approve", "reject", "edit", "skip", "done"
    user_input: dict | None  # For "edit" action
    coordinates: dict | None  # For click correction
    semantic_label: str | None  # For learning
    timestamp: str

class HITLPanel:
    """Manages human-in-the-loop interactions"""
    
    def __init__(self, event_bus):
        self.event_bus = event_bus
        self.pending_requests: dict[str, HITLRequest] = {}
    
    async def request_human_action(self, request: HITLRequest) -> HITLResponse:
        """Request human intervention and wait for response"""
        self.pending_requests[request.request_id] = request
        
        # Emit event for UI to show panel
        await self.event_bus.publish("hitl.request", request)
        
        # Wait for response (with timeout)
        response = await self._wait_for_response(
            request.request_id, 
            request.timeout_seconds
        )
        
        # Emit human.action event for learning
        await self._emit_human_action(response)
        
        return response
    
    async def _emit_human_action(self, response: HITLResponse):
        """Emit human.action event to Kafka for learning"""
        event = {
            "event_type": "human.action",
            "action_type": response.action,
            "semantic_label": response.semantic_label,
            "coordinates": response.coordinates,
            "user_input": response.user_input,
            "timestamp": response.timestamp
        }
        await self.event_bus.publish("human.action.v1", event)
```

### 3.6 Chat / Command Panel

**ورودی‌های پشتیبانی‌شده:**

| Input Type | Example | Maps To |
|------------|---------|---------|
| **Goal** | "Find Python jobs in Tehran" | agent.command:start |
| **Pause** | "pause" / "صبر کن" | agent.command:pause |
| **Resume** | "resume" / "ادامه بده" | agent.command:resume |
| **Stop** | "stop" / "بس کن" | agent.command:stop |
| **Question** | "چند شغل پیدا کردی؟" | Query to Brain |
| **Correction** | "نه، اون دکمه نیست" | Learning signal |

**پیاده‌سازی:**

```python
# ui/components/chat_panel.py
import re
from typing import Callable

class ChatPanel:
    """Chat interface for user commands and questions"""
    
    COMMAND_PATTERNS = {
        "pause": [r"pause", r"صبر", r"توقف", r"wait"],
        "resume": [r"resume", r"ادامه", r"continue", r"برو"],
        "stop": [r"stop", r"بس", r"abort", r"cancel", r"لغو"],
    }
    
    def __init__(self, brain_interface, event_bus):
        self.brain = brain_interface
        self.event_bus = event_bus
        self.history: list[dict] = []
    
    async def process_input(self, user_input: str) -> str:
        """Process user input and return response"""
        self.history.append({"role": "user", "content": user_input})
        
        # Check for commands
        command = self._detect_command(user_input)
        if command:
            response = await self._execute_command(command)
        else:
            # Treat as goal or question
            response = await self._handle_goal_or_question(user_input)
        
        self.history.append({"role": "assistant", "content": response})
        return response
    
    def _detect_command(self, text: str) -> str | None:
        text_lower = text.lower().strip()
        for command, patterns in self.COMMAND_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, text_lower):
                    return command
        return None
    
    async def _execute_command(self, command: str) -> str:
        await self.event_bus.publish("agent.command.v1", {
            "command": command,
            "source": "chat_ui"
        })
        
        messages = {
            "pause": "⏸ Agent paused. Say 'resume' to continue.",
            "resume": "▶️ Agent resumed.",
            "stop": "⏹ Session stopped.",
        }
        return messages.get(command, f"Command '{command}' executed.")
    
    async def _handle_goal_or_question(self, text: str) -> str:
        # If no active session, treat as new goal
        if not await self.brain.has_active_session():
            await self.event_bus.publish("agent.command.v1", {
                "command": "start",
                "goal": text,
                "source": "chat_ui"
            })
            return f"🚀 Starting: {text}"
        
        # Otherwise, query Brain
        return await self.brain.answer_question(text)
```

---

## 4) UI Pages / Views

### 4.1 Main Dashboard (Primary View)

همان layout که در بخش 2 نشان داده شد — برای session فعال.

### 4.2 Session History

| Column | Description |
|--------|-------------|
| **Session ID** | شناسهٔ session |
| **Date** | تاریخ و ساعت |
| **Domain** | job_apply / cursor / desktop |
| **Goal** | هدف کاربر |
| **Status** | Completed / Failed / Aborted |
| **Stats** | jobs applied, success rate, HITL count |
| **Actions** | View details, Replay, Delete |

### 4.3 Analytics Dashboard

```
┌─────────────────────────────────────────────────────────────────────┐
│                      ARIA Analytics                                 │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐     │
│  │  Total Applied  │  │  Success Rate   │  │  HITL Rate      │     │
│  │       47        │  │      82%        │  │      12%        │     │
│  │   ↑ 15 today    │  │   ↑ 5% vs last  │  │   ↓ 3% vs last  │     │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘     │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  Applications Over Time                                      │   │
│  │  [Line chart: applications per day]                          │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
│  ┌───────────────────────┐  ┌───────────────────────────────────┐  │
│  │  Top Blockers         │  │  Learned Artifacts               │  │
│  │  1. Captcha (23)      │  │  • 12 UI refs learned             │  │
│  │  2. Login (15)        │  │  • 5 skills induced               │  │
│  │  3. 2FA (8)           │  │  • 3 policies created             │  │
│  └───────────────────────┘  └───────────────────────────────────┘  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### 4.4 Settings

| Section | Settings |
|---------|----------|
| **Profile** | Resume path, default preferences |
| **Models** | Brain model, Eye model (from Ollama) |
| **Safety** | Always confirm submit, allowed domains |
| **Appearance** | Theme, language (فارسی/English) |
| **Advanced** | Kafka/Redis connection, log level |

---

## 5) Event Flow (UI ↔ Backend)

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Event Flow                                   │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   User Action              Backend                    UI Update     │
│   ───────────              ───────                    ─────────     │
│                                                                     │
│   [Type goal]                                                       │
│        │                                                            │
│        ▼                                                            │
│   Chat Panel ──────────► Kafka: agent.command.v1                    │
│        │                        │                                   │
│        │                        ▼                                   │
│        │                   Brain consumes                           │
│        │                        │                                   │
│        │                        ▼                                   │
│        │                   Kafka: agent.plan.v1 ──────► Step Panel  │
│        │                        │                                   │
│        │                        ▼                                   │
│        │                   Hand executes                            │
│        │                        │                                   │
│        │                        ▼                                   │
│        │                   Kafka: hand.execution.v1 ─► Activity Log │
│        │                        │                                   │
│        │                        ▼                                   │
│        │                   Kafka: hand.observation.v1               │
│        │                        │                                   │
│        │                        ├──────────────────────► Live View  │
│        │                        │                       (screenshot)│
│        │                        │                                   │
│        │                   [If blocker detected]                    │
│        │                        │                                   │
│        │                        ▼                                   │
│        │                   HITL Request ──────────────► HITL Panel  │
│        │                                                     │      │
│   [User clicks Done]                                         │      │
│        │                                                     │      │
│        ▼                                                     ▼      │
│   HITL Panel ──────────► Kafka: human.action.v1                     │
│                                 │                                   │
│                                 ▼                                   │
│                          Learning Engine                            │
│                                 │                                   │
│                                 ▼                                   │
│                          Kafka: learning.artifact.v1                │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 6) WebSocket API

UI با backend از طریق WebSocket ارتباط برقرار می‌کند.

### 6.1 Connection

```
ws://localhost:8000/ws/session/{session_id}
```

### 6.2 Message Types (Server → Client)

```typescript
// TypeScript types for UI

type WSMessage = 
  | { type: "screenshot"; data: { base64: string; url: string; timestamp: string } }
  | { type: "execution"; data: HandExecutionEvent }
  | { type: "observation"; data: HandObservationEvent }
  | { type: "plan"; data: AgentPlanEvent }
  | { type: "hitl_request"; data: HITLRequest }
  | { type: "status"; data: { status: AgentStatus; step: number; total_steps: number } }
  | { type: "chat"; data: { role: "assistant"; content: string } }
  | { type: "error"; data: { code: string; message: string } };

type AgentStatus = "idle" | "running" | "paused" | "waiting_human" | "error";
```

### 6.3 Message Types (Client → Server)

```typescript
type WSClientMessage =
  | { type: "command"; data: { command: "start" | "pause" | "resume" | "stop"; goal?: string } }
  | { type: "chat"; data: { content: string } }
  | { type: "hitl_response"; data: HITLResponse }
  | { type: "click"; data: { x: number; y: number; semantic_label?: string } }
  | { type: "type"; data: { text: string; target_ref?: string } };
```

---

## 7) Technology Stack

### 7.1 MVP (فاز ۱)

| Layer | Technology | Why |
|-------|------------|-----|
| **Frontend** | **Streamlit** یا **Gradio** | سریع، Python-native، prototyping |
| **Real-time** | WebSocket via FastAPI | Streaming updates |
| **Styling** | Streamlit components / Gradio blocks | Built-in |

### 7.2 Production (فاز ۲+)

| Layer | Technology | Why |
|-------|------------|-----|
| **Frontend** | **React** + **TypeScript** | Scalable، component-based |
| **State** | Zustand یا Redux | Predictable state |
| **Real-time** | Socket.IO یا native WebSocket | Reliable streaming |
| **Styling** | Tailwind CSS + shadcn/ui | Modern، accessible |
| **Charts** | Recharts یا visx | Analytics dashboard |

### 7.3 Backend for UI

```python
# api/websocket.py
from fastapi import FastAPI, WebSocket
from kafka import KafkaConsumer
import asyncio

app = FastAPI()

class UIWebSocketManager:
    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}
    
    async def connect(self, session_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[session_id] = websocket
        
        # Start streaming events for this session
        asyncio.create_task(self._stream_events(session_id, websocket))
    
    async def _stream_events(self, session_id: str, websocket: WebSocket):
        """Stream Kafka events to WebSocket"""
        consumer = KafkaConsumer(
            "hand.execution.v1",
            "hand.observation.v1",
            "agent.plan.v1",
            bootstrap_servers=["localhost:9092"],
            group_id=f"ui-{session_id}",
            auto_offset_reset="latest"
        )
        
        try:
            for message in consumer:
                event = json.loads(message.value)
                
                # Filter by session
                if event.get("session_id") != session_id:
                    continue
                
                # Map to UI message type
                ui_message = self._map_to_ui_message(message.topic, event)
                await websocket.send_json(ui_message)
        finally:
            consumer.close()

@app.websocket("/ws/session/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    await manager.connect(session_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            await handle_client_message(session_id, data)
    except WebSocketDisconnect:
        manager.disconnect(session_id)
```

---

## 8) Accessibility & Localization

### 8.1 زبان فارسی

UI باید از **RTL (Right-to-Left)** پشتیبانی کند:

```css
/* styles/rtl.css */
[dir="rtl"] {
  direction: rtl;
  text-align: right;
}

[dir="rtl"] .activity-log {
  /* Timestamps on left, content on right */
  flex-direction: row-reverse;
}
```

### 8.2 Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+Enter` | Send chat message |
| `Space` | Pause/Resume |
| `Escape` | Cancel current HITL request |
| `Ctrl+S` | Save session |

### 8.3 Accessibility

- ARIA labels برای screen readers
- High contrast mode
- Focus indicators
- Keyboard navigation

---

## 9) Security Considerations

| Concern | Mitigation |
|---------|------------|
| **Credential exposure** | هرگز password در UI نمایش نده؛ mask کن |
| **Screenshot PII** | Warning قبل از ذخیرهٔ screenshot با فرم پر شده |
| **Session hijacking** | WebSocket authentication با JWT |
| **XSS** | Sanitize all user inputs |

---

## 10) Reference Implementations

| Project | What to Learn |
|---------|---------------|
| **[Magentic-UI](https://github.com/microsoft/Magentic-UI)** | Co-plan، edit steps، approve workflow |
| **[browser-use Web UI](https://github.com/browser-use/web-ui)** | Live browser view، step log |
| **[LangGraph Studio](https://docs.langchain.com/langgraph-platform/langgraph-studio)** | Traces، debugging، runs management |
| **[Open Interpreter](https://github.com/OpenInterpreter/open-interpreter)** | Chat-first interface |

---

## 11) File Structure

```
ui/
├── app.py                    # Main Streamlit/Gradio app (MVP)
├── components/
│   ├── live_view.py          # Live browser screenshot
│   ├── activity_log.py       # Execution log
│   ├── hitl_panel.py         # Human intervention panel
│   ├── chat_panel.py         # Chat/command interface
│   ├── step_panel.py         # Current step display
│   └── status_bar.py         # Header status
├── pages/
│   ├── dashboard.py          # Main dashboard
│   ├── history.py            # Session history
│   ├── analytics.py          # Analytics dashboard
│   └── settings.py           # Settings page
├── websocket/
│   ├── client.py             # WebSocket client
│   └── handlers.py           # Message handlers
├── styles/
│   ├── main.css
│   └── rtl.css               # Persian RTL support
└── locales/
    ├── en.json
    └── fa.json               # Persian translations
```

---

## 12) وابستگی به سندهای دیگر

- **Architecture:** [architecture.md](architecture.md) — HITL component
- **Event Model:** [event-model.md](event-model.md) — human.action schema
- **Data Infrastructure:** [data-infrastructure.md](data-infrastructure.md) — Kafka/Redis
- **Project Structure:** [project-structure.md](project-structure.md) — ui/ folder

---

**خلاصه:**

> UI سه لایه دارد: **Chat** برای command، **Live View** برای transparency، و **HITL Panel** برای intervention. همهٔ events از **Kafka** می‌آیند و به UI stream می‌شوند. کلیک‌های کاربر به **human.action** تبدیل می‌شوند برای learning.
