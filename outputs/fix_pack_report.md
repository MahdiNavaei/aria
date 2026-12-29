# Fix Pack Report — HITL, Warmup, Router, Stability

**Branch:** `fix/hitl-warmup-router-stability_20260218_2000`  
**Date:** 2026-02-18

---

## What Was Fixed (mapped to report.md issues)

### Phase 1 — Professional Warm-Up
- **WarmUpManager** runs: Redis ping, Kafka connectivity, Ollama fast probe, MCP status, WebSocket readiness
- **Endpoints:** `GET /api/warmup/status`, `POST /api/warmup/run`
- **Metrics:** `aria_warmup_runs_total`, `aria_warmup_failures_total`, `aria_warmup_duration_ms`

### Phase 2 — Router
- **Capability Registry** in `config/routing.yaml` (no hardcoded tool names)
- **Respond-only detector:** short prompt, no tool verbs → `generic` (not desktop)
- **Smoke prompt** "سلام. فقط یک کلمه بگو: آماده" routes to respond_only
- **Generic domain** no longer mapped to desktop; brain fast path for chat-only

### Phase 3 — HITL UX/Notification
- **WebSocket:** `hitl.pending_created` when HITL is created
- **API:** `GET /api/hitl/pending_count`, `GET /api/hitl/latest_pending`
- **Frontend:** Global sticky banner, sidebar badge, status "Waiting for approval"

### Phase 4 — Backend Stability
- **4.1** Checkpoint serialization: `_message_to_dict` for observations_history
- **4.2** Memory lookup: `_normalize_retrieval_payloads` (str→dict)
- **4.3** Skill reason: guard `index = getattr(store, "_index", None) or {}`
- **4.4** WebSocket: guard connection state, catch ConnectionResetError, disconnect on send fail
- **4.5** Playwright: TargetClosedError → controlled RuntimeError (non-fatal)

---

## How to Verify Manually in UI

1. **Warmup:** `curl -X POST http://localhost:8000/api/warmup/run` then `curl http://localhost:8000/api/warmup/status`
2. **Respond-only:** Send "سلام. فقط یک کلمه بگو: آماده" → should get chat response, no desktop/web.agent
3. **HITL banner:** Trigger HITL (e.g. safety block) → banner appears, sidebar shows badge
4. **Task status:** When blocked for HITL → shows "Waiting for approval"

---

## Exact Tests and Results

| Test | Result |
|------|--------|
| `test_checkpoint_serializes_langchain_messages` | PASSED |
| `test_memory_lookup_normalizes_string_payload` | PASSED |
| `test_skill_reason_collection_handles_none` | PASSED |
| `test_warmup_status_schema` | PASSED |
| `test_warmup_run_triggers_checks` | PASSED |
| `test_router_routes_safe_short_reply_to_respond_only` | PASSED |
| `test_router_blocks_desktop_when_mcp_disconnected_with_actionable_error` | PASSED |
| `test_registry_add_new_domain_without_code_change` | PASSED |
| `test_hitl_pending_count` | PASSED |
| `test_hitl_latest_pending` | PASSED |
| `test_warmup_status_schema` (API) | PASSED |
| `test_warmup_run_returns_run_id` | PASSED |

**Frontend lint:** `npm --prefix frontend run lint` — passed

---

## Known Limitations Remaining

- Backup/working branch push may fail if `origin` remote is not configured
- HITL pending index uses Redis set; InMemoryStateStore fallback works but is process-local
- Playwright TargetClosedError: retry with new context not implemented; controlled failure only
- Respond-only fast path uses `ModelRole.BRAIN_PERSIAN`; may need model fallback if unavailable
