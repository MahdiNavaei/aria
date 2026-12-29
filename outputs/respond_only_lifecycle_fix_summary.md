# Respond-Only Lifecycle Fix Summary

## Problem

In `graph.py`, the respond-only branch returned early (line ~411) before the `SESSION_ENDED` emit block (lines 462–470). Because of this early return:

- `SESSION_ENDED` was never emitted for respond-only runs
- The frontend never received `status=completed`
- The UI stayed in "Running" state
- `/api/tasks` showed completed, but WebSocket never notified the frontend

**Root cause:** Early return before lifecycle completion.

---

## Fix Applied

### Exact Lines Changed

**File:** `src/aria/core/brain/graph.py`

**Before (lines 387–420):**

```python
if domain == "generic" and is_respond_only(goal):
    try:
        ...
        return cast("AgentState", completed)  # EARLY RETURN — SESSION_ENDED never reached
    except Exception as exc:
        logger.warning(...)

async for state in self.graph.astream(...):
    final_state = state
    ...
```

**After (lines 387–464):**

```python
respond_only_result: AgentState | None = None
if domain == "generic" and is_respond_only(goal):
    try:
        ...
        respond_only_result = cast("AgentState", completed)  # Store, do NOT return
    except Exception as exc:
        logger.warning(...)

if respond_only_result is not None:
    final_state = respond_only_result
else:
    async for state in self.graph.astream(...):
        final_state = state
        ...

# Both paths now reach this block:
final_candidate = cast(AgentState, dict(final_state or initial_state))
final_state = _enforce_completion_postconditions(final_candidate)
await EventEmitter.emit(EventType.SESSION_ENDED, {...})
return cast(AgentState, final_state or initial_state)
```

---

## Before/After Control Flow

### Before

1. Respond-only succeeds → `return completed` → exit `_consume_graph()`
2. `SESSION_ENDED` emit block never executed
3. Frontend never receives completion

### After

1. Respond-only succeeds → `respond_only_result = completed`
2. `final_state = respond_only_result`
3. Skip `async for` loop (planner path)
4. Reach `final_candidate` / `_enforce_completion_postconditions`
5. Execute `EventEmitter.emit(SESSION_ENDED, ...)`
6. Return final state

Both respond-only and planner paths now reach the same final emit block.

---

## Why This Fix Is Correct and Minimal

1. **Single emit block:** No duplicated emit logic; both paths converge to one block.
2. **No new events:** Only existing `SESSION_ENDED` is used.
3. **No frontend changes:** Frontend already handles `type: "status"` with `status=completed`.
4. **No routing changes:** Router and respond-only detection unchanged.
5. **State preserved:** `last_response` remains in run state; `final_state` carries it through.
6. **Control flow only:** Only the control flow is adjusted; no architectural changes.

---

## Unit Test Added

**File:** `tests/unit/core/brain/test_graph_resilience.py`

**Test:** `test_respond_only_reaches_session_ended`

- Triggers respond-only execution (domain=generic, goal="سلام. فقط یک کلمه بگو: آماده")
- Mocks LLM, infrastructure, and state store
- Captures `EventEmitter.emit` calls
- Asserts `SESSION_ENDED` is emitted
- Asserts `run.status == TaskStatus.COMPLETED`

**Result:** PASSED

---

## Verification Steps (User Must Run)

1. **Restart backend** (required to load the fix)
2. Run smoke test:
   - Domain = Auto
   - Prompt: `سلام. فقط یک کلمه بگو: آماده`
3. Confirm:
   - UI transitions from Running → Completed
   - Output visible in Task View (if `last_response` is wired to UI)
   - `GET /api/tasks/{id}` returns `status: completed`
   - WebSocket emits `session.ended` event
4. Capture:
   - Backend tail
   - Screenshot of completed state
   - `api/run_state.json`

---

## Proof Screenshot Reference

After verification, save:

- `outputs/respond_only_completed_screenshot.png` — UI showing Completed state
- `outputs/respond_only_run_state.json` — API response

---

## Commit Structure

```
fix(graph): remove early return in respond-only path
test(graph): ensure respond-only emits session ended
```

---

# Appendix: "Task Disappears" Root Cause Analysis

## خلاصهٔ فارسی برای توسعه‌دهنده

**مشکل:** بعد از کلیک Start روی پرامپت respond-only، تسک به نظر «ناپدید» می‌شود — کاربر فرم خالی می‌بیند.

**علت اصلی (زنجیرهٔ کامل):**

