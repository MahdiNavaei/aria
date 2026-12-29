# گزارش تکمیل فاز ۲۷: User Context Management (مدیریت Context کاربر)

> **تاریخ:** 2026-02-07  
> **وضعیت:** تکمیل شد  
> **بازبینی نهایی:** 2026-02-07

---

## خلاصه فاز

پیاده‌سازی سیستم کامل مدیریت context کاربر شامل:
- **6 ماژول بک‌اند** در `src/aria/core/user_context/`
- **7 API endpoint** جدید
- **Resume Parsing** (PDF/DOCX/TXT) با 50+ skill extraction
- **Preference Learning** از رفتار کاربر (فارسی + انگلیسی)
- **Feedback Collection** explicit + implicit (sentiment EN+FA)
- **Profile tab** جدید در Settings UI
- **75 unit test + 8 integration test**

---

## کارهای انجام‌شده

### 1) User Context Schemas (`schema.py`)
- 5 Enum: LanguageCode, ResponseStyle, SkillLevel, RemotePreference, ProfileSource
- 8 Nested Model: Location, Skill (hashable + eq), Experience (duration_years), Education, Certification, LanguageSkill, SalaryExpectation, JobPreferences
- 5 Main Model:
  - `UserIdentity`: شناسایی کاربر با touch()
  - `UserProfile`: پروفایل حرفه‌ای با get_top_skills(), get_total_experience_years(), get_current_position()
  - `UserPreferences`: ترجیحات سیستم با domain-specific prefs و defaults()
  - `InteractionRecord`: ثبت تعاملات
  - `SessionContext`: وضعیت جلسه با add_message(), is_expired()

### 2) Context Storage (`storage.py`)
- JSON file persistence در:
  - `data/identities/{user_id}.json`
  - `data/profiles/{user_id}.json`
  - `data/preferences/{user_id}.json`
  - `data/history/{user_id}/`
- Async load/save برای identity, profile, preferences, interactions
- Thread-safe با threading.Lock per file
- `cleanup_old_history()` با retention period
- Singleton `get_context_storage()`

### 3) UserContextManager (`manager.py`)
- Load/save context (auto-create identity اگر نبود)
- Session management: start/end/get_or_create با timeout
- Preference CRUD: update_preference, set_domain_preference, get_domain_preference
- Interaction recording با auto-session creation
- `get_context_for_prompt()`: فرمت context برای prompt injection شامل:
  - user info, preferences, profile summary, job preferences, session state
- `get_resume_text()`: تولید متن رزومه از profile
- Singleton factory `get_user_context_manager()` و `get_loaded_context()`

### 4) ProfileBuilder (`profile_builder.py`)
- `from_resume(path)`:
  - PDF parsing با pypdfium2 (fallback PyPDF2)
  - DOCX parsing با python-docx
  - TXT support
  - Section detection: summary, experience, education, skills, certifications, projects
  - Name extraction (first 2-5 word line without numbers)
  - Contact extraction: email, phone, LinkedIn URL via regex
  - **50+ skill extraction** از hardcoded tech skills set
  - Skill level guess از years of experience pattern
  - Experience extraction با date parsing (month+year format)
  - Education extraction با degree detection (PhD, MS, BS, BA)
- `from_manual(data)`: ساخت profile از dict
- `merge(*profiles)`: ترکیب با dedup مهارت‌ها

### 5) PreferenceLearner (`preference_learner.py`)
- تحلیل تاریخچه تعاملات (حداقل 10 interaction)
- تشخیص response style preference:
  - "more detail", "explain more" → detailed
  - "shorter", "brief", "tldr", "خلاصه", "کوتاه" → concise
- تحلیل domain patterns: success rate و task type per domain
- `apply_suggestions()` برای اعمال خودکار پیشنهادات
- پشتیبانی فارسی در keyword detection

### 6) FeedbackCollector (`feedback_collector.py`)
- Explicit feedback: rating 1-5, text, category (bug/improvement/praise)
- Implicit feedback detection:
  - Correction: "no", "wrong", "نه", "اشتباه", "غلط"
  - Retry: "try again", "retry", "دوباره"
  - Sentiment EN: thanks/great/good/awful/broken
  - Sentiment FA: ممنون/عالی/خوب/بد/افتضاح
- `get_average_rating()` با filter by domain
- Persistence در `data/history/{user_id}/feedback/`

### 7) API Endpoints (`routes/user_context.py`)
- `GET /api/user-context/{user_id}` -- context کامل + context_for_prompt
- `PUT /api/user-context/{user_id}/profile` -- ایجاد/بروزرسانی پروفایل
- `POST /api/user-context/{user_id}/profile/resume` -- آپلود و پارس رزومه (UploadFile)
- `GET /api/user-context/{user_id}/preferences` -- دریافت ترجیحات
- `PATCH /api/user-context/{user_id}/preferences` -- بروزرسانی ترجیحات
- `POST /api/user-context/{user_id}/feedback` -- ثبت بازخورد
- `GET /api/user-context/{user_id}/history` -- تاریخچه تعاملات

### 8) Frontend UI
- `use-user-context.ts` hook با 5 hook: useUserContext, useUpdateProfile, useUploadResume, useUpdatePreferences, useSubmitFeedback
- تب "Profile" جدید در Settings:
  - بخش آپلود رزومه (PDF/DOCX/TXT) با دکمه Parse
  - نمایش پروفایل: نام، headline
  - نمایش مهارت‌ها با color-coding بر اساس level (expert=primary, advanced=emerald)
  - نمایش تجربه کاری با timeline
  - نمایش تحصیلات
  - خلاصه ترجیحات فعلی

---

## Config

| فایل | محتوا |
|------|-------|
| `config/user_context.yaml` | storage_path, profile, preferences defaults, history, session timeout, privacy |
| `src/aria/config/user_context.py` | Pydantic config models |

---

## تست‌ها

| فایل | تعداد | موضوع |
|------|-------|-------|
| `test_schema.py` | 21 | enums, Skill equality/hash, Experience duration, Identity touch, Profile helpers, Preferences domain, Session messages/expiry |
| `test_storage.py` | 7 | identity CRUD, profile CRUD, preferences CRUD, interaction save/load, cleanup |
| `test_manager.py` | 16 | load/save, identity update, profile set/update, preferences CRUD, session lifecycle, history, context_for_prompt, resume_text |
| `test_profile_builder.py` | 15 | skill extraction, contact extraction, section parsing, date normalization, manual creation, merge, headline guess |
| `test_preference_learner.py` | 4 | insufficient data, detail preference, concise preference, domain patterns |
| `test_feedback.py` | 12 | rating collect, retrieve, average, domain filter, correction (EN+FA), retry, sentiment (EN+FA+neutral) |
| **integration** `test_user_context_api.py` | 8 | get context, profile update, preferences CRUD, feedback, history |

**مجموع: 83 تست جدید**

---

## R&D پروژه‌های متن‌باز استفاده‌شده

| پروژه | کاربرد |
|-------|--------|
| ABHINAVJINDAL26/Resume-Parser-AI | الگوی section detection + NER |
| kishorekanna-sathya/resume-parser | الگوی pipeline: text → sections → entities |
| openaiotlab/ContextAgent | معماری context-aware agent |
| bowen-upenn/PersonaMem | dynamic user profiling |
| benfred/implicit | الگوریتم‌های collaborative filtering |

---

## نتیجه تست سرتاسری

```
598 passed (before phase 27)
  ↓
681 passed, 12 skipped, 0 failed (after phase 27)
```

Frontend build: موفق -- 9 صفحه بدون خطا (Settings: 52.5 kB)
