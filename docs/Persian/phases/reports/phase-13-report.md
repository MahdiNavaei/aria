# گزارش تکمیل فاز ۱۳: Observability + Latency Budget + Windows Signals

> **تاریخ:** 2026-02-06  
> **وضعیت:** ✅ تکمیل شد  
> **بازبینی نهایی:** 2026-02-06

---

## 🎯 خلاصه فاز

در این فاز سه سیستم کلیدی observability پیاده‌سازی شدند:

1. **Observability پایه** — Prometheus metrics، Correlation ID middleware، health endpoint بهبودیافته
2. **Latency Budget System** — بودجه زمانی برای عملیات‌ها با decision engine
3. **Windows-Specific Signals** — سیگنال‌های مخصوص UIRef، Window، Desktop
4. **SLO-First Management** — تعریف SLO، تخصیص بودجه، enforce کردن compliance

---

## ✅ کارهای انجام‌شده

### ۱) Config Files
- `config/observability.yaml` — تنظیمات logging, metrics, tracing, health
- `config/slo.yaml` — SLO definitions برای user-facing و service-level
- `src/aria/__init__.py` — اضافه شدن `__version__ = "0.1.0"`

### ۲) Correlation ID Middleware
- `src/aria/api/middleware/correlation.py` — استخراج/تولید trace_id، session_id، request_id
- Context variables (`ContextVar`) برای propagation در request context
- اضافه شدن هدرهای X-Trace-ID، X-Session-ID، X-Request-ID به response
- توابع کمکی: `get_trace_id()`, `get_session_id()`, `get_request_id()`, `get_correlation_ids()`

### ۳) Prometheus Metrics (Optional Dependency)
- `src/aria/observability/prometheus.py` — تمام metrics با optional import
- پشتیبانی از حالت بدون `prometheus_client` (graceful fallback)
- متریک‌های تعریف‌شده:
  - Task: `aria_tasks_total`, `aria_task_duration_seconds`, `aria_tasks_in_progress`
  - Step: `aria_steps_total`, `aria_step_duration_seconds`
  - Model: `aria_model_inference_seconds`, `aria_model_tokens_total`
  - Safety: `aria_safety_blocks_total`, `aria_safety_hitl_requests_total`
  - Error: `aria_errors_total`
  - System: `aria_active_sessions`, `aria_vram_usage_bytes`, `aria_info`
- Endpoint: `GET /metrics` در main.py mount شده

### ۴) Latency Budget System
- **budget.py** — مدل‌های `StepBudget` و `LatencyBudget`
  - محاسبه elapsed/remaining/consumption_percent
  - مکانیزم redistribute_budget و request_extension
  - سریالایز به فرمت dashboard
- **tracker.py** — `BudgetTracker` singleton
  - ایجاد بودجه بر اساس domain (job_apply, desktop, default)
  - شروع/تکمیل step با decision خودکار
  - Decision engine: CONTINUE, REDUCE_REMAINING, EXTEND, ASK_HUMAN, ABORT
- **config.py** — بودجه‌های پیش‌فرض برای هر domain و capability
- **API**: `GET /api/latency/budgets` و `GET /api/latency/budgets/{trace_id}`

### ۵) Windows-Specific Observability Signals
- **signals.py** — مدل `WindowsSignal` و تابع `emit_signal()`
  - ۲۰ نوع سیگنال تعریف‌شده در ۴ دسته: UIRef, Window, Desktop, Automation
  - سطوح: DEBUG, INFO, WARNING, ERROR
  - توابع convenience: `signal_uiref_resolution_failed()`, `signal_window_not_found()`, `signal_unexpected_dialog()`
- **metrics.py** — Prometheus metrics مخصوص Windows (optional)
  - `aria_uiref_resolution_total`, `aria_uiref_resolution_seconds`, `aria_locator_confidence`
  - `aria_window_not_found_total`, `aria_unexpected_dialogs_total`
- **collector.py** — `WindowsSignalCollector` برای تجمیع و تحلیل
  - فیلتر بر اساس trace_id, level, category
  - تحلیل الگوها: repeated UIRef failure, window not found, unexpected dialogs
  - timeline و summary generation

### ۶) SLO-First Latency Management
- **definition.py** — مدل‌های SLO
  - `SLOTarget` با percentile (p50, p90, p95, p99)
  - `SLOBudget` با consume/can_afford
  - `ServiceSLO` و `UserFacingSLO` با budget allocation
  - `ARIA_SLOS`: تعریف SLO برای job_apply (120s), desktop_task (30s), quick_action (5s)
