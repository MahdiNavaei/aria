# HITL Lifecycle Verification Report

## 0) Git Check

| Item | Value |
|------|-------|
| **Branch** | `fix/session-ended-include-last-response` |
| **Last Commit** | `ea54095` — fix(ws): include last_response in direct send path (_run_brain_and_notify) |

---

## 1) Manual Test Instructions

**Dashboard:** http://localhost:3000/

**Settings:**
- **Domain:** Desktop
- **Prompt:** `Create a file on Desktop named hitl_test.txt with content "ok". If user approval is required, create HITL and wait.`

**Action:** Click Start.

---

## 2) HITL Flow Verification

### A) Confirm:
- [ ] Sticky banner visible
- [ ] HITL badge increments
- [ ] HITL Center shows pending item

**Screenshots:** Capture when HITL appears.

### B) Approve the HITL request manually (via HITL Center or sticky banner).

---

## 3) Completion Flow Verification

After approval, check:
- [ ] UI transitions Running → Completed
- [ ] Output (if any) is visible
- [ ] No silent reset

**API:** `GET /api/tasks/{id}` — save response to `api/run_state_hitl.json`

**Confirm:** `status=completed`

---

## 4) File Verification

**Path:** `C:\Users\paran\Desktop\hitl_test.txt`

| Check | Result |
|-------|--------|
| **Exists?** | No (as of verification run) |
| **Size?** | N/A |
| **Content?** | N/A |

---

## 5) Automated Script Run (Supplementary)

**Script:** `scripts/hitl_verification_test.py`

**Result:**
```json
{
  "hitl_visible": false,
  "hitl_request": null,
  "final_status": null,
  "received_count": 9
}
```

**Note:** Automated script did not receive HITL request within timeout. Desktop domain may require MCP/browser or different execution path. Manual verification via UI is required.

---

## 7) مشکلات شناسایی‌شده (HITL UX / Functional Issues)

### ۷.۱) دکمه‌ها درست کار نمی‌کنند

- دکمه‌های Approve، Reject و Retry در HITL Center به‌درستی عمل نمی‌کنند.
- کلیک روی دکمه‌ها یا هیچ واکنشی ندارد، یا عملیات مورد انتظار انجام نمی‌شود.
- کاربر نمی‌تواند درخواست HITL را تأیید یا رد کند.

### ۷.۲) توضیحات برای کاربر قابل فهم نیست

- متن‌ها و توضیحات ارائه‌شده (مثل «Planner Low Confidence») برای کاربر عادی نامفهوم است.
- کاربر نمی‌داند دقیقاً چه عملیاتی در انتظار تأیید است (مثلاً: «ایجاد فایل روی دسکتاپ»).
- هیچ context یا خلاصهٔ قابل فهمی از اقدام درخواستی نمایش داده نمی‌شود.
- کاربر نمی‌داند با Approve چه چیزی را تأیید می‌کند و با Reject چه چیزی را رد می‌کند.

### ۷.۳) تایم‌اوت ۳۰۰ ثانیه و عدم واکنش به اتمام زمان

- ۳۰۰ ثانیه (۵ دقیقه) برای HITL خیلی زیاد است.
- وقتی زمان تمام می‌شود، هیچ اتفاقی نمی‌افتد — کارت همچنان نمایش داده می‌شود، هیچ پیام «منقضی شد» یا «زمان تمام شد» نمایش داده نمی‌شود.

**نتیجه:** تجربهٔ کاربری HITL ضعیف است — هم از نظر عملکردی (دکمه‌ها)، هم از نظر شفافیت (توضیحات)، و هم از نظر مدیریت timeout.

---

## 8) تحلیل علت ریشه‌ای (Root Cause Analysis)

### ۸.۱) علت احتمالی عدم کارکرد دکمه‌ها

| فایل | خط/بخش | توضیح |
|------|--------|-------|
| `src/aria/api/routes/hitl.py` | 33 | `session_id = members[0]` — `hitl_pending_smembers()` یک set برمی‌گرداند؛ ترتیب اعضا تضمین‌شده نیست. اگر چند session با HITL معلق باشد، ممکن است HITL مربوط به session دیگری برگردد. |
| `frontend/src/hooks/use-hitl-pending.ts` | 41–48 | HITL از API با `context: { task_id }` اضافه می‌شود — فقط task_id؛ هیچ action یا goal برگردانده نمی‌شود. |
| `frontend/src/stores/agent-store.ts` | 285–286 | `respondToHitl` پیام را به WebSocket با session_id اتصال فعلی می‌فرستد. اگر session_id کلاینت با session_id مربوط به HITL برگشتی از API یکی نباشد، پاسخ به session اشتباه می‌رود و Brain آن را دریافت نمی‌کند. |
| `src/aria/core/brain/nodes/hitl.py` | 88–92 | Backend فقط actionهای `approve`, `correct`, `completed`, `reject` را می‌شناسد. `done`, `skip`, `abort`, `retry` در action_handlers نیستند — اگر frontend از API با validActions `["approve","reject","retry"]` استفاده کند، approve باید کار کند. |
| `frontend/src/lib/websocket/connection-manager.ts` | 259 | فقط `hitl_request` هندل می‌شود؛ `hitl.pending_created` هندل نمی‌شود. HITL از طریق polling API (use-hitl-pending) اضافه می‌شود، نه از WebSocket. |

