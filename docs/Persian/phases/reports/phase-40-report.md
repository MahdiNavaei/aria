# گزارش فاز ۴۰: ممیزی جامع فازها + تثبیت اتصال Front/Back/UI (گام ۱ از ۶)

تاریخ: 2026-02-10

## هدف
ممیزی end-to-end تمام گزارش‌های فازها در مسیر `Docs/Persian/phases` و `Docs/Persian/phases/reports` و تطبیق با پیاده‌سازی واقعی در `backend`, `frontend`, و UI فعلی (Next.js).

## روش ممیزی
- اسکن کل فازها و ریپورت‌ها (۴۱ فاز + ۴۱ گزارش).
- استخراج خودکار:
  - ارجاعات فایل (src/frontend/tests/config/scripts/vendor)
  - endpointهای API/WS
- تطبیق با مسیرهای واقعی FastAPI از طریق introspection `aria.api.main:app`.
- تطبیق endpointهای مصرف‌شده در frontend با backend.
- بازبینی مستقیم لاگ‌های اجرایی و رفع خطاهای runtime مهم.

## نتیجه ممیزی (Snapshot)
- تعداد فازهای بررسی‌شده: `41`
- تعداد گزارش‌های بررسی‌شده: `41`
- تعداد ارجاعات فایل در مستندات: `783`
- ارجاعات فایل ناموجود: `73`
  - عمدتاً موارد roadmap/legacy یا مسیرهای قدیمی UI قبلی (Streamlit/React قدیمی)
- endpointهای مصرف‌شده در frontend: `41`
- routeهای ثبت‌شده واقعی در backend: `83`
- endpointهای مستنداتی که در backend فعلی وجود ندارند: `13`
  - عمدتاً auth/tenant/onboarding/tags/users/me که در scope فعلی فعال نیستند.

فایل خروجی ممیزی:
- `reports/phase_audit_summary_v3.json`

## مشکلات بحرانی کشف‌شده از لاگ و رفع‌شده

### 1) شکست Task Run هنگام خطای Redis
علائم: کرش در Planner/Memory و `Task exception was never retrieved`.

رفع:
- تحمل خطا در Memory Manager برای هر tier به‌صورت مستقل (working/episodic/semantic)
- جلوگیری از fail-hard در Planner هنگام build context
- مقاوم‌سازی Brain run در سطح graph (fail-safe + برگرداندن state با `FAILED`)

فایل‌ها:
- `src/aria/core/memory/manager.py`
- `src/aria/core/brain/nodes/planner.py`
- `src/aria/core/brain/graph.py`

### 2) نبود event context استاندارد برای Brain
علائم: `Event context not initialized` و عدم مشاهده برخی رویدادها در UI.

رفع:
- اجرای Brain داخل `event_context` برای داشتن `session_id/trace_id` معتبر در رویدادها.

فایل:
- `src/aria/core/brain/graph.py`

### 3) ناپایداری emission رویدادها در صورت خطای bus
علائم: احتمال قطع جریان به‌دلیل خطای رویداد.

رفع:
- best-effort کردن emission در نودها (catch گسترده‌تر به‌جای RuntimeError-only).

فایل‌ها:
- `src/aria/core/brain/nodes/executor.py`
- `src/aria/core/brain/nodes/observer.py`
- `src/aria/core/brain/nodes/hitl.py`
- `src/aria/core/brain/nodes/planner.py`

### 4) عدم نمایش درست پیام‌های WebSocket در UI
علائم: «تسک شروع می‌شد ولی در UI خروجی/پیشرفت کافی دیده نمی‌شد».

رفع:
- اصلاح parser فرانت برای payloadهای `screenshot/event/step`
- استخراج source/message معنادار از event_type/payload
- اضافه‌کردن اجرای Brain به‌صورت wrapper در WS server با push وضعیت نهایی به UI

فایل‌ها:
- `frontend/src/lib/websocket/connection-manager.ts`
- `src/aria/api/websocket/server.py`

### 5) سختی route domain برای فارسی
علائم: متن‌های فارسی بهتر route نمی‌شدند.

رفع:
- افزودن keywordهای فارسی/دو‌زبانه در Task Router.

فایل:
- `src/aria/core/router/task_router.py`

### 6) خطای احتمالی task read با store ناپایدار
رفع:
- محافظت بیشتر endpoint `GET /api/tasks/{task_id}` در خطای store.

فایل:
- `src/aria/api/routes/tasks.py`

### 7) هماهنگی پورت API/WS با frontend در `run.bat`
علائم: در صورت تغییر پورت backend، فرانت به endpoint اشتباه وصل می‌شد.

رفع:
- تزریق خودکار `NEXT_PUBLIC_API_URL` و `NEXT_PUBLIC_WS_URL` بر اساس پورت واقعی runtime.

فایل:
- `run.bat`

## اعتبارسنجی
- Backend tests:
  - `tests/integration/test_api.py`
  - `tests/integration/test_websocket.py`
  - `tests/unit/test_working_memory.py`
  - `tests/unit/adapters/test_redis_state_store.py`
  - نتیجه: `23 passed`
- Frontend:
  - `npm run lint --prefix frontend` ✅
  - `npm run build --prefix frontend` ✅

## جمع‌بندی گام ۱
گام ۱ (ممیزی جامع + تطبیق front/back/UI) انجام شد و خطاهای runtime بحرانی لاگ نیز رفع شدند.  
گپ‌های باقیمانده عمدتاً مربوط به featureهای خارج از scope فعلی (auth/tenant/onboarding) یا مسیرهای legacy در مستندات هستند و به‌عنوان backlog مستند شدند.
