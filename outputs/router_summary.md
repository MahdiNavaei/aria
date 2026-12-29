# Router Fix Summary

## Before

- Hardcoded keyword mapping in `TaskRouter`
- `generic` domain always mapped to `desktop` → triggered desktop.type/web.agent and HITL
- Smoke prompt "سلام. فقط یک کلمه بگو: آماده" routed to desktop

## After

### Capability Registry

- `src/aria/core/router/capability_registry.py` loads from `config/routing.yaml`
- Registry entries: `domain`, `required_tools`, `risk_level`, `keywords`, `mcp_required`
- New domains can be added via config without code change

### Routing Algorithm

1. **Respond-only detector** (cheap, deterministic):
   - Short prompt (≤200 chars), no tool verbs, no file/app/site intents → `respond_only`
   - Tool verbs: open, click, fill, type, navigate, extract, run, execute, etc.
   - Action intents: file, folder, app, site, url, browser, excel, etc.

2. **UI domain selection** respected as strong hint (unchanged)

3. **Keyword match** from registry-backed keywords (config overrides built-in)

4. **Fallback** to `generic` when no match

### Generic Domain

- `generic` is **no longer** mapped to `desktop`
- Stays `generic` for respond-only / chat flow
- Brain fast path: when `domain == "generic"` and `is_respond_only(goal)`, runs LLM chat only (no planner, no desktop.type/web.agent, no HITL)

### MCP Gating

- `_ensure_domain_dependencies` raises actionable `ValueError` when desktop is selected and MCP is disconnected
- Error includes `MCP_PORT_CLOSED` and retry hint

## Tests Executed

| Test | Result |
|------|--------|
| `test_router_routes_safe_short_reply_to_respond_only` | PASSED |
| `test_router_blocks_desktop_when_mcp_disconnected_with_actionable_error` | PASSED |
| `test_registry_add_new_domain_without_code_change` | PASSED |
| `test_router_does_not_route_tool_intent_to_respond_only` | PASSED |
| `test_tasks_resolve_domain_keeps_generic` | PASSED |