**خلاصه علت دکمه‌ها:** احتمال session mismatch (API ممکن است HITL مربوط به session دیگری برگرداند) یا مشکل در اتصال WebSocket. **باید رفع شود.**

### ۸.۲) علت توضیحات نامفهوم

| فایل | خط/بخش | توضیح |
|------|--------|-------|
| `src/aria/api/routes/hitl.py` | 37–44 | API فقط `request_id`, `reason`, `severity`, `task_id` برمی‌گرداند. **context کامل** (شامل `message`, `goal`) برگردانده نمی‌شود. |
| `src/aria/core/brain/nodes/planner.py` | 339–348 | HITL با `reason="planner_low_confidence"` و `context={message, goal}` ساخته می‌شود، ولی API این context را به frontend نمی‌فرستد. |
| `frontend/src/hooks/use-hitl-pending.ts` | 44 | `context: { task_id }` — فقط task_id؛ message و goal از API نمی‌آیند. |
| `frontend/src/components/organisms/hitl-decision-card.tsx` | 81–89 | نمایش `reason.replace(/_/g, " ")` → "planner low confidence" — اصطلاح فنی، بدون ترجمه یا توضیح کاربرپسند. `context.action` و `context.message` فقط وقتی نمایش داده می‌شوند که از API بیایند — که نمی‌آیند. |

**خلاصه علت توضیحات:** API دادهٔ کافی برنمی‌گرداند؛ reason فنی است و ترجمهٔ کاربرپسند ندارد. **باید رفع شود.**

### ۸.۳) تایم‌اوت ۳۰۰ ثانیه و عدم واکنش به اتمام زمان

**مشکل ۱:** ۳۰۰ ثانیه (۵ دقیقه) برای HITL خیلی زیاد است — کاربر باید زودتر تصمیم بگیرد.

**مشکل ۲:** وقتی زمان تمام می‌شود، هیچ اتفاقی نمی‌افتد — کارت HITL همچنان نمایش داده می‌شود، هیچ پیام «منقضی شد» یا «زمان تمام شد» نمایش داده نمی‌شود.

#### علت ریشه‌ای (دقیق)

| فایل | خطوط | علت |
|------|------|-----|
| `src/aria/core/brain/state.py` | 149 | `timeout_seconds: int = 300` — مقدار پیش‌فرض ۳۰۰ ثانیه. |
| `src/aria/core/brain/nodes/planner.py` | 349 | `timeout_seconds=300` — planner هنگام ساخت HITL از همین مقدار استفاده می‌کند. |
| `frontend/src/hooks/use-hitl-pending.ts` | 47 | `timeout: 300` — مقدار هاردکد در frontend. |
| `src/aria/core/brain/nodes/hitl.py` | 65–72 | هنگام timeout، فقط `return` می‌کند؛ **هیچ‌کدام** از این کارها انجام نمی‌شود: به‌روزرسانی `hitl:{session_id}` به `status="timeout"`، فراخوانی `hitl_pending_remove(session_id)`، emit کردن event برای frontend. |
| `src/aria/core/brain/nodes/hitl.py` | 103–122 | `_wait_for_response` بعد از timeout فقط `return None` می‌کند. state در Redis با `status="pending"` می‌ماند. |
| `src/aria/api/routes/hitl.py` | 34 | API فقط وقتی `status != "pending"` است `pending: None` برمی‌گرداند. چون backend هرگز status را به "timeout" تغییر نمی‌دهد، API همیشه همان HITL را برمی‌گرداند. |
| `frontend/src/components/organisms/hitl-decision-card.tsx` | 44–52 | تایمر فقط `setRemaining` می‌کند. وقتی `remaining === 0` می‌شود، **هیچ handler یا useEffect** برای حذف کارت، نمایش پیام «منقضی شد»، یا همگام‌سازی با backend وجود ندارد. |
| `frontend/src/stores/agent-store.ts` | 176–181 | `removeHitlRequest` فقط هنگام کلیک Approve/Reject فراخوانی می‌شود. در صورت timeout، هیچ‌جا فراخوانی نمی‌شود. |

