# SESSION_ENDED Payload Fix Summary

## Branch & Commit

- **Branch:** `fix/session-ended-include-last-response`
- **Commit:** `f721f45` (fix(ws): include assistant output in SESSION_ENDED payload)

---

## Problem Summary

- SESSION_ENDED event was emitted with `status=completed` but **without** assistant output.
- Frontend received completion status but no content.
- UI reset to empty state; user saw no response text for respond-only tasks.

---

## Lines Changed

### 1. Backend: `src/aria/core/brain/graph.py`

**Lines 467–477** — SESSION_ENDED emit block extended:

```python
await EventEmitter.emit(
    EventType.SESSION_ENDED,
    {
        "domain": domain,
        "status": (final_state or {}).get("task_status"),
        "error_code": (final_state or {}).get("error_code"),
        "run_id": session_id,
        "last_response": (final_state or {}).get("last_response"),
    },
)
```

**Added:** `run_id`, `last_response` to payload.

---

### 2. WebSocket Server: `src/aria/api/websocket/server.py`

**Lines 437–444** — Status message data extended:

```python
ws_message["data"] = {
    "status": lifecycle["ui_status"],
    "phase": lifecycle["phase"],
    "start_ack": bool(event.event_type == EventType.SESSION_STARTED),
    "error_code": lifecycle.get("error_code"),
    "run_id": event.payload.get("run_id"),
    "last_response": event.payload.get("last_response"),
}
```

**Added:** `run_id`, `last_response` forwarded from event payload.

---

### 3. Frontend: `frontend/src/stores/agent-store.ts`

- Added `taskLastResponse: string` to state.
- Added `setTaskLastResponse` setter.
- Clear `taskLastResponse` on `startTask` and `reset`.

---

### 4. Frontend: `frontend/src/lib/websocket/connection-manager.ts`

**Lines 240–242** — Status handler stores `last_response`:

```typescript
if (typeof msg.data.last_response === "string" && msg.data.last_response) {
  agentStore.setTaskLastResponse(msg.data.last_response);
}
```

---

### 5. Frontend: `frontend/src/components/organisms/task-control-panel.tsx`

- Read `taskLastResponse` from store.
- When `status === "completed"` and `taskLastResponse` exists, display result block above input form.

---

## Payload Before / After

### Before

```json
{
  "domain": "generic",
  "status": "completed",
  "error_code": null
}
```

### After

```json
{
  "domain": "generic",
  "status": "completed",
  "error_code": null,
  "run_id": "v1:tenant:default:user:default:run:97zfr8ey:agent:brain",
  "last_response": "آماده"
}
```

---

## Why Working Memory Order Mattered

- SESSION_ENDED is emitted **inside** `_consume_graph()` (before it returns).
- `_cleanup_run_memory()` is called **after** `_consume_graph()` returns (in the outer try block).
- Order: `emit(SESSION_ENDED)` → `return final_state` → `_cleanup_run_memory()`.
- No change to this order was required; the fix only extends the payload.

---

## Unit Test

**File:** `tests/unit/core/brain/test_graph_resilience.py`

**Test:** `test_session_ended_includes_last_response`

- Runs respond-only flow with mocked LLM returning "آماده".
- Captures emitted SESSION_ENDED event payload.
- Asserts `last_response` is present.
- Asserts `last_response == "آماده"`.

**Result:** PASSED

---

## Manual Verification (User)

1. Restart backend.
2. Run smoke: Domain=Auto, Prompt=سلام. فقط یک کلمه بگو: آماده
3. Verify:
   - UI transitions Running → Completed
   - Output "آماده" visible
   - run.status=completed
   - No UI reset without content
4. Capture: screenshot, `api/run_state.json`

---

## Smoke Test Execution (Automated)

### Test Script

**File:** `scripts/smoke_test_respond_only.py`

- Connects to `ws://localhost:8000/ws/session/smoke-{uuid}`
- Sends `command` with `start`, `goal`, `domain: auto`
- Waits for `type: status` with `data.status === "completed"`
- Captures `last_response` and `run_id` from response

