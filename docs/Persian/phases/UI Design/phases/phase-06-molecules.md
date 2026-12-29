---
title: "Phase 06: Molecules — مولکول‌های UI"
version: v2.0
date: "2026-02-15"
status: final
depends_on: ["phase-05"]
enables: ["phase-07", "phase-08"]
type: implementation-phase
changelog:
  - v2.0: TimelineEvent event-grade، ConfidenceBadge thresholds، MetricCard sparkline، EmptyState، InlineNotice، KeyValueRow، FilterBar، Non-goals
---

# فاز ۰۶: Molecules

<div align="center">

**MetricCard · ConfidenceBadge · TimelineEvent · EmptyState · InlineNotice · KeyValueRow · FilterBar · …**

ترکیب Atoms — در سطح observability ابزارهای واقعی

</div>

---

## ۱. هدف فاز

پیاده‌سازی **Molecules** کامل — الگوهای تکرارشونده که در همه صفحات استفاده می‌شوند و UI را «لوکس و یکدست» می‌کنند.

---

## ۲. تحویلی‌ها

| # | کامپوننت | Props کلیدی | فایل |
|---|----------|-------------|------|
| 1 | MetricCard | title, value, change, icon, **sparkline?** | `molecules/metric-card.tsx` |
| 2 | ConfidenceBadge | confidence, showLabel, showBar, **showValue?** | `molecules/confidence-badge.tsx` |
| 3 | TimelineEvent | timestamp, source, message, **kind, severity, eventId, evidenceRef, cta** | `molecules/timeline-event.tsx` |
| 4 | ConnectionStatus | state, latency | `molecules/connection-status.tsx` |
| 5 | EmptyState | title, description, CTA | `molecules/empty-state.tsx` |
| 6 | InlineNotice / Banner | variant: info/warn/danger, message, CTA? | `molecules/inline-notice.tsx` |
| 7 | KeyValueRow | label, value, copyable?, truncation | `molecules/key-value-row.tsx` |
| 8 | KeyValueList | items: KeyValueRow[] | `molecules/key-value-list.tsx` |
| 9 | FilterBar | search, chips, clearAll | `molecules/filter-bar.tsx` |
| 10 | FilterChip | (از Chip extend) | `atoms/chip.tsx` |

---

## ۳. جزئیات هر Molecule

### ۳.۱ MetricCard

```typescript
interface MetricCardProps {
  title: string;
  value: string | number;
  change?: { value: number; positive: boolean };
  icon?: React.ReactNode;
  sparkline?: number[]; // 10–20 نقطه (اختیاری، برای Vercel/Linear-grade)
}
```

- API/props برای sparkline همین‌جا قفل — حتی اگر پیاده‌سازی بعداً

### ۳.۲ ConfidenceBadge

**Thresholds (ثابت و مستند):**
- High: ≥ 0.8
- Medium: 0.5 – 0.79
- Low: < 0.5

```typescript
interface ConfidenceBadgeProps {
  confidence: number; // 0–1
  showLabel?: boolean;
  showBar?: boolean;
  showValue?: boolean; // مثلاً 0.86 + tooltip "confidence meaning"
}
```

### ۳.۳ TimelineEvent — event-grade

```typescript
interface TimelineEventProps {
  timestamp: string;
  source: "brain" | "eye" | "hand" | "user" | "system";
  message: string;
  jumpAnchor?: string;
  kind?: "plan" | "vision" | "action" | "gate" | "error";
  severity?: "info" | "warn" | "critical";
  eventId?: string;
  evidenceRef?: { snapshotId?: string; url?: string };
  cta?: { label: string; action: string }[]; // Open Chat, Open Run, Open Inspector
}
```

**Row layout contract:**
- طول متن: truncation با max-width
- wrap: single line با ellipsis
- tooltip برای متن کامل

### ۳.۴ EmptyState

```typescript
interface EmptyStateProps {
  title: string;
  description?: string;
  cta?: { label: string; href?: string; onClick?: () => void };
}
```

- برای Inbox، Runs، Inspector وقتی خالی

### ۳.۵ InlineNotice / Banner

```typescript
interface InlineNoticeProps {
  variant: "info" | "warn" | "danger";
  message: string;
  cta?: { label: string; onClick?: () => void };
}
```

- برای clarification pending، خطاها، هشدارها

### ۳.۶ KeyValueRow / KeyValueList

- Label + value
- value می‌تواند copyable باشد (CopyButton)
- truncation + tooltip

### ۳.۷ FilterBar

- Search input
- Chip filters (از FilterChip)
- Clear all
- استاندارد برای Inbox، Runs، Timeline

---

## ۴. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | MetricCard با sparkline prop | Manual |
| 2 | ConfidenceBadge با thresholds و showValue | Manual |
| 3 | TimelineEvent با kind، cta، evidenceRef | Manual |
| 4 | EmptyState، InlineNotice | Manual |
| 5 | FilterBar در Inbox/Runs | Manual |
| 6 | KeyValueRow با copyable | Manual |

---

## ۵. Non-goals / Anti-patterns

| Anti-pattern | جایگزین |
|--------------|---------|
| هر صفحه یک مدل Filter | FilterBar استاندارد |
| TimelineEvent فقط message | event-grade با kind، cta |
| Empty بدون CTA | EmptyState با CTA |
| Confidence بدون threshold | thresholds ثابت |

---

## ۶. UI Quality Harness (الزامی)

**حداقل قابل قبول:**

یک صفحه داخلی: `/playground/ui` یا `/dev/ui-kit`

- همه Atom/Molecule با stateهای مهم: default, hover, focus, disabled, error, loading, empty
- RTL toggle + theme toggle + density toggle
- برای تست و ارائه پروژه

*(می‌تواند در phase-03 یا 06 تحویل شود)*

---

*مرجع: [phase-00 بخش ۳.۲](../phase-00-ui-redesign.md#۳۲-molecules)*
