---
title: "Phase 13: ChatSheet — کنسول عملیات Context-aware"
version: v1.1
date: "2026-02-15"
status: final
depends_on: ["phase-04", "phase-05", "phase-08"]
enables: ["phase-20"]
type: implementation-phase
changelog:
  - v1.1: Conversation model، Context guardrail، Message types، Inbox/Run links، Privacy/Redaction
---

# فاز ۱۳: ChatSheet — کنسول عملیات

<div align="center">

**یک Thread · فیلتر Run · Message types · Evidence links · PII-safe**

نه چت عمومی — کنسول عملیات

</div>

---

## ۱. هدف فاز

پیاده‌سازی **ChatSheet** به‌عنوان **کنسول عملیات** — Context-aware، با Message types مشخص، پیوند به Inbox/Run، و محافظت از PII.

---

## ۲. Conversation Model (قرارداد قفل‌شده)

**حالت A (پیشنهاد):** یک Thread واحد + فیلتر run (default روی context فعلی)

- تمام پیام‌ها در یک thread
- فیلتر بر اساس `runId` — پیش‌فرض: context فعلی
- Search/history روی همان thread با فیلتر

**حالت B (رد شده):** Thread جدا per-run — سوئیچ در ChatSheet. خطر «ارسال به run اشتباه» و پیچیدگی search.

**تصمیم:** حالت A — یک Thread + فیلتر run.

---

## ۳. Context Guardrail

اگر کاربر در ChatSheet context Run #218 است ولی صفحه فعلی Run #219 را می‌بیند:

```
⚠ You're chatting in context of Run #218  [Switch to #219]
```

- هشدار سبک (نه modal)
- دکمه Switch برای تغییر context
- جلوگیری از ارسال به context اشتباه

---

## ۴. Message Types (تعریف در spec)

| type | نمایش | CTA |
|------|-------|-----|
| `clarification_request` | سوال + options chips | — |
| `clarification_response` | پاسخ کاربر | — |
| `hitl_request` | اطلاع + لینک به /hitl | [Go HITL] |
| `system_notice` | ws down / resumed | — |
| `agent_summary` | یک خط «what changed» | — |
| `text` | پیام معمولی | — |

**هر پیام agent که blocker است** باید CTA داشته باشد: [Open Inbox item] [Open Run].

---

## ۵. پیوند به Inbox و Run

- پیام‌های blocker: CTA مستقیم به Inbox item و Run
- حلقه بسته: Chat ↔ Inbox ↔ Run ↔ Inspector — No dead ends

---

## ۶. Privacy / Redaction (برای job-apply حیاتی)

| الزام | رفتار |
|-------|-------|
| **PII masking** | email, phone, address, credentials — masking ساده در UI |
| **Toggle reveal** | کاربر می‌تواند با کلیک نمایش دهد |
| **Paste credential** | جلوگیری یا هشدار قبل از paste |
| **پیش‌فرض** | masked |

---

## ۷. تحویلی‌ها

| # | تحویلی | فایل |
|---|--------|------|
| 1 | GlobalChatSheet | `organisms/global-chat-sheet.tsx` |
| 2 | ContextPill | `molecules/context-pill.tsx` |
| 3 | ContextGuardrail | `molecules/context-guardrail.tsx` |
| 4 | ChatMessage (با types) | `molecules/chat-message.tsx` |
| 5 | ChatThread | با فیلتر run |
| 6 | ChatComposer | با PII guard |
| 7 | ui-store extend | `chatSheetOpen`, `chatContextRunId` |

---

## ۸. ساختار ChatSheet

```
GlobalChatSheet
├── ChatHeader
├── ContextPill + [Switch context]
├── ContextGuardrail (اگر page run ≠ context run)
├── ChatThread (فیلتر run)
│   ├── clarification_request [Run #218] + options + [Open Inbox]
│   ├── clarification_response [User]
│   └── agent_summary [Run #218] + [Open Run]
├── ChatComposer
│   ├── PII paste guard
│   └── Quick replies (chips)
└──
```

---

## ۹. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | Conversation model: یک Thread + فیلتر run | Manual |
| 2 | Context guardrail وقتی page ≠ context | Manual |
| 3 | Message types مطابق spec | Manual |
| 4 | Blocker message با CTA به Inbox/Run | Manual |
| 5 | PII masking + toggle reveal | Manual |
| 6 | Paste credential: block یا warn | Manual |

---

## ۱۰. Cross-link Rule

Chat ↔ Inbox ↔ Run ↔ Inspector — هیچ dead end.

---

*مرجع: [phase-00 بخش ۲.۵](../phase-00-ui-redesign.md#بخش-۲۵-چت-یکپارچه-و-context-aware)*
