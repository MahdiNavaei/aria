---
title: "Phase Index — فهرست فازهای پیاده‌سازی UI Mission Control"
version: v1.0
date: "2026-02-15"
status: final
type: index
---

# فهرست فازهای پیاده‌سازی UI — ARIA Mission Control

<div align="center">

**۲۴ فاز پیاده‌سازی — از Design System تا Migration**

هر فاز شامل: هدف، وابستگی‌ها، تحویلی‌ها، Acceptance Criteria، جزئیات بخش‌ها

</div>

---

## نقشه کلی

```
phase-00 ─┬─ phase-01 ─┬─ phase-02
(Design)  │  (Impl Spec)│  (Tech Spec)
          │             │
          └─────────────┴──► phase-03 ──► phase-04 ──► phase-05 ──► phase-06
                                    (Design System)  (App Shell)  (Atoms)    (Molecules)
                                                                                    │
          ┌───────────────────────────────────────────────────────────────────────┘
          │
          ▼
    phase-07 ──► phase-08 ──► phase-09 ──► phase-10
    (Dashboard)  (Inbox)     (Runs List)  (Run Detail L1)
          │           │            │              │
          │           │            └──────────────┼──► phase-11 ──► phase-12
          │           │                          │    (Run L2)     (Run Timeline)
          │           │                          │
          │           └──────────────────────────┼──► phase-13 (ChatSheet)
          │                                      │
          └──────────────────────────────────────┼──► phase-14 (HITL)
                                                 │
    phase-15 ──► phase-16 ──► phase-17 ──► phase-18
    (Jobs)       (Analytics)  (Artifacts)  (Inspector)
                                                 │
    phase-19 (Settings) ──► phase-20 (WS→Inbox) ──► phase-21 (i18n) ──► phase-22 (Perf) ──► phase-23 (Migration)
```

---

## جدول فازها

| # | فاز | عنوان | وابستگی | تحویلی اصلی |
|---|-----|-------|---------|-------------|
| 00 | [phase-00](./phase-00-ui-redesign.md) | Design Spec | — | سند طراحی کامل |
| 01 | [phase-01](./phase-01-ui-implementation-spec.md) | Implementation Spec | 00 | Use When، States، Wireframes |
| 02 | [phase-02](./phase-02-ui-technical-spec.md) | Technical Spec | 01 | API/WS، Stores، Gap |
| **03** | [phase-03](./phases/phase-03-design-system.md) | Design System Foundation | 02 | Tokens، Colors، Typography |
| **04** | [phase-04](./phases/phase-04-app-shell.md) | App Shell | 03 | Layout، Sidebar، TopBar، ConnectionBar |
| **05** | [phase-05](./phases/phase-05-atoms.md) | Atoms | 03 | Button، Badge، Input، Skeleton |
| **06** | [phase-06](./phases/phase-06-molecules.md) | Molecules | 05 | MetricCard، TimelineEvent، ConnectionStatus |
| **07** | [phase-07](./phases/phase-07-dashboard.md) | Dashboard | 04, 06 | ActionRequiredStrip، Metrics، Active Run |
| **08** | [phase-08](./phases/phase-08-inbox.md) | Inbox Page | 04, 06, 07 | InboxPage، InboxQueue، InboxItemRow |
| **09** | [phase-09](./phases/phase-09-runs-list.md) | Runs List | 04, 06 | RunsListPage، RunsTable |
| **10** | [phase-10](./phases/phase-10-run-detail-l1.md) | Run Detail L1 | 04, 06, 09 | L1 Strip، Actions |
| **11** | [phase-11](./phases/phase-11-run-detail-l2.md) | Run Detail L2 | 10 | Plan، Vision، Reasoning، Activity |
| **12** | [phase-12](./phases/phase-12-run-detail-timeline.md) | Run Detail Timeline | 11 | Timeline، Jump Anchors |
| **13** | [phase-13](./phases/phase-13-chatsheet.md) | ChatSheet | 04, 05 | GlobalChatSheet، ContextPill |
| **14** | [phase-14](./phases/phase-14-hitl-center.md) | HITL Center | 04, 06, 08 | HITLDecisionCard v2 |
| **15** | [phase-15](./phases/phase-15-jobs.md) | Jobs Page | 04, 06 | Jobs search، cards، apply |
| **16** | [phase-16](./phases/phase-16-analytics.md) | Analytics Page | 04, 06 | Charts، Period، Learning |
| **17** | [phase-17](./phases/phase-17-artifacts.md) | Artifacts Page | 04, 06 | Tabs، ArtifactCard grid |
| **18** | [phase-18](./phases/phase-18-inspector.md) | Inspector Page | 04, 06 | Why NOT، Compare، Replay |
| **19** | [phase-19](./phases/phase-19-settings.md) | Settings Page | 04, 06 | Tabs، Advanced panels |
| **20** | [phase-20](./phases/phase-20-websocket-inbox.md) | WebSocket → Inbox | 08, 13 | WS handlers، inbox-store |
| **21** | [phase-21](./phases/phase-21-i18n-rtl.md) | i18n & RTL | 04–19 | next-intl، RTL mirror |
| **22** | [phase-22](./phases/phase-22-performance.md) | Performance & Quality | 07–20 | LCP، lazy-load، Quality Bar |
| **23** | [phase-23](./phases/phase-23-migration.md) | Migration & Cutover | 07–22 | Parallel run، cutover |

---

## گروه‌بندی منطقی

| گروه | فازها | هدف |
|------|-------|-----|
| **Foundation** | 03–06 | Design System، Layout، Components پایه |
| **Core Ops** | 07–14 | Dashboard، Inbox، Runs، Run Detail، ChatSheet، HITL |
| **Workspace** | 15–18 | Jobs، Analytics، Artifacts، Inspector |
| **System** | 19 | Settings |
| **Integration** | 20–23 | WebSocket، i18n، Performance، Migration |

---

## ترتیب اجرای پیشنهادی

1. **03 → 04 → 05 → 06** (Foundation — ترتیب ثابت)
2. **07** (Dashboard — اولین صفحه قابل دمو)
3. **08** (Inbox — حیاتی برای Ops Flow)
4. **13** (ChatSheet — قبل از Run Detail برای context)
5. **09 → 10 → 11 → 12** (Runs — زنجیره وابسته)
6. **14** (HITL)
7. **15, 16, 17, 18** (Workspace — موازی)
8. **19** (Settings)
9. **20 → 21 → 22 → 23** (Integration — ترتیب ثابت)

---

## سندهای مرجع

| سند | کاربرد |
|-----|--------|
| [UI-UX-Handbook.md](./UI-UX-Handbook.md) | راهنمای حرفه‌ای UI/UX — Event semantics، No dead ends، Taxonomy، Motion policy، Playground |

---

*مرجع طراحی: [phase-00](./phase-00-ui-redesign.md) · مرجع فنی: [phase-02](./phase-02-ui-technical-spec.md) · مرجع UI/UX: [UI-UX-Handbook](./UI-UX-Handbook.md)*
