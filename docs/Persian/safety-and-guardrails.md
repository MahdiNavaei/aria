---
title: "Safety & Guardrails"
version: v1
date: "2026-01-31"
---

# Safety & Guardrails

**Version:** v1 (2026-01-31)

## 1) Purpose

این پروژه یک Agent اجرایی است که می‌تواند اعمال واقعی روی وب/سیستم انجام دهد. هدف این سند تعریف guardrailهایی است که:

- از اعمال ناخواسته/غیرقابل برگشت جلوگیری کند
- رفتار سیستم را قابل audit و قابل کنترل کند
- ریسک‌های امنیتی و حریم خصوصی (PII) را کاهش دهد
- کیفیت و اعتمادپذیری پروژه را برای استفاده شخصی و نمایش عمومی (GitHub) بالا ببرد

## 2) Safety Posture (Default Stance)

پیش‌فرض سیستم محافظه‌کارانه است:

- در صورت ابهام: **وقفه / درخواست تایید انسانی**
- در اکشن‌های پرریسک: **require_human** یا **confirmation_required**
- در مواجهه با blockerها مثل captcha: **عدم تلاش برای bypass** و ارجاع به انسان

## 3) High-Risk Capability Classification

### 3.1 High-Risk Actions (Require Human by default)

این دسته در حالت پیش‌فرض بدون تایید انسانی اجرا نمی‌شود:

- submit_application / final_submit
- upload_file (رزومه، کاورلتر، مدارک)
- login / enter_credentials
- send_message / send_email (اگر بعداً اضافه شد)
- هر capability که "اثر بیرونی" ایجاد کند (irreversible side-effect)

**Why:** این‌ها می‌توانند باعث آسیب به کاربر، نشت اطلاعات، یا spam شوند.

### 3.2 Medium-Risk Actions (Require confirmation depending on context)

- تایپ در فرم‌ها (نام/ایمیل/شماره)
- انتخاب چک‌باکس‌های legal consent
- کلیک روی لینک‌های خروج از سایت یا redirect های مشکوک

**Rule:** اگر داده حساس باشد یا مقصد خارج allowlist باشد → escalate به human.

### 3.3 Low-Risk Actions (Auto)

browse, scroll, open page؛ search/filter؛ extract job cards؛ read-only actions.

## 4) Domain Control: Allowlist / Denylist

### 4.1 Allowlist Default

برای MVP job-apply بهتر است فقط روی دامنه‌های مشخص کار کند، مثلاً: boards.greenhouse.io، jobs.lever.co، *.workday.com (اگر خواستی، ولی پیچیده‌تر است).

**Rule:** اگر domain خارج allowlist باشد: فقط read-only اجازه دارد؛ یا نیازمند تایید انسانی برای ادامه است.

### 4.2 Denylist (Hard Block)

صفحات پرداخت/بانک؛ صفحات نصب نرم‌افزار یا دانلود اجرایی؛ صفحات مشکوک به phishing (heuristics یا user-defined).

**Rule:** block و تولید agent.error(code=domain_blocked).

## 5) Captcha & Anti-bot Policy

### 5.1 Principle

هدف سیستم bypass یا دور زدن captcha نیست.

### 5.2 Handling

وقتی hand.observation گزارش کند: **blocker_type=captcha** یا **anti_bot_challenge**:

- **Action:** policy: require_human؛ سیستم pause می‌شود؛ پس از human.action ادامه می‌دهد
- **learning:** تولید policy پایدار captcha_requires_human و (در صورت نیاز) ui_ref updates

## 6) Idempotency & Anti-Spam Controls

### 6.1 Submit Dedup

برای جلوگیری از submit چندباره: submit_application باید idempotent باشد در سطح session/trace. **Heuristics:** اگر در همان trace_id یک submit موفق ثبت شده: دوباره اجرا نشود؛ یا نیازمند تایید انسانی باشد.

### 6.2 Rate Limits

محدودیت تعداد اپلای در هر بازه زمانی (configurable)؛ محدودیت retryها برای یک step (مثلاً max retries = 3).

## 7) Human Confirmation Gates

### 7.1 Two-step Confirmation (Recommended)

برای high-risk: Brain می‌گوید: "در شرف submit/upload هستم" → Human تایید می‌کند (human.action نوع confirm) → Hand اجرا می‌کند.

### 7.2 What to show user

قبل از تایید، UI باید نشان دهد: دامنه و آدرس دقیق؛ خلاصه اطلاعاتی که قرار است ارسال شود (بدون نمایش PII کامل)؛ تعداد دفعاتی که قبلاً اقدام شده.

## 8) Data Safety & Privacy

### 8.1 PII Minimization

داخل eventها این موارد نباید بیاید: متن کامل رزومه؛ رمزها/توکن‌ها؛ محتوای کامل فرم‌های حساس. **Eventها باید فقط:** refs، metadata حداقلی، hashed identifiers (در صورت نیاز).

### 8.2 Snapshot Policy

snapshotها ممکن است PII داشته باشند. **Defaults:** screenshot/dom فقط زمانی ذخیره شود که: failure رخ داده یا replay/golden trace مورد نیاز است؛ retention کوتاه‌مدت؛ قابلیت پاکسازی session.

### 8.3 Redaction Guidelines (High-Level)

ماسک کردن ایمیل/شماره/نام در observation payloadها (اگر ذخیره شدند)؛ عدم ذخیره محتوای file upload در هیچ جای سیستم.

## 9) Tooling Safety (Sandboxing)

### 9.1 Adapter Isolation

ابزارهای اجرایی (browser/desktop/cursor) بهتر است در sandbox اجرا شوند: container / VM / restricted user.

### 9.2 Third-party Tool Risk

اگر از ابزارهای خارجی/skill packages استفاده شد: فقط از منبع معتبر؛ pin کردن نسخه‌ها؛ بررسی supply-chain.

## 10) Fail-safe Defaults

### 10.1 On ambiguity

اگر confidence پایین است یا چند انتخاب ممکن است: توقف؛ درخواست human assist؛ log کامل در agent.error یا hand.execution.

### 10.2 On repeated failures

بعد از max retries: abort یا human handoff؛ تولید agent.error(code=max_retries_exceeded).

## 11) Auditability & Logging

### 11.1 What must be auditable

چرا یک policy trigger شد؛ چرا اجرای high-risk block شد؛ چه چیزی را انسان تایید/اصلاح کرد؛ نتیجه نهایی execution.

### 11.2 Event coverage

hand.execution برای هر capability؛ human.action برای هر دخالت انسانی؛ agent.error برای stop/block decisions؛ learning.artifact برای هر تغییر knowledge.

## 12) Security & Threat Surfaces (Summary)

credential leakage؛ PII exposure در snapshots؛ malicious pages / phishing؛ uncontrolled side effects (submit spam)؛ supply chain risk در ابزارهای third-party.

**Mitigations:** allowlist + high-risk gates + minimization + sandbox + audit events.

## 13) Configuration Surface (What's configurable)

allowlist/denylist domains؛ high-risk capability list؛ max retries؛ rate limits (apply/day)؛ snapshot retention window؛ "vision fallback aggressiveness".

## 14) Acceptance Criteria (MVP)

برای اینکه MVP قابل ارائه باشد:

- submit/upload/login بدون تایید انسانی انجام نشود (default)
- captcha همیشه به human ارجاع شود
- allowlist فعال باشد
- logs بدون PII خام باشند (refs-only)
- dedup submit داخل session فعال باشد
