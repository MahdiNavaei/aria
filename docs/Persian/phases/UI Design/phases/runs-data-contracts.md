---
title: "Runs Data Contracts v1.1 — قراردادهای داده Runs"
version: v1.1
date: "2026-02-15"
status: final
type: data-contract
applies_to: ["phase-09", "phase-10", "phase-11", "phase-12"]
---

# Runs Data Contracts v1.1

<div align="center">

**پایهٔ مشترک فازهای ۰۹–۱۲**

RunSummary · RunContext · TimelineEvent v2

</div>

---

## ۰.۱ RunSummary v1.1 (Runs List)

```typescript
interface RunSummary {
  runId: string;
  status: "idle" | "running" | "paused" | "completed" | "failed" | "blocked";
  goal: string;
  started_at: string;
  latency?: number;
  trust: "DELEGATE" | "ACT" | "OBSERVE" | "ASSIST";
  action_required: "none" | "clarification" | "hitl" | "approval" | "failure";
  blocked_reason?: string;
  blocked_inbox_item_id?: string;
  plugin?: string;           // LinkedIn, Indeed, …
  last_event_at?: string;
  is_stale?: boolean;       // computed: last_event_at > threshold
  trace_id_short?: string;  // نمایش کوتاه + copy
}
```

---

## ۰.۲ RunContext v1.1 (Run Detail L1)

```typescript
interface RunContext {
  runId: string;
  status: string;
  trust: string;
  goal: string;
  started_at: string;
  updated_at: string;
  last_event_at?: string;
  latency?: number;
  next_step?: string;
  block_reason?: string;
  blocked_inbox_item_id?: string;
  blocked_inbox_item_type?: string;
  trace_id?: string;
  span_id?: string;
  session_id?: string;
  browser_session_id?: string;
  agent_build?: string;
  model?: string;
  plugin_version?: string;
}
```

---

## ۰.۳ TimelineEvent v2 (Phase 12 + cross-linking)

```typescript
interface TimelineEvent {
  event_id: string;         // stable
  ts: string;
  actor: "brain" | "eye" | "hand" | "user" | "system";
  kind: "plan" | "vision" | "action" | "gate" | "error" | "info";
  severity: "low" | "medium" | "high" | "critical";
  step_id?: string;
  summary: string;
  duration_ms?: number;
  evidence_refs?: Array<{
    type: "snapshot" | "url" | "selector" | "artifact";
    id: string;
  }>;
  cta?: {
    primary: "open_chat" | "go_hitl" | "open_inbox" | "open_inspector" | "open_run";
    ref?: string;
  };
}
```

**Fallback:** اگر backend v2 کامل نداد: `kind="info"`, `severity="medium"`, `evidence_refs=[]`.

---

## No Dead Ends Rule (قانون طلایی)

| وضعیت | الزام |
|-------|-------|
| **Run blocked** | لینک به Inbox item قابل کلیک |
| **Run failed** | CTA اصلی = Open Inspector |
| **Blocker event در timeline** | CTA: Open Chat / Go HITL |

هر Run blocked → Inbox item. هر Run failed → Inspector. هیچ dead end.
