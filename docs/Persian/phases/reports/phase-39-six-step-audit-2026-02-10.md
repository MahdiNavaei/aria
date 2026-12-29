# گزارش تکمیلی ۶ مرحله‌ای (ترتیبی) - 2026-02-10

## وضعیت کلی
- وضعیت: انجام شد (۶/۶)
- هدف: بررسی کامل Phase docs/reports در کنار Front/Back/UI + رفع خطاهای runtime واقعی از لاگ

---

## 1) Audit کامل فازها و اتصال Front/Back/UI

خروجی‌های audit:
- `reports/phase_step1_full_audit.json`
- `reports/phase_step1_full_audit.md`
- `reports/front_back_endpoint_audit_step1.json`

نتیجه:
- پوشش endpointهای اصلی front/back برقرار است.
- فازهای legacy دارای reference gap مستند شدند (در artifactها ثبت شده‌اند).

---

## 2) بررسی «فقط کاریابی نبودن پروژه» + Windows/Desktop capabilities

پیاده‌سازی‌های موجود و متصل:
- Router domain-level برای taskهای عمومی: `src/aria/core/router/task_router.py`
- Desktop plugin/adaptor:
  - `src/aria/plugins/desktop/plugin.py`
  - `src/aria/adapters/desktop/adapter.py`
- اتصال UI برای انتخاب domain:
  - `frontend/src/components/organisms/task-control-panel.tsx`
  - `frontend/src/stores/agent-store.ts`

بهبود انجام‌شده:
- نرمال‌سازی `generic -> desktop` در مسیرهای task/ws (قبلاً انجام شده و تست دارد).

R&D (منابع رسمی):
- PyAutoGUI docs: https://pyautogui.readthedocs.io/en/latest/
- Pywinauto docs: https://pywinauto.readthedocs.io/en/latest/
- Microsoft UI Automation: https://learn.microsoft.com/en-us/windows/win32/winauto/entry-uiauto-win32

---

## 3) بررسی STT (پیاده‌سازی و استفاده)

Backend:
- Route: `POST /api/stt/transcribe` در `src/aria/api/routes/stt.py`
- mount در `src/aria/api/main.py`

Frontend:
- Hook: `frontend/src/hooks/use-stt.ts`
- مصرف در UI: `frontend/src/components/organisms/task-control-panel.tsx`

تست:
- `tests/integration/test_api.py::test_stt_transcribe_endpoint`

---

## 4) بررسی MCP (Backend/Frontend/UI) + بهبود

Backend:
- `src/aria/api/routes/mcp.py`
- `src/aria/core/mcp/client.py`

Frontend/UI:
- `frontend/src/hooks/use-mcp.ts`
- `frontend/src/components/settings/mcp-panel.tsx`
- مسیر Settings: `frontend/src/app/settings/page.tsx`

R&D (منابع رسمی):
- MCP docs/spec: https://modelcontextprotocol.io/docs/getting-started/intro
- MCP architecture: https://modelcontextprotocol.io/docs/learn/architecture
- MCP lifecycle: https://modelcontextprotocol.io/specification/2025-06-18/basic/lifecycle
- MCP transports: https://modelcontextprotocol.io/specification/2025-06-18/basic/transports
- Cursor MCP docs: https://docs.cursor.com/en/context/mcp

---

## 5) بررسی OSSهایی که در گزارش‌ها ذکر شده بودند

خروجی audit:
- `reports/oss_usage_audit_v2.json`
- `reports/oss_usage_audit_v2.md`

نتیجه:
- پروژه‌های vendor اصلی در کد مصرف می‌شوند.
- موارد idea/reference-only از موارد actively integrated تفکیک و ثبت شدند.

---

## 6) بررسی لاگ واقعی و رفع خطاها

مشکلات اصلی مشاهده‌شده در لاگ:
- Redis down و ناپایداری مسیر task runtime
- احتمال orphan شدن screenshot streaming بعد از شکست run
- خطای temp file lock در upload resume (Windows)

رفع‌ها:
- hardening مسیر background task:
  - `src/aria/api/routes/tasks.py` (`_run_brain_task`)
- توقف قطعی screenshot stream بعد از run:
  - `src/aria/api/websocket/server.py`
  - `src/aria/api/websocket/screenshot_stream.py`
- cleanup امن فایل temp رزومه:
  - `src/aria/api/routes/user_context.py` (قبلاً اعمال و با تست پوشش داده شده)

تست‌های پاس‌شده:
- `16 passed`:
  - `tests/integration/test_tasks_domain_resolution.py`
  - `tests/integration/test_websocket.py`
  - `tests/integration/test_user_context_api.py::TestProfile::test_upload_resume_handles_locked_temp_file`
  - `tests/integration/test_api.py::test_create_task`
  - `tests/integration/test_api.py::test_create_task_auto_domain_routes_to_desktop`
- `17 passed`:
  - `tests/unit/test_working_memory.py`
  - `tests/unit/core/brain/test_graph_resilience.py`
  - `tests/unit/adapters/test_redis_state_store.py`
  - `tests/unit/plugins/test_desktop.py`
  - `tests/unit/test_desktop_adapter.py`
- Frontend:
  - `npm run lint --prefix frontend` پاس
  - `npm run build --prefix frontend` پاس

