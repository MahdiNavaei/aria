# گزارش فاز ۴۱: ممیزی جامع Docs/Front/Back/UI + رفع خطای لاگ Redis

تاریخ: 2026-02-10

## هدف
- اجرای کامل ۷ درخواست ترتیبی:
  1) خواندن و درک گزارش‌های `Docs`
  2) تطبیق پیاده‌سازی واقعی با فازها/ریپورت‌ها
  3) بررسی اتصال واقعی Frontend↔Backend و endpointها
  4) بررسی پشتیبانی دوزبانه فارسی/انگلیسی
  5) بازبینی UI/UX و اصلاح شکاف‌ها
  6) فعال‌سازی خودکار Docker dependencies لازم
  7) تحلیل لاگ اجرایی و رفع مشکل اصلی

---

## 1) ممیزی Docs و ریپورت‌ها

اسکن کامل انجام شد و خروجی‌های جدید تولید شدند:
- `reports/phase_41_audit_snapshot.json`
- `reports/front_back_endpoint_audit_step2.json`
- `reports/i18n_ui_audit_step2.json`
- `reports/front_back_endpoint_audit_step3.json`
- `reports/i18n_ui_audit_step3.json`

نتیجه:
- فایل‌های گزارشی/فازی اسکن شدند و gapهای legacy مستندسازی شد.
- وضعیت mismatchهای endpoint از دید frontend/backend به‌روز شد.

---

## 2) تطبیق فازها با پیاده‌سازی پروژه

نتیجه ممیزی:
- routeهای backend ثبت‌شده: `89`
- ارجاعات endpoint در frontend: `28`
- mismatch واقعی endpoint بعد از نرمال‌سازی: `0`

فایل:
- `reports/front_back_endpoint_audit_step2.json`
- `reports/front_back_endpoint_audit_step3.json`

---

## 3) اتصال Front/Back و endpointها

اقدامات:
- بازبینی مسیرهای API مصرف‌شده در hookهای frontend
- تطبیق با `aria.api.main:app` (route introspection)
- حذف false-positive endpoint داینامیک teacher analyze در audit

نتیجه:
- تمام endpointهای مصرفی frontend در backend موجود هستند.

---

## 4) بررسی دوزبانه فارسی/انگلیسی UI

بهبودهای انجام‌شده:
- افزایش پوشش i18n در صفحات/کامپوننت‌های کلیدی:
  - `frontend/src/app/settings/page.tsx`
  - `frontend/src/app/jobs/page.tsx`
  - `frontend/src/app/analytics/page.tsx`
  - `frontend/src/app/artifacts/page.tsx`
  - `frontend/src/app/hitl/page.tsx`
  - `frontend/src/app/inspector/page.tsx`
  - `frontend/src/components/organisms/*`
  - `frontend/src/components/atoms/*`
  - `frontend/src/components/settings/mcp-panel.tsx`
  - `frontend/src/components/trust/trust-calibration-panel.tsx`
- افزودن helperهای فرمت locale-aware:
  - `frontend/src/lib/i18n/client.ts`
- هم‌ترازی کلیدهای پیام:
  - `frontend/src/messages/en.json`
  - `frontend/src/messages/fa.json`
- رفع کلیدهای خراب فارسی:
  - `hitl.decision`, `hitl.action`, `time.just_now`
- تکمیل دوزبانه onboarding:
  - `frontend/src/components/onboarding/onboarding-modal.tsx`
- تکمیل i18n در کامپوننت‌های باقی‌مانده:
  - `frontend/src/components/molecules/artifact-card.tsx`
  - `frontend/src/components/molecules/hitl-mini-card.tsx`
  - `frontend/src/components/organisms/task-control-panel.tsx`
  - `frontend/src/components/trust/trust-calibration-panel.tsx`

خروجی audit:
- `reports/i18n_ui_audit_step2.json`
- `reports/i18n_ui_audit_step3.json`
- تعداد keyها در `en/fa`: برابر (`156/156`)

---

## 5) بازبینی UI/UX و اصلاح

اصلاحات UX انجام‌شده:
- بهبود متن‌ها/labelها/placeholderها در صفحات پرترافیک (Settings, Jobs, Analytics, HITL, Inspector)
- بهبود عدد/درصد locale-aware در کارت‌ها و آمار
- بهبود status/connection labelهای locale-aware
- بهبود متن‌های error/success action در پنل‌ها

---

## 6) Docker و dependencyهای runtime

مشکل قبلی:
- اجرای local بدون بالا آمدن سرویس‌های لازم (به‌خصوص Redis) باعث fallback و log noise می‌شد.

