# UI Design - Extracted Components, Pages, Features, and Requirements

## 1. UI COMPONENTS

### 1.1 Header (Status Bar) - Section 3.1
**Component Name:** Header (Status Bar)
**Section:** 3.1
**Required Functionality:**
- Display Agent Status (Running / Paused / Waiting / Error) - sourced from Brain state
- Display Current Domain (job_apply / cursor / desktop) - sourced from Active plugin
- Display Session Timer (duration of current session) - sourced from Session start time
- Quick Actions buttons (Pause / Resume / Stop) - trigger agent.command events

---

### 1.2 Live Browser View - Section 3.2
**Component Name:** Live Browser View
**Section:** 3.2
**Required Functionality:**
- Display real-time screenshot from browser controlled by agent - sourced from Playwright screenshot stream
- Display URL Bar showing current page address - sourced from hand.observation.url
- Display Overlay showing elements agent wants to click - sourced from Brain plan + ui_ref
- Click Override functionality - user can click directly on image → emits human.action event
- Handle click coordinates with viewport mapping
- Stream screenshots at configurable interval (default 500ms)
- Handle page navigation errors gracefully
- Emit human.action events with coordinates, semantic_label, viewport, URL, timestamp

**Implementation Details:**
- Update interval: configurable (default 500ms)
- Screenshot format: JPEG, quality 70, full_page=False
- Click handling: maps UI coordinates to page coordinates
- Event emission: human.action with action_type, coordinates, semantic_label, viewport, url, timestamp

---

### 1.3 Agent Activity Log - Section 3.3
**Component Name:** Agent Activity Log
**Section:** 3.3
**Required Functionality:**
- Display Timestamp of action - sourced from event.produced_at
- Display Icon (✓ success, ⚠ warning, ✗ error, 🖐 human) - sourced from event.type + success
- Display Description of action - sourced from capability + context
- Display Duration of execution - sourced from execution.duration_ms
- Receive events from Kafka topic: hand.execution.v1
- Stream events via WebSocket to UI
- Render log entries in chronological order

**Data Flow:**
Kafka (hand.execution.v1) → UI WebSocket → Activity Log Component → Rendered in UI

---

### 1.4 Current Step Panel - Section 3.4
**Component Name:** Current Step Panel
**Section:** 3.4
**Required Functionality:**
- Display Step Number (current step from plan, e.g., 3/8)
- Display Capability name currently executing
- Display Status (RUNNING / SUCCESS / FAILED / BLOCKED)
- Display Confidence score (0.0-1.0) - agent's confidence in success
- Display Reasoning - Brain's explanation for why this step was chosen
- Receive updates from agent.plan.v1 Kafka events

---

### 1.5 HITL Action Panel - Section 3.5
**Component Name:** HITL Action Panel
**Section:** 3.5
**Required Functionality:**
- Display HITL request when triggered by specific conditions
- Support multiple HITL request types:
  - CAPTCHA: "Captcha detected. Please solve it." → Actions: Done, Skip, Abort
  - LOGIN: "Login required. Please sign in." → Actions: Done, Skip, Abort
  - CONFIRM_SUBMIT: "About to submit application. Confirm?" → Actions: Approve, Edit, Reject
  - AMBIGUOUS: "Agent is unsure. Please help." → Action: Click on correct element
  - CONFIRM_FORM: "Review filled form before submit." → Actions: Approve, Edit, Reject
- Display request message and context
- Display available actions based on request type
- Display screenshot reference (optional)
- Handle timeout (default 300 seconds / 5 minutes)
- Emit human.action events to Kafka for learning
- Wait for user response with timeout handling
- Map user responses to HITLResponse with action, user_input, coordinates, semantic_label, timestamp

**HITLRequest Fields:**
- request_id: string
- request_type: HITLRequestType enum
- message: string
- context: dict
- actions: list[string] (e.g., ["approve", "reject", "edit", "skip"])
- screenshot_ref: string | None
- timeout_seconds: int (default 300)