**خلاصه:** Backend هنگام timeout cleanup نمی‌کند؛ frontend تایمر محلی دارد و با backend همگام نیست؛ هیچ event یا API برای اطلاع‌رسانی timeout به frontend وجود ندارد.

#### نحوهٔ رفع

1. **`src/aria/core/brain/nodes/hitl.py`** (حدود خطوط 65–72):
   - قبل از `return` در حالت timeout:
     - `hitl_state["status"] = "timeout"`
     - `await store.set_session_state(key, hitl_state)`
     - `await store.hitl_pending_remove(session_id)` (در صورت وجود)
   - emit کردن event (مثلاً `HITL_TIMEOUT` یا استفاده از `AGENT_ERROR`) تا frontend مطلع شود.

2. **`src/aria/api/routes/hitl.py`** (حدود خط 34):
   - در `latest_pending`، اگر `hitl_state.get("status")` برابر `"timeout"` یا `"responded"` باشد، `pending: None` برگردانده شود.

3. **`frontend/src/components/organisms/hitl-decision-card.tsx`** (حدود خطوط 47–52):
   - افزودن `useEffect` برای `remaining === 0`:
     - فراخوانی callback (مثلاً `onTimeout?.(id)`) یا `removeHitlRequest(id)` از store
     - نمایش پیام «زمان تمام شد» یا مخفی کردن کارت

4. **کاهش timeout:**
   - `src/aria/core/brain/state.py`: مثلاً `timeout_seconds: int = 90`
   - `src/aria/core/brain/nodes/planner.py`: `timeout_seconds=90` (یا مقدار configurable)
   - `frontend/src/hooks/use-hitl-pending.ts`: استفاده از مقدار برگشتی از API به‌جای هاردکد ۳۰۰

### ۸.۴) اقدامات لازم برای رفع (خلاصه)

1. **API `/api/hitl/latest_pending`:** برگرداندن `context` کامل از `hitl_state["request"]` (شامل `message`, `goal`, `action`).
2. **API:** در صورت چند session معلق، اولویت با session_id کلاینت (یا پارامتر session_id در درخواست).
3. **Frontend:** ترجمهٔ reasonهای فنی به متن قابل فهم.
4. **Frontend:** نمایش context.message و context.goal در HITLDecisionCard.
5. **Backend hitl.py:** هنگام timeout، به‌روزرسانی status و حذف از pending؛ emit event برای frontend.
6. **API hitl.py:** نادیده گرفتن HITLهای با status غیر از "pending".
7. **Frontend hitl-decision-card.tsx:** واکنش به `remaining === 0` (حذف کارت یا نمایش «منقضی شد»).
8. **کاهش timeout:** از ۳۰۰ به ۹۰ ثانیه (یا مقدار configurable).

---

## 6) Summary

| Criterion | Status |
|-----------|--------|
| **HITL visible?** | Yes (sticky banner, badge, pending item) |
| **Approval successful?** | No — دکمه‌ها کار نمی‌کنند |
| **Output visible?** | Pending |
| **File created?** | No |
| **دکمه‌ها درست کار می‌کنند؟** | No |
| **توضیحات برای کاربر قابل فهم است؟** | No |
| **۳۰۰ ثانیه مناسب است؟** | No — خیلی زیاد |
| **وقتی زمان تمام می‌شود واکنشی داریم؟** | No |

**Final Verdict:** **FAIL** — HITL قابل مشاهده است ولی دکمه‌ها کار نمی‌کنند، توضیحات نامفهوم است، و مدیریت timeout وجود ندارد.

---

## Next Steps

**این مشکلات حتماً باید رفع شوند:**

1. **Fix دکمه‌های HITL:** رفع session mismatch احتمالی؛ اطمینان از ارسال پاسخ به session صحیح؛ بررسی اتصال WebSocket.
2. **بهبود توضیحات:** گسترش API برای برگرداندن context کامل؛ ترجمهٔ reasonهای فنی؛ نمایش goal و message قابل فهم در UI.
3. **کاهش و مدیریت timeout:** کاهش از ۳۰۰ به ~۹۰ ثانیه؛ در backend هنگام timeout، cleanup و emit event؛ در frontend، واکنش به اتمام زمان (حذف کارت یا نمایش «منقضی شد»).
4. پس از رفع مشکلات، تست مجدد و تأیید completion و ایجاد فایل.