1. **Backend (`graph.py`)** — SESSION_ENDED فقط `domain`, `status`, `error_code` می‌فرستد؛ `last_response` (مثلاً «آماده») اصلاً در payload نیست.
2. **WebSocket (`server.py`)** — پیام `status` فقط `status`, `phase`, `start_ack`, `error_code` دارد؛ هیچ فیلد محتوا/پاسخ ندارد.
3. **Frontend (`connection-manager.ts`)** — هندلر `status` فقط `taskStatus` را آپدیت می‌کند؛ محتوا را نمی‌خواند و نمایش نمی‌دهد.
4. **Frontend (`task-control-panel.tsx`)** — وقتی `status === "completed"` است، همان پنل ورودی (مثل idle) نمایش داده می‌شود، نه نمای نتیجه؛ و فیلد ورودی از `goalInput` استفاده می‌کند که در Start خالی شده.
5. **Backend (`working.py`)** — لاگ «Working memory cleared» فقط همزمانی است، علت نیست.

**نتیجه:** کاربر فرم خالی می‌بیند چون پاسخ ارسال نمی‌شود، نمای completed هم goal/result را نشان نمی‌دهد، و input در Start خالی شده است.

---

## User-Observed Symptom

When running the respond-only smoke prompt (`سلام. فقط یک کلمه بگو: آماده`), the task appears to "disappear" shortly after Start. The user correlated this with the backend log line:

```
Working memory cleared  session_id=v1:tenant:default:user:default:run:97zfr8ey:agent:brain:working
```

## Investigation Summary

The "Working memory cleared" log is a **timing correlation**, not the cause. The run completes, SESSION_ENDED is emitted, the frontend receives `status=completed`, and the UI switches to the input panel. The backend then runs `_cleanup_run_memory()` which logs "Working memory cleared". The actual root cause is a **chain of design decisions** across backend and frontend that result in the user seeing an empty form instead of the completed task and its output.

---

## Root Cause Chain (Backend → WebSocket → Frontend)

### 1. Backend: SESSION_ENDED Payload Omits `last_response`

**File:** `src/aria/core/brain/graph.py`  
**Lines:** 467–475

```python
await EventEmitter.emit(
    EventType.SESSION_ENDED,
    {
        "domain": domain,
        "status": (final_state or {}).get("task_status"),
        "error_code": (final_state or {}).get("error_code"),
    },
)
```

**Issue:** The respond-only path sets `completed["last_response"] = reply` (line 410), but the SESSION_ENDED payload does **not** include `last_response`. The reply text (e.g. "آماده") is never sent to the frontend.

---

### 2. WebSocket Server: Status Message Has No Content

**File:** `src/aria/api/websocket/server.py`  
**Lines:** 427–443

```python
elif event.event_type in (EventType.SESSION_STARTED, EventType.SESSION_ENDED, ...):
    ws_message["type"] = "status"
    ...
    ws_message["data"] = {
        "status": lifecycle["ui_status"],
        "phase": lifecycle["phase"],
        "start_ack": bool(...),
        "error_code": lifecycle.get("error_code"),
    }
```

**Issue:** The WebSocket `status` message only includes `status`, `phase`, `start_ack`, and `error_code`. It does not include `last_response` or any content field. The event payload from the graph is not extended with `last_response` here either.

---

### 3. Frontend: No Handler for Reply Content

**File:** `frontend/src/lib/websocket/connection-manager.ts`  
**Lines:** 227–243

```typescript
case "status":
  if (msg.data?.status) {
    const next = reduceStatus(current, String(msg.data.status), ...);
    if (current !== next) {
      agentStore.setTaskStatus(next);
    }
    ...
  }
  break;
case "chat":
  if (msg.data?.content) {
    chatStore.addMessage({ ... content: msg.data.content ... });
  }
  break;
```

**Issue:** The `status` handler only updates `taskStatus`. It does not read or display any reply content. The `chat` handler would display content, but the backend never sends a `type: "chat"` message for respond-only output. So the reply text is never shown.

---

### 4. Frontend: Completed State Shows Input Panel, Not Result

**File:** `frontend/src/components/organisms/task-control-panel.tsx`  
**Lines:** 190–191, 264–268

```tsx
{/* Idle state - show goal input */}
{(status === "idle" || status === "completed" || status === "failed") && (
  ...
  <input value={goalInput} ... />
  ...
)}

{/* Running/Paused/Blocked state */}
{(status === "running" || status === "paused" || status === "blocked") && (
  ...
  <span>{goal}</span>
  ...
)}
```

**Issue:** When `status === "completed"`, the UI shows the **input panel** (same as idle), not a dedicated completed view. The running panel (which shows `goal`) is only shown for `running`, `paused`, or `blocked`. So when the task completes, the user sees the input form again, not the goal or result.

---

### 5. Frontend: Input Cleared on Start, Never Restored

**File:** `frontend/src/components/organisms/task-control-panel.tsx`  
**Lines:** 74–96