**HITLResponse Fields:**
- request_id: string
- action: string ("approve", "reject", "edit", "skip", "done")
- user_input: dict | None (for "edit" action)
- coordinates: dict | None (for click correction)
- semantic_label: string | None (for learning)
- timestamp: string

---

### 1.6 Chat / Command Panel - Section 3.6
**Component Name:** Chat / Command Panel
**Section:** 3.6
**Required Functionality:**
- Accept user text input
- Support multiple input types:
  - Goal: "Find Python jobs in Tehran" → Maps to agent.command:start
  - Pause: "pause" / "صبر کن" → Maps to agent.command:pause
  - Resume: "resume" / "ادامه بده" → Maps to agent.command:resume
  - Stop: "stop" / "بس کن" → Maps to agent.command:stop
  - Question: "چند شغل پیدا کردی؟" → Query to Brain
  - Correction: "نه، اون دکمه نیست" → Learning signal
- Detect commands using pattern matching (supports Persian and English)
- Execute commands via event bus
- Handle goals/questions by querying Brain
- Maintain chat history (user and assistant messages)
- Display assistant responses
- Publish agent.command.v1 events to Kafka
- Check for active session before processing goals
- Support bilingual command detection (Persian/English)

**Command Patterns:**
- pause: ["pause", "صبر", "توقف", "wait"]
- resume: ["resume", "ادامه", "continue", "برو"]
- stop: ["stop", "بس", "abort", "cancel", "لغو"]

---

## 2. UI PAGES / VIEWS

### 2.1 Main Dashboard (Primary View) - Section 4.1
**Page Name:** Main Dashboard
**Section:** 4.1
**Required Functionality:**
- Primary view for active session
- Contains all main components:
  - Header (Status Bar)
  - Live Browser View
  - Control Panel (Agent Activity Log + Current Step Panel)
  - HITL Action Panel (when triggered)
  - Chat / Command Panel
- Layout: Split view with browser on left, control panel on right
- Responsive layout for active session monitoring

---

### 2.2 Session History - Section 4.2
**Page Name:** Session History
**Section:** 4.2
**Required Functionality:**
- Display table/list of past sessions with columns:
  - Session ID: Unique session identifier
  - Date: Date and time of session
  - Domain: job_apply / cursor / desktop
  - Goal: User's goal for the session
  - Status: Completed / Failed / Aborted
  - Stats: jobs applied, success rate, HITL count
  - Actions: View details, Replay, Delete
- Support filtering and sorting
- Support pagination for large history lists
- Link to session details view

---

### 2.3 Analytics Dashboard - Section 4.3
**Page Name:** Analytics Dashboard
**Section:** 4.3
**Required Functionality:**
- Display key metrics cards:
  - Total Applied: Total number of applications (with daily change indicator)
  - Success Rate: Percentage of successful applications (with comparison to previous period)
  - HITL Rate: Percentage of sessions requiring human intervention (with comparison to previous period)
- Display Applications Over Time: Line chart showing applications per day
- Display Top Blockers: List of blockers (e.g., Captcha, Login, 2FA) with counts
- Display Learned Artifacts: Summary of learning progress:
  - UI refs learned count
  - Skills induced count
  - Policies created count
- Support date range filtering
- Support export functionality

---

### 2.4 Settings - Section 4.4
**Page Name:** Settings
**Section:** 4.4
**Required Functionality:**
- Profile Section:
  - Resume path configuration
  - Default preferences
- Models Section:
  - Brain model selection (from Ollama)
  - Eye model selection (from Ollama)
- Safety Section:
  - Always confirm submit toggle
  - Allowed domains list
- Appearance Section:
  - Theme selection
  - Language selection (فارسی/English)
- Advanced Section:
  - Kafka connection settings
  - Redis connection settings
  - Log level configuration
- Save/cancel functionality
- Validation for settings

---

