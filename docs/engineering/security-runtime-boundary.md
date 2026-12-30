# Runtime security boundary and limitations

ARIA keeps the policy wall, human confirmation, and effect ledger distinct
from model output. In this release-preparation branch:

- Direct browser navigation and an observable anchor's destination are checked
  before the browser action. A user-goal scope narrows the configured allowlist;
  global and persisted denies prevail. Ambiguous numeric/credential-bearing
  destinations and non-HTTP(S) URLs fail closed. Runtime results are also
  checked after the action.
- A click is invoked once. If its result is uncertain, the task is blocked
  for manual verification, not retried. The same effect key retains its
  reservation for the configured ledger lifetime and cannot be automatically
  repeated during that time. This does not claim global exactly-once behavior
  across different tasks, expired reservations, or third-party systems.
- Plaintext websocket transport is limited to loopback; remote endpoints
  require TLS. Deployments must configure valid HTTPS/WSS termination.
- The controlled Python-downloads read-only demonstration is a named
  site-specific extraction plugin. It is not generic vision grounding, and
  it does not perform downloads or submissions.
- Generated Python in the local model benchmark is inspected but never
  executed on the host. Coding functionality and aggregate ranking remain
  unscored until a verified isolated evaluator is available. Unmeasured
  results do not update adaptive coding routing.
- Registry schema compatibility testing refuses redirects and credential-
  bearing endpoints; plaintext is confined to local loopback.

**Important:** these are application-layer checks, not a network sandbox.
A browser can navigate from scripted interactions, redirects, frames,
service workers, coordinates or subresources. DNS resolution/rebinding and
pre-network enforcement for the complete browser request lifecycle require a
separate verified egress boundary. Do not treat the scoped anchor/navigation
test as evidence that all outbound requests are prevented. Keep restrictive
network isolation for deployments processing untrusted web content.

The current release is not accepted while full CI, dependency and
supply-chain evidence, platform-specific desktop tests, or other applicable
release gates are incomplete.