- **allocator.py** — `BudgetAllocator`
  - استراتژی‌های FIXED, PROPORTIONAL, ADAPTIVE, PRIORITY
  - allocate_for_task, consume_budget, can_afford_operation
  - rebalance: انتقال بودجه unused به سرویس‌های نیازمند
- **enforcer.py** — `SLOEnforcer`
  - start_task, can_proceed, record_operation
  - تشخیص violation و handle آن
  - محاسبه percentile latency
  - ViolationHandler با شدت‌های مختلف

### ۷) بهبود Health Checks
- اضافه شدن `GET /health/live` (liveness probe)
- اضافه شدن uptime_seconds به readiness response
- استفاده از `datetime.now(UTC)` جدید

### ۸) به‌روزرسانی API Main
- اضافه شدن `CorrelationMiddleware`
- Mount شدن `GET /metrics` برای Prometheus
- اضافه شدن latency budget routes
- استفاده از `__version__` از پکیج
- فراخوانی `setup_info()` برای Prometheus info metric

---

## 🧪 تست‌ها

### تست‌های نوشته‌شده
| فایل | تعداد تست | موضوع |
|------|----------|-------|
| `test_latency_budget.py` | ۱۶ | StepBudget, LatencyBudget, BudgetTracker, Config |
| `test_windows_signals.py` | ۹ | emit_signal, convenience helpers, Collector |
| `test_slo.py` | ۱۲ | SLOTarget, SLOBudget, Allocator, Enforcer, ViolationHandler |
| `test_correlation.py` | ۲ | Context variables, get/set |

### اجرای تست‌ها
```
.venv\Scripts\python -m pytest tests/unit/observability/ -v
```
**نتیجه فاز ۱۳:** 39 passed in 0.47s

### تست‌های فاز ۱۲ (regression)
```
.venv\Scripts\python -m pytest tests/unit/test_state.py tests/unit/test_executor.py tests/unit/core/test_uiref_resolver.py tests/unit/events/test_event_bus.py tests/integration/test_learning.py -v
```
**نتیجه:** 10 passed, 1 skipped — بدون regression

---

## 📁 فایل‌های ایجاد/ویرایش‌شده

### جدید
```
config/observability.yaml
config/slo.yaml
src/aria/api/middleware/__init__.py
src/aria/api/middleware/correlation.py
src/aria/api/routes/latency.py
src/aria/observability/__init__.py
src/aria/observability/prometheus.py
src/aria/observability/latency/__init__.py
src/aria/observability/latency/budget.py
src/aria/observability/latency/tracker.py
src/aria/observability/latency/config.py
src/aria/observability/windows/__init__.py
src/aria/observability/windows/signals.py
src/aria/observability/windows/metrics.py
src/aria/observability/windows/collector.py
src/aria/observability/slo/__init__.py
src/aria/observability/slo/definition.py
src/aria/observability/slo/allocator.py
src/aria/observability/slo/enforcer.py
tests/unit/observability/__init__.py
tests/unit/observability/test_latency_budget.py
tests/unit/observability/test_windows_signals.py
tests/unit/observability/test_slo.py
tests/unit/observability/test_correlation.py
```

### ویرایش‌شده
```
src/aria/__init__.py              # + __version__
src/aria/api/main.py              # + middleware, /metrics, latency routes
src/aria/api/routes/health.py     # + /health/live, uptime
```

---

## ✅ چک‌لیست فاز ۱۳

### Observability پایه
- [x] `/metrics` endpoint با فرمت Prometheus کار می‌کند
- [x] Custom metrics (tasks, steps, models) تعریف شده
- [x] CorrelationMiddleware trace_id و session_id را propagate می‌کند
- [x] Headers در response اضافه می‌شوند
- [x] Health checks همه سرویس‌ها را بررسی می‌کنند
- [x] `/health/live` و `/health/ready` کار می‌کنند

### Latency Budget
- [x] LatencyBudget و StepBudget models تعریف شده
- [x] BudgetTracker بودجه‌ها را track می‌کند
- [x] Decision engine تصمیم می‌گیرد (continue, abort, ask human)
- [x] `/api/latency/budgets` endpoint کار می‌کند
- [x] Budget events با to_dashboard_dict() آماده هستند

### Windows Signals
- [x] WindowsSignal model تعریف شده
- [x] Signal types برای UIRef، Window، Desktop تعریف شده (۲۰ نوع)
- [x] emit_signal() سیگنال‌ها را log می‌کند
- [x] Prometheus metrics برای Windows signals تعریف شده (optional)
- [x] WindowsSignalCollector برای تحلیل کار می‌کند