## 3. WEBSOCKET MESSAGES

### 3.1 Connection - Section 6.1
**Feature Name:** WebSocket Connection
**Section:** 6.1
**Required Functionality:**
- WebSocket endpoint: `ws://localhost:8000/ws/session/{session_id}`
- Session-based connection
- Support multiple concurrent sessions
- Handle connection lifecycle (connect, disconnect, reconnect)

---

### 3.2 Server → Client Messages - Section 6.2
**Feature Name:** Server to Client WebSocket Messages
**Section:** 6.2
**Required Functionality:**
- Message Type: screenshot
  - Data: { base64: string, url: string, timestamp: string }
- Message Type: execution
  - Data: HandExecutionEvent
- Message Type: observation
  - Data: HandObservationEvent
- Message Type: plan
  - Data: AgentPlanEvent
- Message Type: hitl_request
  - Data: HITLRequest
- Message Type: status
  - Data: { status: AgentStatus, step: number, total_steps: number }
  - AgentStatus: "idle" | "running" | "paused" | "waiting_human" | "error"
- Message Type: chat
  - Data: { role: "assistant", content: string }
- Message Type: error
  - Data: { code: string, message: string }

---

### 3.3 Client → Server Messages - Section 6.3
**Feature Name:** Client to Server WebSocket Messages
**Section:** 6.3
**Required Functionality:**
- Message Type: command
  - Data: { command: "start" | "pause" | "resume" | "stop", goal?: string }
- Message Type: chat
  - Data: { content: string }
- Message Type: hitl_response
  - Data: HITLResponse
- Message Type: click
  - Data: { x: number, y: number, semantic_label?: string }
- Message Type: type
  - Data: { text: string, target_ref?: string }

---

## 4. FEATURES & REQUIREMENTS

### 4.1 Core UI Requirements - Section 1
**Feature Name:** Core UI Purpose
**Section:** 1
**Required Functionality:**
- Support Human-in-the-Loop (HITL): Agent needs user confirmation at critical points (submit, login)
- Provide Transparency: User must see what agent is doing and why
- Provide Control: User must be able to pause/resume/stop agent
- Support Correction: User must be able to correct agent when stuck
- Support Command: User must be able to give goals (e.g., "برو برام اپلای کن")
- Capture Learning Signal: User clicks/typing must be recorded for learning

---

### 4.2 Event Flow - Section 5
**Feature Name:** Event Flow (UI ↔ Backend)
**Section:** 5
**Required Functionality:**
- User types goal → Chat Panel → Kafka: agent.command.v1 → Brain consumes
- Brain → Kafka: agent.plan.v1 → Step Panel
- Hand executes → Kafka: hand.execution.v1 → Activity Log
- Hand → Kafka: hand.observation.v1 → Live View (screenshot)
- Blocker detected → HITL Request → HITL Panel
- User clicks Done → HITL Panel → Kafka: human.action.v1 → Learning Engine
- Learning Engine → Kafka: learning.artifact.v1

**Kafka Topics Used:**
- agent.command.v1
- agent.plan.v1
- hand.execution.v1
- hand.observation.v1
- human.action.v1
- learning.artifact.v1

---

### 4.3 Technology Stack - Section 7
**Feature Name:** Technology Stack
**Section:** 7

**MVP (Phase 1):**
- Frontend: Streamlit or Gradio (Python-native, fast prototyping)
- Real-time: WebSocket via FastAPI
- Styling: Streamlit components / Gradio blocks

**Production (Phase 2+):**
- Frontend: React + TypeScript (scalable, component-based)
- State Management: Zustand or Redux (predictable state)
- Real-time: Socket.IO or native WebSocket (reliable streaming)
- Styling: Tailwind CSS + shadcn/ui (modern, accessible)
- Charts: Recharts or visx (analytics dashboard)

**Backend for UI:**
- FastAPI WebSocket server
- Kafka Consumer for event streaming
- Session-based connection management
- Event filtering by session_id
- Message type mapping from Kafka topics to UI messages

