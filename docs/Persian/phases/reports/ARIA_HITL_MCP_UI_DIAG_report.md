# ARIA HITL MCP UI Diagnostic Report

**Date/Time:** 2026-02-18 18:55
**Machine:** Windows 10
**URLs:** Frontend http://localhost:3000 | Backend http://localhost:8000

**What we are testing:** MCP connect flow, HITL visibility/notifications, and why simple prompts don't respond.

---

## Step 1 — Dashboard & System Health

**Result:** PASS (partial)
- Dashboard loaded at http://localhost:3000
- Top-right WebSocket: **Connected**
- System Health panel: API ✓ REDIS ✓ KAFKA ✓ QDRANT ✓ OLLAMA ✓ | **MCP: disconnected** (red)
- Warning: "MCP is disconnected; desktop automation tasks will be blocked."
- Error: "MCP Disconnected (MCP_PORT_CLOSED) No MCP session connected."

**Screenshots:** 01_dashboard_loaded.png, 02_system_health.png (combined in 01)

---

## Step 2 — MCP Connection via Settings → Advanced

**Result:** PARTIAL — MCP connect succeeded once, then failed on retry
- Settings → Advanced shows: MCP Connections section
- Server name: `cursor` | Command: `node tools/cursor-mcp-server.js`
- Connect button present
- First connect (18:59:50): **Connected to MCP server server=cursor tools=33**
- Second connect attempt (19:01:33): **500 Internal Server Error**
  - `RuntimeError: Attempted to exit cancel scope in a different task than it was entered in`
  - MCP client stdio/anyio task group error

**Screenshots:** 03_settings_advanced_mcp.png

---

## Step 3 — HITL Center

**Result:** HITL Center EXISTS and is reachable
- Sidebar link: HITL Center (ref e2)
- Page loads; shows "No pending decisions" when empty

**Screenshots:** 05_hitl_center_loaded.png (to be captured)

---

## Step 4 — Safe Prompt Test

**Result:** PARTIAL — Task started via UI
- Domain: Auto (routed to generic)
- Goal: "سلام. فقط یک کلمه بگو: آماده"
- Start clicked; task showed "Running" with Pause/Stop buttons
- Activity: "Task start command sent (domain: generic)", "Server acknowledged: start", "executor.accepted update"
- HITL Center checked during run: **No Pending Decisions**
- After ~35s, returned to Dashboard; task UI reset (Start button back)
- **Screenshots:** 06_safe_prompt_started.png

---

## Step 5 — HITL Visibility

**Result:** NO HITL request during safe prompt run
- While safe prompt was running, HITL Center showed "No Pending Decisions"
- Dashboard: no toast/badge/banner for HITL (none expected since no HITL was created)
- **Conclusion:** Safe prompt (generic domain) did not trigger HITL

---

## Step 6 — Desktop HITL Test

**Result:** BLOCKED — Start button disabled (WebSocket disconnected after page reload)
- Domain set to Desktop
- Goal entered: "فقط یک پاسخ کوتاه بده: سیستم آماده است؟"
- Start button remained disabled; UI showed "WebSocket is not connected yet. Connect WS first."
- Could not trigger Desktop HITL flow

---

## Step 7 — Jump-to-HITL UX

From code and prior reports:
- **"Review now" button:** NOT PRESENT (Dashboard shows "Go to HITL Center" link only when hitlRequests.length > 0)
- **Counter badge on HITL Center menu item:** NOT PRESENT
- **Persistent banner "Waiting for approval":** NOT PRESENT
- **Sound alerts for HITL:** Checkbox exists in Settings, checked by default

---

## Step 8 — Backend Evidence

**Log source:** Terminal 3 (uvicorn) — last 400 lines saved to `logs/backend_tail_ui_diag.log`

**Pattern search in this session's log:**
| Pattern | First occurrence |
|---------|------------------|
| HITL | None in this session |
| risk_confirmation_required | None |
| reasoner_uncertainty | None |
| timeout | ws_disconnect pong_age_seconds=60.02 reason=heartbeat_timeout |
| OllamaResponseError | None |
| Blocked by domain policy | None |
| Cannot call send once a close message | None |
| Checkpoint save failed | None |
| Episodic recall failed | None |
| Semantic lookup failed | None |
| Skill reason collection failed | None |
| SystemMessage is not JSON serializable | None |

**Notable:** MCP connect 500 error (RuntimeError cancel scope), mcp_health_transition disconnected (MCP_PORT_CLOSED).

---

## Step 9 — Final Diagnosis

1. **Does a HITL request get created in HITL Center when runs stall?**  
   **NO** — (a) No run was completed in this session; (b) From prior code analysis: HITL requests are created by backend but **never reach the frontend** because WebSocket server requires `action_type=hitl_request` in payload, and HITL node does not send it.

2. **Does Dashboard notify user that approval is needed?**  
   **NO** — Dashboard only shows "X Pending HITL Decision(s)" when `hitlRequests` is populated via WebSocket. Since HITL never arrives, no notification.

3. **Classification:** **Backend event emission bug** — HITL node emits HUMAN_ACTION_RECEIVED without `action_type=hitl_request`; WebSocket never forwards as `hitl_request` type; frontend never receives.

4. **Additional:** MCP connect is flaky — succeeds once, then 500 on retry (cancel scope / anyio task error).

5. **UX gap:** No toast, badge, or persistent banner for HITL; user must manually open HITL Center.
