# گزارش فاز ۳۹: Background QLoRA Orchestrator (User-Invisible)

> تاریخ: 2026-02-09  
> وضعیت: تکمیل شده

---

## ✅ کارهای انجام‌شده

### 1) R&D برای استراتژی کم‌فشار و باکیفیت

منابع بررسی‌شده:
- QLoRA paper: https://arxiv.org/abs/2305.14314
- PEFT docs: https://huggingface.co/docs/peft/index
- TRL SFT Trainer: https://huggingface.co/docs/trl/en/sft_trainer
- BitsAndBytes quantization: https://huggingface.co/docs/transformers/en/quantization/bitsandbytes
- Unsloth docs: https://docs.unsloth.ai/
- vLLM LoRA serving: https://docs.vllm.ai/en/v0.15.0/features/lora/
- NVIDIA `nvidia-smi`: https://docs.nvidia.com/deploy/nvidia-smi/

نتیجه R&D:
- برای UX بهتر، آموزش باید offline/batch و فقط در زمان idle اجرا شود.
- برای جلوگیری از فشار VRAM/RAM:
  - 4-bit loading
  - paged optimizer
  - gradient checkpointing
  - batch کوچک + accumulation بیشتر

### 2) پیاده‌سازی policy پس‌زمینه

- فایل جدید:
  - `src/aria/core/models/qlora_background.py`
- شامل:
  - `ResourceSnapshot`
  - `QLoRABackgroundPolicy`
  - متد `should_run(...)` با معیارهای CPU/RAM/GPU/VRAM
  - توقف خودکار با process policy (allow/deny list)

### 3) ارتقای pipeline QLoRA برای execution واقعی

- فایل:
  - `src/aria/core/models/qlora_pipeline.py`
- اضافه شد:
  - lifecycle state کامل‌تر (`planned/running/trained/evaluated/promoted/failed`)
  - `attempts`, `priority`, `next_retry_at`, `last_error`
  - متدهای:
    - `next_pending_run()`
    - `mark_running(...)`
    - `mark_training_failed(...)`
    - `requeue(...)`
  - `build_training_command(..., low_impact=True)` با:
    - `--load_in_4bit true`
    - `--optim paged_adamw_8bit`
    - `--gradient_checkpointing true`
    - batch کم و accumulation بیشتر

### 4) worker پس‌زمینه (idle-aware)

- فایل جدید:
  - `scripts/llm/qlora_background_worker.py`
- رفتار:
  - snapshot از CPU/RAM (psutil) + GPU/VRAM (`nvidia-smi`)
  - snapshot از user-idle روی ویندوز (`GetLastInputInfo`)
  - defer خودکار در زمان شلوغی
  - محدودسازی threadهای CPU (OMP/MKL/NUMEXPR)
  - اجرای chunkهای کوتاه (micro-training)
  - ثبت success/failure و backoff retry

### 5) تنظیمات عملیاتی

- فایل:
  - `config/qlora.yaml`
- پارامترهای جدید:
  - `cpu_percent_max`
  - `ram_percent_max`
  - `gpu_util_percent_max`
  - `gpu_free_vram_mb_min`
  - `retry_backoff_seconds`
  - `min_user_idle_seconds`
  - `min_pause_between_runs_seconds`
  - `max_chunk_runtime_seconds`
  - `cpu_threads_cap`
  - `low_priority`
  - `pause_when_processes_running`
  - `blocked_processes`
  - `allowed_processes`

### 6) Auto-pause برای بازی/IDE سنگین

- worker اکنون لیست processهای فعال سیستم را می‌خواند.
- اگر process در `blocked_processes` باشد، training defer می‌شود.
- اگر همان process در `allowed_processes` باشد، block override می‌شود.
- این بخش برای جلوگیری از فشار در زمان کار واقعی کاربر اضافه شد.

### 7) توقف هوشمند حین اجرا (Runtime Pressure Stop)

- مانیتورینگ فقط pre-check نیست؛ حین اجرای train هم ادامه دارد.
- اگر فشار سیستم برای چند نمونه متوالی بالا بماند:
  - chunk جاری terminate می‌شود،
  - run به `failed` نمی‌رود،
  - run به `planned` برمی‌گردد و با cooldown امن دوباره صف می‌شود.