### Run 1 & 2 (Before Direct-Send Fix)

**Result:**
```json
{
  "status": "completed",
  "last_response": null,
  "run_id": null,
  "full_message": {
    "type": "status",
    "session_id": "smoke-dc5a14c6",
    "data": {
      "status": "completed",
      "phase": "completed",
      "error": null,
      "error_code": null
    }
  }
}
```

**Observation:** `last_response` و `run_id` در پاسخ نبودند.

---

## Backend Log Analysis

### لاگ‌های مرتبط با smoke run

```
2026-02-18 23:03:40 [info] ws_connect                     run_id=smoke-dc5a14c6 session_id=smoke-dc5a14c6
2026-02-18 23:03:40 [info] Brain starting                 domain=generic goal='سلام. فقط یک کلمه بگو: آماده' session_id=smoke-dc5a14c6
2026-02-18 23:03:45 [debug] Event published                event_type=session.ended topic=session.lifecycle.v1
2026-02-18 23:03:45 [debug] Event emitted                  event_type=session.ended
2026-02-18 23:03:45 [info] Brain completed                session_id=smoke-dc5a14c6 status=completed
2026-02-18 23:03:45 [debug] Working memory cleared         session_id=v1:tenant:default:user:default:run:smoke-dc5a14c6:agent:brain:working
2026-02-18 23:03:45 [info] ws_disconnect                  last_event_type=status reason=client_disconnect run_id=smoke-dc5a14c6
```

### ترتیب اجرا

1. `Brain starting` — مسیر respond-only شروع می‌شود
2. `Event published` / `Event emitted` — SESSION_ENDED به Kafka فرستاده می‌شود (با last_response)
3. `Brain completed` — brain.run() برمی‌گردد
4. `_run_brain_and_notify` بلافاصله پیام status را **مستقیماً** به session می‌فرستد (بدون last_response)
5. `Working memory cleared` — cleanup بعد از اتمام

### علت ریشه‌ای

کلاینت پیام status را از **مسیر ارسال مستقیم** در `_run_brain_and_notify` دریافت می‌کند، نه از Kafka consumer. چون این مسیر قبلاً `last_response` را در payload نداشت، کلاینت همیشه `null` می‌دید.

---

## Additional Fix: Direct Send Path

**File:** `src/aria/api/websocket/server.py`  
**Lines:** 788–801

تابع `_run_brain_and_notify` بعد از `brain.run()` پیام status را مستقیماً به session می‌فرستد. این payload باید `last_response` و `run_id` را داشته باشد:

```python
await manager.send_to_session(
    session_id,
    {
        "type": "status",
        "session_id": session_id,
        "data": {
            "status": lifecycle["ui_status"],
            "phase": lifecycle["phase"],
            "error": (final_state or {}).get("error") if final_state else None,
            "error_code": ...,
            "run_id": session_id,
            "last_response": (final_state or {}).get("last_response") if final_state else None,
        },
    },
)
```

---

## Smoke Test Proof

### Manual Verification — PASSED ✓

**تاریخ:** 2026-02-18

**نتیجه:**
- UI از Running به Completed تغییر وضعیت داد ✓
- خروجی **«آماده»** در UI نمایش داده شد ✓
- `Result: آماده` در Task View قابل مشاهده است ✓

**اسکرین‌شات:** `outputs/session_ended_completed_screenshot.png`

![Session ended completed](session_ended_completed_screenshot.png)

---

**دستورات برای تست مجدد (در صورت نیاز):**

```powershell
cd d:\Projects\WorkFinder
$env:PYTHONPATH="src"; .venv\Scripts\uvicorn.exe aria.api.main:app --host 0.0.0.0 --port 8000
```

سپس در ترمینال دیگر:
```powershell
python scripts/smoke_test_respond_only.py
```

انتظار: `last_response` باید مقدار `"آماده"` داشته باشد.
