---
title: "Phase 19: Settings Page — امن و Production-minded"
version: v1.2
date: "2026-02-15"
status: final
depends_on: ["phase-04", "phase-06"]
enables: []
type: implementation-phase
changelog:
  - v1.2: Profile (resume explicit)، Connections tab (OAuth، Telegram، Email)
  - v1.1: UI vs Policy rule، Export/Import/Reset safe، Advanced readiness-gated
---

# فاز ۱۹: Settings Page — امن و Production-minded

<div align="center">

**UI prefs سریع · Policy با confirm · Profile + Connections · Export/Import safe · Readiness-gated**

امن، قابل اتکا، production-minded

</div>

---

## ۱. هدف فاز

پیاده‌سازی **Settings** با تفکیک واضح UI prefs و Policy، تب Profile با آپلود رزومه صریح، تب Connections (ورود، تلگرام، ایمیل)، Export/Import/Reset امن، و Advanced panels با readiness-gated.

---

## ۲. Settings Rule (قرارداد)

| نوع | رفتار |
|-----|-------|
| **UI prefs** | تم، زبان، notification — سریع، local-friendly |
| **Policy** | Automation، Trust، Data — همیشه نیازمند **confirm + audit note** (حتی داخلی) |
| **Connections** | OAuth، Telegram، Email — credentials هرگز در URL یا log نمایش داده نشوند |

---

## ۳. Export / Import / Reset — Safe

| ویژگی | توضیح |
|-------|-------|
| **Export** | تنظیمات به JSON — برای demo و reproducibility |
| **Import** | با **validation** — reject invalid |
| **Reset** | «Preview changes» — چه چیزهایی ریست می‌شوند قبل از تأیید |

---

## ۴. Advanced Panels — Readiness-gated

| الزام | توضیح |
|-------|-------|
| **وضعیت readiness** | Ready / Degraded / Missing config — واضح |
| **هر action** | connect, run eval — **error surface استاندارد** (نه toast-only) |
| **پنل‌ها** | Tools، Evals، MCP، Memory |

---

## ۵. تحویلی‌ها

| # | تب | محتوا |
|---|-----|-------|
| 1 | Profile | آپلود رزومه (PDF/DOCX)، تحلیل رزومه، نمایش مهارت‌ها/سوابق/تحصیلات/ترجیحات |
| 2 | Connections | OAuth (Google، GitHub، Microsoft)، تلگرام، ایمیل (Outcome tracking) |
| 3 | General | زبان، تم، اعلان‌ها، صدا |
| 4 | Automation | Auto-apply، Require approval — با confirm |
| 5 | Trust & Safety | Trust levels — با confirm |
| 6 | Data | Export/Import/Reset با preview |
| 7 | Advanced | Tools، Evals، MCP، Memory — readiness-gated |

---

## ۶. Profile Tab — مشخصات دقیق

| المان | پیاده‌سازی |
|-------|------------|
| **آپلود رزومه** | `<input type="file" accept=".pdf,.docx,.doc,.txt" />` در zone با `border-dashed` |
| **دکمه تحلیل** | `useUploadResume().mutate(file)` → `POST /api/user-context/default_user/profile/resume` |
| **Loading** | `uploadResume.isPending` → disable دکمه، متن «در حال پردازش...» |
| **نمایش پروفایل** | `useUserContext().data?.profile` — display_name، headline، skills (chips)، experience، education |
| **Empty state** | وقتی `!profile` — «رزومه را آپلود کنید تا پروفایل ایجاد شود» |

---

## ۷. Connections Tab — مشخصات دقیق

### ۷.۱ OAuth Section

| المان | پیاده‌سازی |
|-------|------------|
| **وضعیت** | `useAuth()` یا `GET /api/auth/me` — نمایش Connected/Not connected |
| **Connect** | لینک یا redirect به `GET /api/auth/{provider}/authorize` که redirect به provider می‌دهد |
| **Disconnect** | `POST /api/auth/{provider}/disconnect` با confirm dialog |
| **نمایش** | ایمیل یا نام از `auth/me` |

**Providers:** Google، GitHub، Microsoft (از `config/security.yaml`)

### ۷.۲ Telegram Section

| المان | پیاده‌سازی |
|-------|------------|
| **وضعیت** | `GET /api/inbound/telegram/status` — `{ enabled, bot_username, connected }` |
| **لینک ربات** | `https://t.me/{bot_username}` — دکمه Copy |
| **دستورالعمل** | متن ثابت: «برای شروع تسک: `/task <هدف>` — مثال: `/task Open Word and save a file`» |
| **Not configured** | وقتی `!enabled` یا `!bot_token` — پیام راهنما برای تنظیم env |

### ۷.۳ Email (Outcome Tracking) Section

| المان | پیاده‌سازی |
|-------|------------|
| **وضعیت** | `GET /api/outcome/email/status` — Connected/Not configured |
| **Connect** | فرم با email + password (masked) → `PUT /api/outcome/email` |
| **توضیح** | «Gmail: از App Password استفاده کنید. برای ردیابی مصاحبه/رد از INBOX.» |

---

## ۸. API

**موجود:**
- `GET /api/settings/ui`, `PUT /api/settings/ui`
- `POST /api/user-context/{user_id}/profile/resume` (Profile)
- `GET /api/user-context/{user_id}` (Profile)

**پیشنهادی برای Connections:**
- `GET /api/auth/me` — وضعیت ورود
- `GET /api/auth/providers` — لیست providers
- `GET /api/auth/{provider}/authorize` — redirect URL برای OAuth
- `POST /api/auth/{provider}/disconnect`
- `GET /api/inbound/telegram/status`
- `GET /api/outcome/email/status`, `PUT /api/outcome/email`

**سایر:**
- `POST /api/settings/export`, `POST /api/settings/import`
- `GET /api/memory/status`, `GET /api/evals/status`, `GET /api/tools/status`, `GET /api/mcp/status`

---

## ۹. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | Profile: آپلود PDF/DOCX و تحلیل رزومه | Manual |
| 2 | Profile: نمایش مهارت‌ها، سوابق، تحصیلات | Manual |
| 3 | Connections: OAuth Connect/Disconnect با confirm | Manual |
| 4 | Connections: Telegram وضعیت و لینک ربات | Manual |
| 5 | Connections: Email connect (masked password) | Manual |
| 6 | Policy changes با confirm | Manual |
| 7 | Export به JSON | Manual |
| 8 | Import با validation | Manual |
| 9 | Reset با preview changes | Manual |
| 10 | Advanced: readiness واضح | Manual |
| 11 | Error surface (نه فقط toast) | Manual |

---

*مرجع: [phase-00 بخش ۴.۸](../phase-00-ui-redesign.md#۴۸-settings-settings)*