رفع:
- افزودن launcher جدید:
  - `scripts/windows/run-dev.ps1`
- `run.bat` اکنون launcher جدید را صدا می‌زند:
  - `run.bat`
- قابلیت auto-start سرویس‌ها:
  - `redis`, `redpanda`, `qdrant`
- امکان غیرفعال‌سازی auto-start:
  - `ARIA_AUTO_DOCKER=0` یا `run.bat -NoDocker`

بهبود healthcheck:
- رفع false-unhealthy بودن qdrant (به‌دلیل نبود curl در image):
  - `docker-compose.yml`
  - `docker-compose.prod.yml`
- بهبود startup dependency در production:
  - `docker-compose.prod.yml`: تغییر `qdrant` dependency به `service_healthy`
- رفع warning جدید Compose:
  - حذف `version` deprecated از `docker-compose.prod.yml`

وضعیت سرویس‌ها پس از اصلاح:
- `redis`: healthy
- `redpanda`: healthy
- `qdrant`: healthy

---

## 7) تحلیل لاگ و رفع مشکل Redis

لاگ گزارش‌شده:
- تکرار خطای `Feature flag Redis load failed` هنگام down بودن Redis.

رفع ریشه‌ای:
- تبدیل رفتار feature-flag manager به fallback پایدار disk-only با retry cooldown
- جلوگیری از تکرار noisy log
- log warning فقط یک‌بار در failure chain + log restore بعد از برگشت اتصال
- کاهش cooldown بازیابی برای reconnect سریع‌تر: `5s`

فایل:
- `src/aria/core/config/feature_flags.py`

تست جدید:
- `tests/unit/core/test_feature_flags.py`
  - one-time warning behavior
  - retry cooldown short-circuit
  - recovery log only after successful Redis operation

---

## اعتبارسنجی انجام‌شده

Backend:
- `.venv\\Scripts\\python.exe -m pytest tests/unit/core/test_feature_flags.py tests/integration/test_features_api.py -q`
- نتیجه: `9 passed`

Frontend:
- `npm run lint --prefix frontend` ✅
- `npm run build --prefix frontend` ✅

Infra:
- `docker compose up -d redis redpanda qdrant` ✅
- `docker compose ps` → healthy ✅

Runtime log check:
- با توقف Redis و ۳ بار `GET /api/features`:
  - warning فقط بار اول ثبت شد
  - درخواست‌ها همچنان `200` برگشتند
- با برگشت Redis در همان پروسه:
  - `Feature flag Redis connectivity restored` دقیقاً یک‌بار ثبت شد

لاگ‌های اعتبارسنجی runtime:
- `.tmp/runtime_redis_up.log`
- `.tmp/runtime_redis_down.log`
- `.tmp/runtime_redis_restore.log`

---

## R&D (منابع رسمی)

### فاز اتصال API و route contracts
- FastAPI APIRouter: https://fastapi.tiangolo.com/tutorial/bigger-applications/
- FastAPI WebSockets: https://fastapi.tiangolo.com/advanced/websockets/
- Next.js App Router + Data Fetching: https://nextjs.org/docs/app/building-your-application/data-fetching

### فاز i18n و RTL
- Next.js Internationalization: https://nextjs.org/docs/app/building-your-application/routing/internationalization
- next-intl docs: https://next-intl.dev/docs/getting-started/app-router
- W3C i18n and text direction: https://www.w3.org/International/questions/qa-html-dir

### فاز UI/UX
- WCAG 2 Overview (W3C): https://www.w3.org/WAI/standards-guidelines/wcag/
- WAI-ARIA Authoring Practices: https://www.w3.org/WAI/ARIA/apg/

### فاز Docker/Infra
- Docker Compose file reference: https://docs.docker.com/reference/compose-file/
- Docker Compose startup order / dependencies: https://docs.docker.com/compose/how-tos/startup-order/

### فاز Redis resilience
- Redis asyncio examples (redis-py): https://redis.readthedocs.io/en/stable/examples/asyncio_examples.html
- Redis production usage: https://redis.io/docs/latest/operate/oss_and_stack/management/production/

---

## جمع‌بندی

- هر ۷ درخواست کاربر اجرا و validate شد.
- مشکل اصلی لاگ Redis به‌صورت ریشه‌ای رفع شد.
- اتصال Front/Back و endpointها mismatch واقعی ندارد.
- پوشش i18n/UI به‌صورت محسوس تقویت شد و با audit artifact ثبت شد.
