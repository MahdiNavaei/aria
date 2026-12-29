# Trace and Baggage Policy

## Scope
This policy defines how ARIA sanitizes W3C trace context and controls OpenTelemetry baggage propagation across trust boundaries.

## Strict Trace Handling
ARIA enforces:
- validate `traceparent` format and semantics (`version=00`, non-zero trace-id, non-zero parent-id, lowercase hex),
- if `traceparent` is invalid: ignore it, drop `tracestate`, and do not trust attached trace metadata.

Implementation:
- `src/aria/core/events/trace_context.py`
- `src/aria/core/events/envelope_contract.py`

## Baggage Boundary Policy
Policy source:
- `contracts/trace/baggage-allowlist.yml`

Default behavior:
- `default_action: clear`
- baggage is cleared unless a boundary explicitly allowlists keys.

Configured untrusted boundaries:
- `hand_external_tool` (Hand -> web/desktop/tool execution)
- `mcp_connector` (MCP tool boundaries)
- `subprocess_os` (subprocess / OS boundaries)

Kafka boundary handling:
- Kafka header/payload trace context is filtered through boundary policy before propagation.

## Never Put Secrets in Baggage
Do **not** place PII, credentials, tokens, or secrets in baggage. Baggage may cross service/process boundaries and can appear in logs or telemetry pipelines.

## Runtime Hooks
- Kafka headers injection/extraction: `src/aria/core/events/envelope_contract.py`
- Kafka producer sanitize step: `src/aria/adapters/kafka/event_bus.py`
- Hand boundary metadata filtering: `src/aria/core/hand/executor.py`
- MCP argument filtering: `src/aria/core/mcp/client.py`
- Subprocess env stripping: `src/aria/adapters/browser/adapter.py`