- پارامترهای جدید:
  - `pressure_check_interval_seconds`
  - `pressure_grace_samples`
  - `cooldown_after_pressure_seconds`
- متد جدید:
  - `mark_training_paused(...)` در `QLoRAPipeline`

---

## 🧪 اعتبارسنجی

### Unit Tests
```bash
.venv\Scripts\python.exe -m pytest tests\unit\core\test_qlora_pipeline.py tests\unit\core\test_qlora_background.py -q
```
- نتیجه: `5 passed`

### Unit Tests (بعد از auto-pause process policy)
```bash
.venv\Scripts\python.exe -m pytest tests\unit\core\test_qlora_background.py tests\unit\core\test_qlora_pipeline.py -q
```
- نتیجه: `10 passed`
- تست‌های جدید:
  - block on heavy process
  - allow override via `allowed_processes`
  - pressure pause lifecycle (`mark_training_paused`)

### Unit Tests (بعد از Runtime Pressure Stop)
```bash
.venv\Scripts\python.exe -m pytest tests\unit\core\test_qlora_background.py tests\unit\core\test_qlora_pipeline.py -q
```
- نتیجه: `14 passed`
- تست‌های تکمیلی جدید:
  - یکتابودن `run_id` در enqueue سریع چند run
  - صحت quoting فرمان train در ویندوز برای pathهای دارای فاصله
  - استفاده از Python فعال (`sys.executable`) در ساخت فرمان train

### Worker Smoke (Dry Run)
```bash
.venv\Scripts\python.exe scripts\llm\qlora_background_worker.py --once --dry-run
```
- نتیجه: worker اجرا شد و به‌درستی در حالت سیستم شلوغ defer کرد (`cpu_busy`).

### Task Scheduler (Windows)
```bash
powershell -ExecutionPolicy Bypass -File scripts\llm\register_qlora_worker_task.ps1 -EveryMinutes 60
schtasks /Run /TN "ARIA-QLoRA-Background-Worker"
schtasks /Query /TN "ARIA-QLoRA-Background-Worker" /FO LIST /V
```
- نتیجه:
  - task ثبت شد.
  - اجرای دستی task موفق بود (`Last Result: 0`).
  - worker به‌صورت `--once` هر ۶۰ دقیقه اجرا می‌شود (anti-pressure).

---

## 📌 نتیجه نهایی

- آموزش QLoRA اکنون می‌تواند بدون اختلال محسوس برای کاربر، در پس‌زمینه اجرا شود.
- استراتژی اجرا resource-aware است و روی سیستم 8GB VRAM به‌صورت محافظه‌کارانه تنظیم شده.
- مسیر کامل lifecycle برای queue/retry/error handling فعال است.

---

## 🔄 Update (2026-02-09) - UI Integration + API Contract Hardening

### ✅ مشکلات پیدا شده و رفع‌شده

1. **عدم نمایش وضعیت adaptive/qlora در UI**
- رفع شد با افزودن فیلدهای جدید در health API:
  - `llm_adaptive_routing`
  - `qlora_background_worker`
  - `qlora_pending_runs`
  - `qlora_running_runs`
- فایل‌ها:
  - `src/aria/api/routes/metrics.py`
  - `frontend/src/hooks/use-metrics.ts`
  - `frontend/src/types/models.ts`
  - `frontend/src/components/organisms/system-health.tsx`

2. **خرابی دکمه‌های Data Transparency در Settings**
- علت: endpointهای `data-governance` در backend وجود نداشت.
- رفع شد با پیاده‌سازی کامل routeها:
  - `POST /api/data-governance/delete/{category}`
  - `POST /api/data-governance/reset-skills`
  - `POST /api/data-governance/revoke-access`
  - `GET /api/data-governance/export-summary`
- فایل‌ها:
  - `src/aria/api/routes/data_governance.py`
  - `src/aria/api/main.py`

### 🧪 اعتبارسنجی update

```bash
.venv\Scripts\python.exe -m pytest tests\integration\test_api.py tests\integration\test_data_governance_api.py -q
```
- نتیجه: `7 passed`

```bash
cd frontend
npm run lint
npm run build
```
- نتیجه: هر دو پاس

---

## 🔎 Audit تکمیلی (2026-02-09) - Hardening بعد از بازبینی دقیق

