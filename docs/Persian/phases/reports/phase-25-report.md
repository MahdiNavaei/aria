# گزارش تکمیل فاز ۲۵: UI Integration + Interaction Contract

> **تاریخ:** 2026-02-06  
> **وضعیت:** تکمیل شد  
> **بازبینی نهایی:** 2026-02-06

---

## خلاصه فاز

پیاده‌سازی اجزای backend فاز UI Integration:
- **Onboarding System** -- مدیریت onboarding کاربر با ۴ مرحله
- **Trust Calibration** -- per-capability trust با erosion/repair
- **Data Transparency API** -- کنترل‌های کاربر برای داده‌هایش
- UI Contract Validator از فاز ۲۴ موجود بود

---

## کارهای انجام‌شده

### 1) User Onboarding
- `steps.py` -- ۴ مرحله: welcome, safety_intro (non-skippable), profile_setup, first_task
- `manager.py` -- OnboardingManager با state tracking per user
- is_first_run, get_current_step, complete_step (with skip), reset
- config/onboarding.yaml

### 2) Trust Calibration (Per-Capability)
- `calibration.py` -- TrustCalibrationManager
- ۴ سطح trust: OBSERVE, ASSIST, ACT, DELEGATE
- Erosion: score decay on errors with cooldown
- Repair: score boost on success with consecutive bonus
- Override: manual level adjustment within bounds
- Score-to-level mapping with min/max constraints
- Default capabilities: form_fill, job_apply, browser_navigation, screenshot_capture

### 3) Data Transparency API
- `data_controls.py` -- DataTransparencyAPI
- get_data_categories: ۶ دسته با description/retention/deletion_type
- delete_category, reset_skills, revoke_access
- Integration با Phase 23 governance module

---

## تست‌ها

| فایل | تعداد | موضوع |
|------|-------|-------|
| `test_phase25.py` | 22 | Onboarding (8), Trust Calibration (10), Data Transparency (4) |

### E2E سرتاسری
```
304 passed, 1 skipped -- ALL phases 12-25 verified
FastAPI app: 39 routes, 0 errors, 0 warnings
```

---

## فایل‌ها

### جدید
```
src/aria/ui/onboarding/__init__.py
src/aria/ui/onboarding/steps.py
src/aria/ui/onboarding/manager.py
src/aria/core/trust/calibration.py
src/aria/ui/api/__init__.py
src/aria/ui/api/data_controls.py
config/onboarding.yaml
tests/unit/core/test_phase25.py
```

---

## چک‌لیست

- [x] Onboarding Steps (4 steps, safety non-skippable)
- [x] OnboardingManager (state tracking, first-run detection)
- [x] Trust Calibration (erosion/repair/override)
- [x] Per-capability trust levels (4 levels)
- [x] Data Transparency API
- [x] Integration با Phase 23 (governance)
- [x] Config files
- [x] 22 تست فاز 25 pass
- [x] 304 تست E2E (فاز 12-25) pass
- [x] صفر هشدار
- [x] تمام ۱۴ فاز (12-25) import verified
- [x] FastAPI app: 39 routes active