```typescript
const handleStart = () => {
  const trimmed = goalInput.trim();
  ...
  const result = onStart(trimmed, selectedDomain);
  if (result.success) {
    setGoalInput("");   // ← Input cleared immediately on Start
    setActionError(null);
  }
};
```

**File:** `frontend/src/stores/agent-store.ts`  
**Lines:** 199–204

```typescript
if (sent) {
  set({ taskGoal: goal, taskStatus: "running", taskId: ... });
}
```

**Issue:** On Start, `goalInput` (local state) is cleared, while `taskGoal` (store) is set. When `status === "running"`, the panel shows `goal` from the store. When `status === "completed"`, the panel switches to the input form, which uses `goalInput`. `goalInput` was cleared and is never repopulated from `taskGoal`, so the user sees an empty input field.

---

### 6. Backend: "Working memory cleared" Timing

**File:** `src/aria/core/memory/working.py`  
**Line:** 180

```python
logger.debug("Working memory cleared", session_id=self.session_id)
```

**File:** `src/aria/core/memory/manager.py`  
**Lines:** 255–257

```python
async def clear_run_memory(self) -> None:
    await self.working.clear()
```

**File:** `src/aria/core/brain/graph.py`  
**Lines:** 496–503

```python
try:
    final = await asyncio.wait_for(_consume_graph(), timeout=30 * 60)
    logger.info("Brain completed", ...)
    await _cleanup_run_memory()   # ← Calls MemoryManager.clear_run_memory
    return final
```

**Explanation:** `_cleanup_run_memory()` runs **after** `_consume_graph()` returns. SESSION_ENDED is emitted inside `_consume_graph()` before the return. So the order is:

1. SESSION_ENDED emitted  
2. Brain completed logged  
3. `_cleanup_run_memory()` runs  
4. `working.clear()` → "Working memory cleared" logged  

The log appears at the same time the run finishes and the frontend has already received completion. It is a correlation, not the cause of the UI behavior.

---

## Summary Table

| Layer | File | Line(s) | Issue |
|-------|------|---------|-------|
| Backend | `src/aria/core/brain/graph.py` | 467–475 | SESSION_ENDED payload omits `last_response` |
| Backend | `src/aria/api/websocket/server.py` | 438–443 | Status message has no content/reply field |
| Frontend | `frontend/src/lib/websocket/connection-manager.ts` | 227–243 | Status handler only updates status, no content handling |
| Frontend | `frontend/src/components/organisms/task-control-panel.tsx` | 190–191 | Completed state shows input panel, not result view |
| Frontend | `frontend/src/components/organisms/task-control-panel.tsx` | 89 | `goalInput` cleared on Start, never restored for completed |
| Backend | `src/aria/core/memory/working.py` | 180 | "Working memory cleared" log (correlation only) |

---

## Conclusion

The "task disappears" effect comes from:

1. **Backend:** Reply text is never sent (SESSION_ENDED has no `last_response`).
2. **Frontend:** Completed state reuses the input panel instead of a result view.
3. **Frontend:** Input field is cleared on Start and not repopulated when completed.

The "Working memory cleared" log simply marks the moment the run has finished and cleanup has run; it does not cause the UI behavior.

---

## Exact User-Visible Flow

1. User types `سلام. فقط یک کلمه بگو: آماده` in the input (`goalInput`).
2. User clicks Start → `handleStart()` runs.
3. `onStart(trimmed)` → `startTask()` sets `taskGoal`, `taskStatus: "running"`, sends WS command.
4. `setGoalInput("")` clears the input field.
5. Panel shows running state with `goal` from store (correct).
6. Backend: respond-only path runs, LLM returns "آماده", `completed["last_response"] = "آماده"`.
7. Backend: SESSION_ENDED emitted with `{domain, status, error_code}` only — **no last_response**.
8. WebSocket: `type: "status"`, `data: {status: "completed", phase, error_code}` — **no content**.
9. Frontend: `handleMessage` receives status, `setTaskStatus("completed")`.
10. Panel condition `(status === "completed")` is true → **shows input panel**.
11. Input panel uses `goalInput` (empty) — `taskGoal` is not shown in this view.
12. User sees: empty input form — task appears to have "disappeared".
13. Backend: `_cleanup_run_memory()` → "Working memory cleared" logged (same moment).

---

## جدول کامل فایل‌ها و خطوط (برای دیباگ)

