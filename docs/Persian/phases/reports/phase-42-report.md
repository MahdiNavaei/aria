# گزارش فاز ۴۲: اتصال کامل Repoها (بدون اجرای سناریو)

تاریخ: 2026-02-14

## هدف
- اجرای فاز «integration-complete» فقط برای اتصال واقعی repoهای `vendor/` و `.research/`
- ممنوعیت اجرای سناریوهای E2E در این فاز (Word/Cursor/Digikala اجرا نشده‌اند)
- ایجاد مسیر ممیزی‌پذیر برای هر clone: mode + target_paths + tests + status + notes

---

## 1) Scope Lock (طبق سیاست جدید)
- اجرای سناریوهای E2E: انجام نشد
- تمرکز: wiring کد، endpoint/WS، matrix پوشش repo، تست واحد/یکپارچه
- خروجی الزام‌آور: `config/repo_integration_matrix.yaml`

---

## 2) ماتریس یکپارچه‌سازی (منبع حقیقت)

فایل نهایی:
- `config/repo_integration_matrix.yaml`

پوشش:
- Vendor: `21` repo
- Research: `42` repo
- مجموع: `63` repo

توزیع mode:
- `runtime_primary`: 4
- `runtime_fallback`: 12
- `ci_eval`: 4
- `pattern_adopted`: 42
- `deferred_with_reason`: 1

مورد deferred:
- `vendor/browser-use-web-ui`
  - دلیل: ابزار dev diagnostics است و intentionally در chain runtime تولید تصمیم/اجرا mount نشده
  - وضعیت در matrix: `deferred_with_reason` با action واضح

---

## 3) تغییرات اصلی کد برای اتصال واقعی

### 3.1 Contract و ردیابی اجرای ابزار
- `src/aria/core/schemas/execution.py`
  - افزودن فیلدهای قرارداد:
    - `output`
    - `metrics{latency_ms, attempt_count, timeout_ms, adapter_id}`
    - `refs{observation_ref, screenshot_ref, dom_snapshot_ref, logs_ref}`
- `src/aria/core/hand/executor.py`
  - پرکردن `output/metrics/refs` در مسیر success/failure
  - نگه‌داری سازگاری با `result` فعلی

### 3.2 Backend selection واقعی در مسیر Hand
- `src/aria/core/hand/hand.py`
  - افزودن resolver داخلی backend بر اساس:
    - `hand.web_backend_preference`
    - `hand.desktop_backend_preference`
    - readiness از `ToolRegistry`
  - تزریق `preferred_backend` و `backend_chain` داخل execution context metadata
  - ثبت `adapter_backend` در metadata خروجی

### 3.3 اتصال runtime برای web/desktop backendها
- `src/aria/adapters/browser/adapter.py`
  - backend-aware execution برای:
    - `mcp_playwright_microsoft` / `mcp_playwright_ea` (در صورت READY)
    - `agentql` (اختیاری/feature-gated)
    - `notte` (اختیاری/feature-gated)
  - اجرای واقعی `notte` با `notte_sdk` (در صورت فعال بودن/داشتن API key) + fallback شفاف
  - fallback امن به مسیر Playwright/browser-use
  - ثبت `adapter_backend` در نتیجه

- `src/aria/adapters/desktop/adapter.py`
  - backend-aware execution برای:
    - `windows_mcp` (در صورت READY) برای click/type/hotkey/move/screenshot
    - `winappdriver` برای `desktop.ui.*` (وقتی `WINAPPDRIVER_URL` تنظیم و server reachable باشد)
  - مسیر Office واقعی:
    - اول `rpaframework` (کلاس `RPA.Word.Application`)
    - fallback به `win32com` در صورت unavailable/failure
  - fallback امن به `pywinauto`/`pyautogui`/office handler
  - ثبت `adapter_backend` و `backend_fallback_used`

### 3.4 مصرف runtime برای `.research` (ایده -> artifact اجرایی)
- `src/aria/core/learning/research_patterns.py`
  - بارگذاری مستقیم `.research` از `config/repo_integration_matrix.yaml`
  - انتخاب patternهای مرتبط با domain/goal
- `src/aria/core/brain/nodes/planner.py`
  - تزریق `research_patterns` در memory context
  - افزودن block راهنمای patternها داخل prompt برنامه‌ریز

### 3.5 Vendor Readiness Probe واقعی
- `src/aria/core/tools/vendor_runtime.py`
  - probe برای runtime vendorها: `aihawk`, `crawl4ai`, `browser_use`, `skyvern`, `openadapt`, `agentql`, `notte`, `rpaframework`, `winappdriver`
- `src/aria/api/routes/tools.py`
  - افزودن prewarm گزینه‌ای `probe_vendor_integrations`
- `src/aria/api/main.py`
  - prewarm خودکار vendor readiness در startup lifecycle

---

## 4) تست پوشش اجباری Repoها

تست جدید:
- `tests/unit/phase42/test_repo_coverage_matrix.py`

قوانین enforce شده:
- هر repo در `vendor/` و `.research/` باید mapping داشته باشد
- هیچ mapping اضافه/غلط نباشد
- هر ردیف matrix باید فیلدهای الزامی داشته باشد:
  - `repo_name`
  - `mode` (از مجموعه مجاز)
  - `target_paths`
  - `tests`
  - `status`
  - `notes`

---

## 5) وضعیت اتصال endpoint/WS (برای visibility)

در این فاز endpointها و eventهای integration حفظ/تثبیت شدند:
- `GET /api/tools/status`
- `POST /api/tools/prewarm`
- `GET /api/evals/status`
- `POST /api/evals/run`

رویدادهای WS فعال:
- `tools.ready`
- `mcp.server.state`
- `adapter.execution`
- `evals.run.started`
- `evals.run.completed`
- `learning.guard.assessment`

---

## 6) نتیجه فاز
- هدف فاز ۴۲ (اتصال repoها بدون سناریو) انجام شد.
- منبع ممیزی تک‌به‌تک repoها نهایی شد: `config/repo_integration_matrix.yaml`
- گیت پوشش ۱۰۰٪ repoها اضافه و سبز شد.
- اتصال runtime vendorها (به‌خصوص `notte`, `rpaframework`, `winappdriver`) از حالت صرفاً config خارج شد.
- ایده‌های `.research` به artifact اجرایی planner تبدیل شدند (`research_patterns` runtime injection).
- اجرای scenario/E2E عمداً به فاز بعد منتقل ماند.

---

## R&D / منابع
- `Docs/Persian/references-and-tools.md`
- `Docs/Persian/tool-adapter-contract.md`
- `Docs/Persian/phases/phase-42-vendor-research-inventory.md`
- `config/repo_integration_matrix.yaml`