### ✅ ایرادهای مهم کشف‌شده و رفع‌شده

1. **احتمال overwrite شدن runها در queue (Critical)**
- علت: `run_id` با دقت ثانیه ساخته می‌شد و در ثبت سریع چند run امکان collision داشت.
- رفع:
  - تولید `run_id` یکتا با microsecond + fallback امن
  - فایل: `src/aria/core/models/qlora_pipeline.py`

2. **شکنندگی اجرای command روی ویندوز برای pathهای دارای space (High)**
- علت: استفاده از `shlex.join` برای اجرای shell روی Windows می‌توانست quoting را ناسازگار کند.
- رفع:
  - استفاده از `subprocess.list2cmdline` در ویندوز و حفظ `shlex.join` برای سایر OSها
  - فایل: `src/aria/core/models/qlora_pipeline.py`

3. **پوشش تست ناکافی برای دو ریسک بالا (High)**
- رفع:
  - افزودن تست واحد برای run-id uniqueness
  - افزودن تست واحد برای quoting command در ویندوز
  - فایل: `tests/unit/core/test_qlora_pipeline.py`

### 🧪 اعتبارسنجی مجدد پس از Hardening

```bash
.venv\Scripts\python.exe -m pytest tests\unit\core\test_qlora_pipeline.py tests\unit\core\test_qlora_background.py -q
```
- نتیجه: `14 passed`

```bash
.venv\Scripts\python.exe -m pytest tests\integration\test_api.py tests\integration\test_data_governance_api.py -q
```
- نتیجه: `7 passed`

```bash
.venv\Scripts\python.exe scripts\llm\qlora_background_worker.py --once --dry-run
```
- نتیجه: worker طبق policy در وضعیت شلوغی سیستم defer شد (`cpu_busy`) و رفتار محافظه‌کارانه درست است.

### ✅ Hardening تکمیلی (Shell-Safe Execution)

4. **ریسک shell parsing/injection در اجرای training command (High)**
- علت: اجرای command string با `shell=True` در worker می‌توانست شکنندگی quoting و ریسک injection ایجاد کند.
- رفع:
  - worker به اجرای argv (`shell=False`) مهاجرت شد.
  - pipeline متد `prepare_training_execution(...)` برای تولید هم‌زمان `args` و `command` گرفت.
  - فایل‌ها:
    - `scripts/llm/qlora_background_worker.py`
    - `src/aria/core/models/qlora_pipeline.py`

---

## 🔄 Runtime Fixes (2026-02-10) - Metrics API Stability

### ✅ مشکلات runtime کشف‌شده و رفع‌شده

1. **خطای تکراری در لاگ: `StateStore has no attribute get`**
- علت: endpointهای metrics از API اشتباه (`store.get`) استفاده می‌کردند، درحالی‌که `StateStore` از `cache_get/cache_set` استفاده می‌کند.
- رفع:
  - migration به `cache_get` با fallback backward-compatible
  - حذف log-noise ناشی از attribute error
  - فایل: `src/aria/api/routes/metrics.py`

2. **check سنگین و کند Kafka در health endpoint**
- علت: بررسی Kafka از مسیر event-bus می‌توانست side-effect و کندی ایجاد کند.
- رفع:
  - استفاده از `check_kafka()` (socket-based lightweight check)
  - فایل: `src/aria/api/routes/metrics.py`

3. **پاسخ کند health در شرایط cold/warm-up مدل‌ها**
- رفع:
  - اضافه‌کردن fast mode برای `check_ollama` در مسیر UI (`check_ollama(fast=True)`)
  - در fast mode فقط ثبت/وجود مدل‌ها چک می‌شود و status `llm_brain/llm_eye/llm_coder` به شکل `registered|missing` گزارش می‌شود
  - probe عمیق همچنان برای مسیرهای غیر-UI قابل استفاده است
  - فایل: `src/aria/api/routes/metrics.py`
  - فایل: `src/aria/core/resilience/checks.py`

4. **عدم وجود endpoint جمع‌آوری web-vitals (Low)**
- علت: frontend به‌صورت best-effort می‌توانست `POST /api/metrics/web-vitals` ارسال کند ولی endpoint نداشت.
- رفع:
  - افزودن route `POST /api/metrics/web-vitals`
  - فایل: `src/aria/api/routes/metrics.py`