### SLO-First Latency Management
- [x] `UserFacingSLO` و `ServiceSLO` models تعریف شده
- [x] `SLOTarget` با percentile targets (p50, p90, p95, p99)
- [x] `BudgetAllocator` با استراتژی‌های مختلف
- [x] `SLOEnforcer` برای enforce کردن SLO در runtime
- [x] `ViolationHandler` برای handle کردن violations
- [x] `ARIA_SLOS` با pre-defined SLOs (job_apply, desktop_task, quick_action)
- [x] `can_proceed()` و `record_operation()` پیاده‌سازی شده
- [x] تست‌ها pass می‌شوند (39 تست)

---

## 🔍 باگ‌های شناسایی و رفع‌شده در بازبینی

### باگ ۱: FastAPIError در latency route
**فایل:** `src/aria/api/routes/latency.py`  
**مشکل:** نوع بازگشتی `JSONResponse | dict` در `get_budget()` باعث خطای FastAPI می‌شد.  
**رفع:** اضافه کردن `response_model=None` به دکوراتور `@router.get`.

### باگ ۲: DeprecationWarning — `on_event` در WebSocket server
**فایل:** `src/aria/api/websocket/server.py` (از فاز قبلی)  
**مشکل:** استفاده از `@app.on_event("startup")` و `@app.on_event("shutdown")` که deprecated شده‌اند.  
**رفع:** تبدیل به `lifespan` context manager با `@asynccontextmanager`.

### باگ ۳: EventType‌های ناموجود در WebSocket server
**فایل:** `src/aria/api/websocket/server.py` (از فاز قبلی)  
**مشکل:** ارجاع به `EventType.EYE_SCREENSHOT_CAPTURED` و `EventType.BRAIN_HITL_REQUESTED` که در enum `EventType` وجود ندارند. همچنین `event.timestamp` به‌جای `event.produced_at`.  
**رفع:** تغییر به `EventType.EYE_PERCEPTION_COMPLETED` و `EventType.HUMAN_ACTION_RECEIVED` و اصلاح `event.produced_at`.

### باگ ۴: DeprecationWarning — pytest-asyncio config
**فایل:** `pyproject.toml`  
**مشکل:** تنظیم `asyncio_default_fixture_loop_scope` تعریف نشده بود و هشدار ایجاد می‌کرد.  
**رفع:** اضافه کردن `asyncio_default_fixture_loop_scope = "function"`.

### تأیید نهایی
- تمام ۴۹ تست pass (با `-W error::DeprecationWarning`)
- تمام import ها بدون خطا
- FastAPI app با ۲۹ route بارگذاری می‌شود
- **صفر** هشدار و **صفر** خطا

---

## نکات فنی

- **prometheus_client**: اختیاری است. تمام metrics با `try/except ImportError` محافظت شده‌اند. اگر نصب نباشد، helper functionها no-op هستند.
- **OpenTelemetry**: instrumentation قبلاً در `utils/tracing.py` وجود داشت. FastAPI instrumentation نیاز به نصب `opentelemetry-instrumentation-fastapi` دارد (اختیاری).
- **datetime**: تمام کدها از `datetime.now(UTC)` جدید استفاده می‌کنند.
- **Coding style**: مطابق با الگوهای موجود پروژه: `from __future__ import annotations`، type hints کامل، noqa comments.

---

## R&D Audit and Fixes (2026-02-07)

### New Files (1)

| File | Purpose |
|------|---------|
| `src/aria/api/middleware/metrics.py` | Per-request Prometheus HTTP metrics (request_duration_seconds Histogram + requests_total Counter) |

### Fixes

| Item | Fix |
|------|-----|
| Missing metrics middleware | Created `MetricsMiddleware` with path normalization (UUIDs/IDs replaced with `{id}` to avoid cardinality explosion) |
| OpenTelemetry not wired | Added conditional `FastAPIInstrumentor.instrument_app(app)` in main.py startup |
| MetricsMiddleware registered | Added `app.add_middleware(MetricsMiddleware)` in main.py |

### R&D Notes
- **prometheus-fastapi-instrumentator** (1k+ stars, ISC): Alternative pip package for auto HTTP metrics
- **OpenLIT** (2k+ stars, Apache 2.0): AI-native observability with LLM tracing and GPU metrics
- ~~Kafka health check still not in readiness probe~~ FIXED: `check_kafka()` added to `checks.py` and wired into `/health/ready`
