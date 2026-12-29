# V1 Capability Inventory

This inventory is used by release gates to prevent accidental removal of existing capabilities.

## Brain
- `src/aria/core/brain/graph.py`
- `src/aria/core/brain/nodes/planner.py`
- `src/aria/core/brain/nodes/reasoner.py`
- `src/aria/core/brain/nodes/executor.py`
- `src/aria/core/brain/nodes/hitl.py`
- `src/aria/core/brain/nodes/observer.py`

## Eye
- `src/aria/core/eye/eye.py`
- `src/aria/core/eye/perception.py`

## Hand
- `src/aria/core/hand/hand.py`
- `src/aria/core/hand/executor.py`
- `src/aria/core/hand/guards/domain_guard.py`
- `src/aria/core/hand/guards/ssrf_guard.py`
- `src/aria/core/hand/windows/uiref_resolver.py`

## Web / Desktop Automation
- `src/aria/adapters/browser/adapter.py`
- `src/aria/adapters/desktop/adapter.py`

## MCP Connectors
- `src/aria/adapters/mcp/client.py`
- `src/aria/adapters/mcp/tools.py`

## HITL
- `src/aria/core/brain/nodes/hitl.py`
- `src/aria/api/routes/hitl.py`
- `src/aria/hitl/timeout_worker.py`

## Teacher/Judge/Learning
- `src/aria/core/teacher_judge/kafka_contracts.py`
- `src/aria/core/memory/consolidation.py`
- `src/aria/core/models/qlora_pipeline.py`

## Vendor/Cloned Tools (Reachability Required)
- `vendor/browser_use`
- `vendor/mcp-playwright`
- `vendor/playwright-mcp`
- `vendor/servers`

