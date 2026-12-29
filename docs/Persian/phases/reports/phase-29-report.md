# گزارش فاز ۲۹: MCP, Plugins & Learning Guardrails

> **تاریخ:** 2026-02-07  
> **وضعیت:** تکمیل شده

---

## ✅ کارهای انجام شده

### 1) Learning Guardrails
- فایل `src/aria/core/learning/guardrails.py` ایجاد شد.
- قیود یادگیری بر اساس Trust Envelope متصل شد (`get_learning_constraints_for_level`).
- Multi-trace validation (حداقل 3) پیاده‌سازی شد.
- Teacher review قبل از promotion به حالت Active اعمال شد.
- Replay verification قبل از promotion اضافه شد.
- Failure recording برای خطاهای یادگیری اضافه شد.
- مکانیزم decay، quarantine، rollback و negative learning (constraint) اضافه شد.
- export مربوطه در `src/aria/core/learning/__init__.py` اضافه شد.

### 2) MCP Infrastructure
- `src/aria/core/mcp/client.py` و `src/aria/core/mcp/__init__.py` ایجاد شد.
- اتصال، tool discovery پویا، call tool و disconnect پیاده‌سازی شد.
- اعتبارسنجی اختیاری ETAC قبل از call tool اضافه شد.
- fallback امن برای نبود dependency یا سرور MCP اضافه شد.

### 3) Plugins
- Cursor plugin اضافه شد:
  - `src/aria/plugins/cursor/plugin.py`
  - `src/aria/plugins/cursor/__init__.py`
- Desktop plugin اضافه شد:
  - `src/aria/plugins/desktop/plugin.py`
  - `src/aria/plugins/desktop/__init__.py`
- رجیستری پلاگین‌ها به‌روزرسانی شد:
  - `src/aria/plugins/__init__.py`

### 4) Task Router
- `src/aria/core/router/task_router.py` و `src/aria/core/router/__init__.py` اضافه شد.
- routing دامنه‌ای + intent detection + ETAC metadata پیاده‌سازی شد.
- mapping دامنه به plugin class اضافه شد.

### 5) تست‌های فاز
- `tests/unit/learning/test_guardrails.py`
- `tests/unit/mcp/test_client.py`
- `tests/unit/plugins/test_cursor.py`
- `tests/unit/plugins/test_desktop.py`
- package markerها اضافه شد:
  - `tests/unit/learning/__init__.py`
  - `tests/unit/mcp/__init__.py`

---

## ✅ تکمیل تکمیلی (2026-02-10)

- اتصال integration واقعی به MCP server خارجی (در قالب subprocess واقعی FastMCP) اضافه و تست شد.
- `tests/fixtures/mcp_echo_server.py` به‌عنوان سرور MCP خارجی تستی اضافه شد.
- `tests/integration/test_mcp_external_server.py` سناریوی end-to-end connect/discover/call/disconnect را پوشش می‌دهد.
- نرمال‌سازی خروجی ابزار MCP در `src/aria/core/mcp/client.py` برای contentهای واقعی (`TextContent`) سخت‌سازی شد تا خروجی JSON/serializable تضمین شود.

---

## 🐛 مشکلات و خطاها

- در اجرای اولیه تست‌ها، پایتون سیستم (`3.10`) به جای `.venv` استفاده شده بود و importها fail می‌شد.
- رفع: همه تست‌ها با `.venv\Scripts\python.exe` اجرا شد.
- یک مورد انطباق گزارشی: طبق درخواست کارفرما، گزارش پیشرفت باید در بخش `reports` باشد؛ بنابراین گزارش فاز در این فایل ثبت شد و فایل اصلی فاز (`phase-29-...md`) دست‌نخورده نگه داشته شد (بدون Addendum عملیاتی).

---

## 📦 پکیج‌های نصب شده

- پکیج جدیدی در این فاز به `requirements` اضافه نشد.
- dependency مورد استفاده: `mcp` (از قبل در پروژه تعریف شده).

---

## 🔧 فایل‌های Config

- فایل config جدیدی برای فاز ۲۹ نیاز نبود و اضافه نشد.

---

## 🧪 تست‌ها

### 1) تست‌های اختصاصی فاز ۲۹
```bash
.venv\Scripts\python.exe -m pytest tests/unit/learning/test_guardrails.py tests/unit/mcp/test_client.py tests/unit/plugins/test_cursor.py tests/unit/plugins/test_desktop.py
```
- نتیجه: `19 passed`

### 1.1) تست integration واقعی MCP خارجی
```bash
.venv\Scripts\python.exe -m pytest tests/integration/test_mcp_external_server.py tests/unit/mcp/test_client.py
```
- نتیجه: `passed` (external FastMCP subprocess + tool invocation)

### 2) بازبینی کامل واحد
```bash
.venv\Scripts\python.exe -m pytest tests/unit
```
- نتیجه: `605 passed`

### 3) Lint فایل‌های جدید فاز
```bash
.venv\Scripts\python.exe -m ruff check src/aria/core/learning/guardrails.py src/aria/core/mcp/client.py src/aria/core/router/task_router.py src/aria/plugins/cursor/plugin.py src/aria/plugins/desktop/plugin.py tests/unit/learning/test_guardrails.py tests/unit/mcp/test_client.py tests/unit/plugins/test_cursor.py tests/unit/plugins/test_desktop.py
```
- نتیجه: `All checks passed`

---

## 📊 وضعیت نهایی

- [x] Learning Guardrails کامل پیاده‌سازی شد.
- [x] MCP client و dynamic tool discovery پیاده‌سازی شد.
- [x] Cursor/Desktop plugins پیاده‌سازی شد.
- [x] Task Router پیاده‌سازی شد.
- [x] تست‌های اختصاصی فاز نوشته و پاس شد.
- [x] رگرسیون واحد کامل پاس شد.
- [x] آماده ورود به فاز بعدی.