5. **نمایش رنگ وضعیت‌های سالم به‌صورت amber در UI (Low UX)**
- علت: `enabled` و `registered` در legend سلامت به‌عنوان healthy طبقه‌بندی نشده بودند.
- رفع:
  - mapping جدید رنگ: `healthy/ok/enabled/registered/connected/active/running` → سبز
  - فایل: `frontend/src/components/organisms/system-health.tsx`

6. **کنترل گمراه‌کننده Language Toggle (Low UX)**
- علت: دکمه زبان در TopBar قابل کلیک بود اما هیچ عملی انجام نمی‌داد.
- رفع:
  - تبدیل کنترل به حالت `disabled` + tooltip شفاف
  - فایل: `frontend/src/components/layout/top-bar.tsx`

### 🧪 اعتبارسنجی Runtime Fixes

```bash
.venv\Scripts\python.exe -m pytest tests\integration\test_api.py tests\integration\test_data_governance_api.py -q
```
- نتیجه: `8 passed`

```bash
.venv\Scripts\python.exe -c "from fastapi.testclient import TestClient; from aria.api.main import app; c=TestClient(app); print(c.get('/api/metrics/').status_code, c.get('/api/metrics/health').status_code, c.get('/api/metrics/recent-tasks').status_code)"
```
- نتیجه: هر سه endpoint با `200` پاسخ می‌دهند و خطای `StateStore.get` دیگر تکرار نمی‌شود.

```bash
.venv\Scripts\python.exe -c "import time; from fastapi.testclient import TestClient; from aria.api.main import app; c=TestClient(app); t=time.time(); c.get('/api/metrics/health'); print(round(time.time()-t,2))"
```
- نتیجه: latency مسیر `GET /api/metrics/health` در حالت local به حدود ~`1.5s` کاهش یافت (قبلاً چندده ثانیه در cold path مشاهده می‌شد).

---

## 🔄 Runtime Fixes (2026-02-10) - UI Action Reliability + Language Toggle

### ✅ مشکلات runtime کشف‌شده و رفع‌شده

1. **شروع‌نشدن تسک از UI (Critical)**
- علت: mismatch بین فرمت پیام WebSocket در frontend و parser backend.
  - frontend پیام را flat می‌فرستاد.
  - backend عمدتاً payload را از `message.data` می‌خواند.
- رفع:
  - backend به حالت backward-compatible ارتقا یافت و هم پیام legacy و هم envelope جدید را می‌پذیرد.
  - command payloadهای nested (`payload.goal`) هم پشتیبانی شد.
  - فایل: `src/aria/api/websocket/server.py`

2. **ناسازگاری نوع پیام‌های انسانی (High)**
- علت: frontend از `human_action` استفاده می‌کرد ولی backend انتظار `chat/click/type` داشت.
- رفع:
  - backend اکنون `human_action` را هم می‌پذیرد و با `action` به `chat/click/type` map می‌کند.
  - frontend `sendChat` به پیام canonical (`type=chat`) مهاجرت کرد.
  - فایل‌ها:
    - `src/aria/api/websocket/server.py`
    - `frontend/src/stores/agent-store.ts`

3. **نبود envelope استاندارد `data` در ارسال WS از frontend (High)**
- رفع:
  - `sendWsMessage` به قالب canonical مهاجرت کرد:
    - `{"type": "...", "data": {...}}`
  - برای سازگاری، کلیدهای flat هم موقتاً نگه‌داری شدند.
  - فایل: `frontend/src/lib/websocket/connection-manager.ts`

4. **Language toggle غیرفعال و بدون اثر (UX)**
- رفع:
  - فعال‌سازی واقعی toggle زبان (`EN/FA`) در TopBar
  - ذخیره locale در `localStorage`
  - اعمال `lang/dir` روی document (`ltr/rtl`) در runtime
  - اتصال Settings > Language به state واقعی locale
  - فعال‌سازی toggle زبان در Command Palette
  - فایل‌ها:
    - `frontend/src/components/layout/top-bar.tsx`
    - `frontend/src/components/providers/locale-provider.tsx` (جدید)
    - `frontend/src/components/providers/providers.tsx`
    - `frontend/src/components/organisms/command-palette.tsx`
    - `frontend/src/app/settings/page.tsx`
    - `frontend/src/lib/i18n/client.ts` (جدید)

