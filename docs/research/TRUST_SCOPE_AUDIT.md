# Trust Scope Audit

## Finding

Trust has two distinct runtime mechanisms. `HandExecutor` invokes the generic `TrustGate.check_execution` for every capability. Separately, `ToolTrustRegistry.resolve` is conditionally invoked only when metadata contains a non-local `mcp_server`/`mcp_id`. The latter is the component that exposes score, tier, confirmation, and judge decisions.

Consequently, the Phase 2 local file adapter correctly recorded `trust_scoring_skipped_local`; this is not evidence that Trust is disabled globally. It is evidence that the scored tool-relationship mechanism is currently MCP-scoped.

## Phase 3 decision

No generic-local trust retrofit will be made merely to create an effect. A Trust comparison is architecturally valid only with a local mock MCP relationship or a pre-existing generic TrustGate signal that can be observed independently. Until such a protocol is frozen and executed, the Trust contribution status is **NOT EVALUATED DUE TO ARCHITECTURAL SCOPE**.
