# گزارش تکمیل فاز ۲۴: UI Design Spec & Architecture RFC

> **تاریخ:** 2026-02-06  
> **وضعیت:** تکمیل شد  
> **بازبینی نهایی:** 2026-02-06

---

## خلاصه فاز

پیاده‌سازی **UI Contract Validator v1.0** و **Design Tokens** -- اجزای قابل کد فاز طراحی UI:
- UI Contract Validator با preconditions, rate limiting, forbidden actions
- Design Tokens CSS Variables (Figma-ready)
- UI Contract Configuration YAML

---

## کارهای انجام‌شده

### 1) UI Contract Validator
- `validator.py` -- UIActionType (11 action), ValidationResult
- validate_action با preconditions (task_status, hitl_active)
- Rate limiting (send_chat: 10/60s)
- Forbidden actions (6 عمل ممنوع)
- Stop requires confirmation

### 2) Design Tokens
- `design-tokens.css` -- CSS Variables
- Colors (bg, text, accent, success, warning, danger)
- Spacing (xs-xl)
- Radius, Typography, Layout

### 3) Config
- `ui_contract.yaml` -- allowed/forbidden actions, rate limits
- `teacher_ui.yaml` برای سازگاری backward-compatible اضافه شده است، اما مرجع فعال تنظیمات Teacher UI همچنان `config/teacher.yaml` (بخش `teacher.ui`) است.

---

## تست‌ها

| فایل | تعداد | موضوع |
|------|-------|-------|
| `test_ui_contract.py` | 12 | Allowed, forbidden, preconditions, rate limit, confirmation |

### E2E
**نتیجه:** 282 passed, 1 skipped -- صفر خطا، صفر هشدار

---

## فایل‌ها

```
src/aria/ui/contract/__init__.py
src/aria/ui/contract/validator.py
src/aria/ui/styles/design-tokens.css
config/ui_contract.yaml
tests/unit/core/test_ui_contract.py
```

> **یادداشت معماری:** UI عملیاتی پروژه در مسیر `frontend/` (Next.js) است؛ مسیرهای React/Streamlit قدیمی صرفاً مرجع تاریخی هستند.

---

## چک‌لیست

- [x] UI Contract Validator v1.0
- [x] UIActionType (11 actions)
- [x] Precondition checks
- [x] Rate limiting
- [x] Forbidden actions list
- [x] Design Tokens CSS
- [x] UI Contract config
- [x] 12 تست pass
- [x] 282 تست E2E pass
- [x] صفر هشدار