5. **عدم ترجمه بخش‌های اصلی UI بعد از toggle (UX)**
- رفع:
  - اتصال ترجمه‌های اصلی به `messages/en|fa` در بخش‌های حیاتی:
    - Sidebar
    - TopBar
    - Dashboard
    - Task View
    - HITL Center
    - TaskControlPanel
  - به‌روزرسانی کلیدهای پیام مرتبط در:
    - `frontend/src/messages/en.json`
    - `frontend/src/messages/fa.json`

### 🧪 اعتبارسنجی

```bash
cd frontend
npm run lint
npm run build
```
- نتیجه: هر دو پاس.

```bash
.venv\Scripts\python.exe -m pytest tests\integration\test_websocket.py tests\integration\test_api.py -q
```
- نتیجه: `9 passed`

```bash
.venv\Scripts\python.exe -m pytest tests\integration\test_websocket.py -q
```
- نتیجه: `4 passed`
- پوشش جدید:
  - command payload compatibility (legacy + data envelope)
  - human action compatibility (`human_action` + `chat`)
  - round-trip websocket ack برای `command.start` روی endpoint واقعی

---

## 🔄 Runtime Hardening (2026-02-10) - Task Execution Stability + Screenshot Stream

### ✅ مشکلات گزارش‌شده از لاگ واقعی و رفع‌شده

1. **Taskهای background در مسیر REST نیاز به محافظ exception داشتند (High)**
- مشکل: در `auto_execute` مسیر `/api/tasks/`، اجرای مستقیم `brain.run(...)` می‌توانست در شکست‌های runtime به task-level noise و state نامشخص ختم شود.
- رفع:
  - افزودن wrapper امن `_run_brain_task(...)` با:
    - set وضعیت اولیه `running`
    - نرمال‌سازی وضعیت پایانی (`completed/failed/blocked/stopped`)
    - ثبت `error` روی شکست
  - فایل: `src/aria/api/routes/tasks.py`

2. **نشت screenshot streaming بعد از پایان/شکست run (High)**
- مشکل: اگر run سریع fail می‌شد (یا early-exit)، حلقه screenshot ممکن بود فعال بماند و log-noise تولید کند.
- رفع:
  - توقف قطعی streamer در `finally` داخل `_run_brain_session(...)`
  - توقف session-aware در دستور `stop`
  - فایل: `src/aria/api/websocket/server.py`

3. **مدیریت session در screenshot streamer کامل نبود (Medium)**
- رفع:
  - افزودن `session_id` فعال داخل streamer
  - اگر session جدید شروع شود، stream قبلی stop شود
  - `stop(session_id)` برای توقف دقیق همان session
  - تشخیص resilient برای پیام `Browser page not set` با match مقاوم (`lower/contains`)
  - فایل: `src/aria/api/websocket/screenshot_stream.py`

4. **پایداری failover از Redis در خطاهای runtime (Medium)**
- مشکل: در خطای نهایی Redis، client قبلی می‌توانست session جاری را در وضعیت noisy نگه دارد.
- رفع:
  - در انتهای retry ناموفق، اتصال Redis به‌صورت محافظه‌کارانه disconnect می‌شود تا مسیر reconnect/failover روی call بعدی فعال شود.
  - فایل: `src/aria/adapters/redis/state_store.py`

### 🧪 اعتبارسنجی

```bash
.venv\Scripts\python.exe -m pytest tests\integration\test_tasks_domain_resolution.py tests\integration\test_websocket.py tests\integration\test_user_context_api.py::TestProfile::test_upload_resume_handles_locked_temp_file tests\integration\test_api.py::test_create_task tests\integration\test_api.py::test_create_task_auto_domain_routes_to_desktop -q
```
- نتیجه: `16 passed`

```bash
.venv\Scripts\python.exe -m pytest tests\unit\test_working_memory.py tests\unit\core\brain\test_graph_resilience.py tests\unit\adapters\test_redis_state_store.py tests\unit\plugins\test_desktop.py tests\unit\test_desktop_adapter.py -q
```
- نتیجه: `17 passed`

```bash
npm run lint --prefix frontend
npm run build --prefix frontend
```
- نتیجه: هر دو پاس.