---

### 4.4 Accessibility & Localization - Section 8
**Feature Name:** Accessibility & Localization
**Section:** 8
**Required Functionality:**
- RTL (Right-to-Left) support for Persian language
- CSS RTL styling with direction: rtl, text-align: right
- RTL-specific component layouts (e.g., timestamps on left, content on right)
- Keyboard Shortcuts:
  - Ctrl+Enter: Send chat message
  - Space: Pause/Resume
  - Escape: Cancel current HITL request
  - Ctrl+S: Save session
- ARIA labels for screen readers
- High contrast mode support
- Focus indicators
- Keyboard navigation support
- Bilingual support (Persian/English)

---

### 4.5 Security Considerations - Section 9
**Feature Name:** Security Requirements
**Section:** 9
**Required Functionality:**
- Credential masking: Never display passwords in UI, mask them
- Screenshot PII warning: Warn before saving screenshots with filled forms
- Session hijacking prevention: WebSocket authentication with JWT
- XSS prevention: Sanitize all user inputs

---

### 4.6 File Structure - Section 11
**Feature Name:** Project File Structure
**Section:** 11
**Required Functionality:**
- Main app file: app.py (Streamlit/Gradio app for MVP)
- Components directory:
  - live_view.py: Live browser screenshot
  - activity_log.py: Execution log
  - hitl_panel.py: Human intervention panel
  - chat_panel.py: Chat/command interface
  - step_panel.py: Current step display
  - status_bar.py: Header status
- Pages directory:
  - dashboard.py: Main dashboard
  - history.py: Session history
  - analytics.py: Analytics dashboard
  - settings.py: Settings page
- WebSocket directory:
  - client.py: WebSocket client
  - handlers.py: Message handlers
- Styles directory:
  - main.css: Main stylesheet
  - rtl.css: Persian RTL support
- Locales directory:
  - en.json: English translations
  - fa.json: Persian translations

---

## 5. ADDITIONAL REQUIREMENTS

### 5.1 UI Architecture Layout - Section 2
**Feature Name:** UI Layout Structure
**Section:** 2
**Required Functionality:**
- Header (Status Bar) at top with:
  - ARIA Status indicator (● Running)
  - Current Domain indicator (🎯 Job-Apply)
  - Session Timer (⏱ 00:05:23)
- Main content area split into:
  - Left: Live Browser View with screenshot and URL bar
  - Right: Control Panel with:
    - Agent Activity Log (scrollable list)
    - Current Step Panel (step info, status, confidence, reasoning)
- HITL Action Panel (appears when triggered, below main content)
- Chat / Command Panel at bottom with input field and Send/Pause buttons

---

### 5.2 Reference Implementations - Section 10
**Feature Name:** Reference Projects
**Section:** 10
**Reference Projects:**
- Magentic-UI: Learn co-plan, edit steps, approve workflow
- browser-use Web UI: Learn live browser view, step log
- LangGraph Studio: Learn traces, debugging, runs management
- Open Interpreter: Learn chat-first interface

---

### 5.3 Dependencies - Section 12
**Feature Name:** Document Dependencies
**Section:** 12
**Related Documents:**
- Architecture.md: HITL component details
- Event Model.md: human.action schema
- Data Infrastructure.md: Kafka/Redis setup
- Project Structure.md: ui/ folder organization

---

## SUMMARY

**Total Components:** 6
**Total Pages:** 4
**Total WebSocket Message Types:** 13 (8 server→client, 5 client→server)
**Total Features/Requirements:** 15+ major feature areas

**Key Architecture Points:**
- UI has three layers: Chat for commands, Live View for transparency, HITL Panel for intervention
- All events come from Kafka and stream to UI
- User clicks convert to human.action events for learning
- Supports bilingual interface (Persian/English) with RTL support
- MVP uses Streamlit/Gradio, Production uses React/TypeScript