| # | فایل | خطوط | نقش | مشکل / توضیح |
|---|------|------|-----|---------------|
| 1 | `src/aria/core/brain/graph.py` | 407–410 | respond-only | `completed["last_response"] = reply` تنظیم می‌شود |
| 2 | `src/aria/core/brain/graph.py` | 467–475 | SESSION_ENDED emit | payload فقط `domain`, `status`, `error_code` دارد — **last_response فرستاده نمی‌شود** |
| 3 | `src/aria/api/websocket/server.py` | 426–442 | تبدیل event به WS | برای SESSION_ENDED فقط `status`, `phase`, `start_ack`, `error_code` در `data` قرار می‌گیرد |
| 4 | `src/aria/api/websocket/server.py` | 432 | خواندن payload | `event.payload.get("status")` — event.payload از graph می‌آید و last_response ندارد |
| 5 | `frontend/src/lib/websocket/connection-manager.ts` | 227–243 | هندلر status | فقط `setTaskStatus(next)` — هیچ محتوایی خوانده/نمایش داده نمی‌شود |
| 6 | `frontend/src/lib/websocket/connection-manager.ts` | 286–288 | هندلر chat | `chatStore.addMessage` — ولی backend برای respond-only هیچ `type: "chat"` نمی‌فرستد |
| 7 | `frontend/src/components/organisms/task-control-panel.tsx` | 189–191 | شرط رندر | `(status === "idle" \|\| status === "completed" \|\| status === "failed")` → پنل ورودی |
| 8 | `frontend/src/components/organisms/task-control-panel.tsx` | 205–208 | فیلد ورودی | `value={goalInput}` — در completed هم goalInput استفاده می‌شود |
| 9 | `frontend/src/components/organisms/task-control-panel.tsx` | 89 | handleStart | `setGoalInput("")` — ورودی بلافاصله بعد از Start خالی می‌شود |
| 10 | `frontend/src/components/organisms/task-control-panel.tsx` | 262–268 | پنل running | فقط وقتی `running/paused/blocked` است `goal` نمایش داده می‌شود |
| 11 | `frontend/src/stores/agent-store.ts` | 199–204 | startTask | `taskGoal: goal` تنظیم می‌شود؛ taskGoal در completed همچنان در store است |
| 12 | `frontend/src/app/page.tsx` | 79 | props | `goal={taskGoal}` — ولی در نمای completed این goal نمایش داده نمی‌شود |
| 13 | `src/aria/core/memory/working.py` | 180 | clear | `logger.debug("Working memory cleared", ...)` — همزمان با اتمام run، علت نیست |

---

## جریان دادهٔ دقیق (Data Flow)

```
[User] "سلام. فقط یک کلمه بگو: آماده"
    ↓
[task-control-panel] goalInput (state)
    ↓ handleStart
[agent-store] startTask() → taskGoal="...", taskStatus="running"
[task-control-panel] setGoalInput("")  ← ورودی خالی
    ↓ WebSocket command
[server] start command → Brain
    ↓
[graph.py] is_respond_only(goal) → True
[graph.py] LLM generate → reply="آماده"
[graph.py] completed["last_response"] = "آماده"  ← فقط در state، نه در emit
[graph.py] EventEmitter.emit(SESSION_ENDED, {domain, status, error_code})  ← last_response نیست
    ↓ Event bus
[server] handle_event → ws_message["type"]="status", data={status, phase, start_ack, error_code}
    ↓ WebSocket
[connection-manager] case "status" → setTaskStatus("completed")
    ↓
[task-control-panel] status="completed" → شرط (idle||completed||failed) → پنل ورودی
[task-control-panel] input value=goalInput=""  ← خالی
[User] فرم خالی می‌بیند — تسک «ناپدید» به نظر می‌رسد
```

---

## نکته دربارهٔ taskGoal

- `taskGoal` در `startTask` تنظیم می‌شود و تا `reset()` در store می‌ماند.
- در وضعیت `completed`، `taskGoal` هنوز مقدار دارد.
- ولی در نمای completed، پنل ورودی نمایش داده می‌شود که از `goalInput` (state محلی) استفاده می‌کند، نه `goal` (prop از taskGoal).
- بنابراین حتی با وجود taskGoal، کاربر فیلد خالی می‌بیند چون input از goalInput می‌آید که در Start خالی شده است.

---

## چرا پرامپت «سلام. فقط یک کلمه بگو: آماده» respond-only است؟

**فایل:** `src/aria/core/router/task_router.py`  
**تابع:** `is_respond_only(goal)` — خطوط 28–38

```python
def is_respond_only(goal: str) -> bool:
    text = (goal or "").strip()
    if len(text) > 200:
        return False
    lower = text.lower()
    if any(verb in lower for verb in _TOOL_VERBS):  # open, click, fill, ...
        return False
    if any(intent in lower for intent in _ACTION_INTENTS):  # file, app, site, ...
        return False
    return True
```

پرامپت smoke:
- طول < 200 کاراکتر ✓
- هیچ verb ابزاری ندارد ✓
- هیچ intent فایل/برنامه/سایت ندارد ✓  
→ `is_respond_only` برمی‌گرداند `True` → مسیر respond-only در `graph.py` اجرا می‌شود.
