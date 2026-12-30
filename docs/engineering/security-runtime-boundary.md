# Runtime security boundary and limitations

ARIA keeps the policy wall, human confirmation, and effect ledger distinct
from model output. In this release-preparation branch:

- Direct browser navigation and an observable anchor's destination are checked
  before the browser action. A user-goal scope narrows the configured allowlist;
  global and persisted denies prevail. Ambiguous numeric/credential-bearing
  destinations and non-HTTP(S) URLs fail closed. Runtime results are also
  checked after the action.
- Authenticated task-scoped browser contexts block service workers and install
  context-level request interception before creating the first page. Each
  HTTP(S) navigation, redirect, frame and subresource request is checked by
  the existing SSRF guard; private, local, metadata, malformed and non-HTTP(S)
  destinations are aborted. WebSocket routes are intercepted and closed
  without an upstream connection. If Playwright cannot install either guard,
  scoped context creation fails closed. These checks apply only to authenticated
  task scopes; the unscoped local CLI browser keeps its existing behavior.
- A click is invoked once. If its result is uncertain, the task is blocked
  for manual verification, not retried. The same effect key retains its
  reservation for the configured ledger lifetime and cannot be automatically
  repeated during that time. This does not claim global exactly-once behavior
  across different tasks, expired reservations, or third-party systems.
- Authenticated API task runs now use task-local Hand, Eye, browser screenshot
  storage and UIRef services. Screenshot streams select only the active task's
  own browser source; a missing/closed scope emits no frame and never falls
  back to the process-global CLI Eye. Each task closes its browser resources
  and revokes source visibility when execution ends or is cancelled. UIRef
  memory has a distinct authenticated-principal namespace. This separates
  browser cookies, local storage, pages and screenshots in a worker; it is not
  evidence of OS, physical desktop, shared filesystem, external MCP, DNS or
  multi-worker runtime isolation. Scoped API Hand initializes only browser
  and deterministic ML adapters; built-in desktop/IDE adapters and physical
  desktop capture are unavailable in these scopes, even if configured for CLI.
  This prevents accidental shared-host access and allows headless browser tasks
  without initializing desktop libraries. Local CLI retains its configured
  adapters. External MCP bootstrap, shared hardware and external services still
  require dedicated per-user execution environments before multi-tenant use.
- Authenticated domain-review approvals now bind the decision to the exact
  persisted request ID and canonical destination, not a response-supplied
  replacement domain. HTTP and WebSocket entry points pass their authenticated
  principal, and the task owner is checked before a domain decision changes
  policy. Worker-side reads use the active task principal. Runtime domain
  overrides are stored in opaque per-principal directories; legacy global
  allow decisions are not inherited by authenticated users. Existing global
  blocks remain restrictive. The local unscoped CLI retains legacy policy.
  This is application-level isolation, not a cross-worker transaction or
  physical filesystem security boundary; per-principal JSON state must be
  protected by deployment permissions. Authenticated runtime grants match the
  exact reviewed canonical host, including any `www` label. Older principal
  grants (schema 1) cannot establish that host and require a new review; blocks
  are retained. The static server allowlist, legacy CLI and conservative block
  rules retain their configured matching. Authenticated web pre-action checks
  run even without caller metadata flags; Brain and Hand share the canonical
  runtime destination check rather than accepting a goal-derived override.
  Missing observed destinations and inactive scopes fail closed. These checks
  are not pre-DNS network isolation; the proxy lease remains opt-in and not
  wired into the production browser adapter.
- Authenticated web click/fill/select/upload and autonomous browser-agent
  dispatch cannot use goal-derived domains, automation flags, or unverified
  approval metadata to satisfy the side-effect gate, including direct Hand
  calls. They remain unavailable pending verified action-bound approvals
  and controlled browser delegation. Scoped network preflight uses only
  server-configured network rules, preserves exact `www` labels, rejects
  malformed/local destinations and denies absent or disabled web network
  policy. Named MCP endpoints are not browser-domain grants. Legacy local
  CLI policy is unchanged. This is a preflight, not transport isolation.
- Owned HITL requests validate the persisted principal, use a unique server
  request generation, and publish only after persistence. HTTP/WebSocket
  response fields cannot supply the trusted step/capability identity; request
  polling and timeout CAS reject stale generations, and expiry cannot move a
  still-live request. Generic owned responses and automation flags do not mint
  phase-2 authorization. The complete one-time action/parameter/destination
  grant is now available as an opt-in primitive but remains unwired to actual
  dispatch. It binds a live owner/session, exact step and capability, observed
  canonical URL and deterministic JSON-parameter digest, and the backend burns
  the explicit, unexpired owned approval atomically. Upload and autonomous
  delegation are deliberately unsupported; authenticated browser transport
  isolation and full guarded browser integration are still pending.
- The actual Hand, HandExecutor and BrowserAdapter entry points now enforce
  live task-instance/session ownership before initialization, cache lookup or
  browser dispatch. Retained adapters cannot expose another task's page or URL.
  Shared execution idempotency is namespaced by authenticated principal,
  session, step, capability, normalized parameters and caller key, with the
  effect tenant derived from the authenticated principal instead of metadata.
  Scoped write retries and legacy confirmation signals remain disabled.
  Direct and nested browser click/fill/select/upload/agent calls, and batch
  vision/Skyvern form filling, fail closed before observations, browser events
  or external model calls. Scoped browser reads check the observed destination
  before and after execution, discarding extracted content on a denied or
  unverified post-action destination. This is not an implemented approval-to-
  dispatch flow: exact DOM target binding, one-use reviewed execution and
  transport isolation are still required.
- An opt-in preparation primitive now resolves one unique, visible, editable
  exact-label text/search input or textarea, retains its actual element and
  document handles and binds the live page URL, target-state digest and exact
  proposed value to a challenge. It rejects ambiguous, hidden, readonly,
  detached, known sensitive or cross-origin form targets. Revalidation checks
  the same node/document, current form attributes/value and current destination
  authorization; navigation or same-label replacement cannot reuse the review.
  The private value preview is kept in the scoped object, not the generic HITL
  payload. The non-consuming readiness check is advisory only; invalid or
  non-finite expiry values fail closed, and only the persisted atomic consume
  may grant one dispatch. This preparation is not yet a user-visible review or
  executed fill. Real intercepted Chromium tests exercise target identity and
  approval readiness, and verify generic dispatch still cannot mutate the DOM.
- Exact text-field reviews can now expose an immutable private value preview
  through an authenticated, owner- and request-bound, no-store HTTP endpoint.
  The value and ephemeral preview token never enter the general HITL event or
  persisted response. A typed approval requires the owner-only token for that
  exact live pending request, with server-verified acknowledgement enforced
  again by readiness and the Redis/InMemory consumption CAS. If the task
  runs in another worker, has ended, or its pending review changed, the
  endpoint fails closed rather than widening access. The HITL center renders
  the preview only for the current authenticated principal, requires explicit
  approval and never retries a stale decision against another request ID.
  No browser form mutation or submission is enabled by this preview; approval-
  to-dispatch integration and independent network isolation are still pending.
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
Authenticated task-scoped contexts block service workers and route browser
HTTP(S) requests before forwarding; WebSocket routes are closed. Unscoped
local CLI browsers and other adapters do not receive this task-scope routing.
Playwright routing cannot itself bind the browser's resolver to the checked
address or prevent DNS rebinding, operating-system egress, or traffic from
other processes. A separate verified network egress boundary is still required
for complete enforcement. Do not treat the scoped request-route tests as proof
that all outbound traffic is prevented. Keep restrictive network isolation
for deployments processing untrusted web content.

The current release is not accepted while full CI, dependency and
supply-chain evidence, platform-specific desktop tests, or other applicable
release gates are incomplete.

## Historical benchmarking and release evidence

The June 2026 read-only benchmark compiler requires original local benchmark
artifacts, screenshots, and model-store inventory. A normal clean checkout
does not contain those inputs. The compiler must fail if they are missing;
unit checks only exercise synthetic transformations, never create substitute
historical measurements. Independent release evidence must use actual current
model/runtime runs. OpenSSF vendor scorecard data and production signing
remain independently required gates when not available.

### Worker-local reviewed field lifetime

Exactly one issued text-fill target is retained by its owning live task.
Replacing or closing it revokes only its own challenge/preview, disposes
the retained DOM and document handles and drops the private value reference.
The authenticated preview route also checks the worker's current binding
against the durable pending request, so a superseded request cannot reveal
its former preview or yield a valid token. Cross-worker or ended-scope
reviews fail closed. The typed retrieval helper is readiness only:
it neither consumes approval nor executes a browser side effect.

### Explicit leased Chromium transport (opt-in)

A trusted worker may construct a BrowserAdapter with its active
TaskScopedProxyLease. Both Chromium launch and the browser context use
that lease's private proxy settings. No model parameters or generic
metadata can select the lease; default API tasks remain unchanged.
Leased mode chooses only the bundled Chromium path and never tries a
system browser or an unproxied fallback. Its request route rejects
non-HTTPS URLs, non-default HTTPS ports and hosts outside the exact
lease allowlist, and WebSockets and service workers remain blocked.
Revoked leases deny new contexts, retained adapter operations and
requests on existing pages. The CONNECT proxy independently validates
resolved public destinations and tunnels only authorized hosts.

The test uses actual Chromium, an injected resolver/connector to a
loopback TLS fixture and a single fixture certificate public-key pin.
No application traffic leaves the machine. This proves the configured
browser path, not operating-system egress isolation or arbitrary site
safety. Do not enable external writes based on this evidence alone.

### Scoped risk and trust policy

Authenticated tasks obtain their own risk detector, safety gate and
trust-envelope instance from the live worker scope. Retained safety/risk
objects cannot assess or record another task's actions. The scoped burst
history stores no supplied context; authenticated principal and session,
not metadata, identify rate-limit checks. Scoped risk confirmation
cannot be auto-satisfied by preferences, automation or generic approval
flags, and goal-derived host hints cannot override domain policy.
TrustGate checks dry-run before any confirmation and does not accept a
generic scoped HITL flag for an action requiring confirmation. This is
additional fail-closed preparation for a typed reviewed dispatch, not
an enabled write path. Other consumers retaining process-global service
instances and external tool boundaries still need independent review.

### Typed scoped fill readiness (advisory only)

The worker obtains a non-serializable ReviewedFillReadiness from its own
authoritative state store and current retained prepared target. The exact
request, owner, session, step, capability, adapter, document, DOM element,
value, destination and live opt-in CONNECT lease are revalidated on each
check. A caller-provided dictionary is never a proof. A leased browser
with an approved challenge is still not authorized to mutate its page:
generic Hand/BrowserAdapter writes remain blocked.

Independent advisory matrix, trust and safety checks accept only the
typed proof. Current page prompt-injection signals, trust dry-run and
category blocks, domain rejection, elevated risk, rate limits and captcha
still fail independently. Safety assesses the private proposed value and
actual page source locally, returning no raw input; it does not consume
rate allowance or action approval. Final execution must independently
account for rate/effects and consume the exact durable grant just before
a single retained-element action. No external write/OS isolation claim.

### Default-off exact reviewed text-fill experiment

The internal HandExecutor experiment has no planner, HTTP, WebSocket or
generic Hand route. It additionally requires the explicit default-off
FEATURE_REVIEWED_FILL_INTERNAL_EXPERIMENT flag and a live injected
test-transport lease. The fixture connector maps an approved synthetic
host only to a local TLS server; injected transport is not proof of OS
egress containment and must not be used to claim production safety.

The trusted readiness proof meets only the exact human-confirmation
requirement. Independent server owner permission and captured restrictive
preferences, actual-destination firewall and sandbox allowlists, local
trust and matrix, current captcha/risk and rate budget remain vetoes.
External tool or remote delegation is refused. The dispatcher reserves
a conservative irreversible effect ledger record with opaque identifiers,
accounts for rate, rechecks guards, and atomically burns the exact durable
approval before a single retained ElementHandle.fill. A subsequent DOM
or security drift aborts with the approval consumed. An attempted but
unverified action is not retried and the ledger reservation is retained.
Success means only that the exact field value was observed on the same
node/document/URL, not that any external transaction succeeded. No raw
value, review token or source is in the result or ledger; learning is
ineligible. Generic browser writes remain closed even after approval.

### Teacher/Judge: truthful advisory sources and scoped learning

Legacy offline Teacher now transmits only a structural capability/outcome
summary to an explicitly configured external model: no task goal, raw
errors, tool parameter values, or trace content. Mock, unavailable,
invalid-response and external-structural provenance is explicit in the
feedback contract; provider errors never masquerade as real inference.
External structural approval alone cannot promote a learning artifact.
Authenticated task scopes cannot read or mutate the legacy process-wide
learning store or use a retained other-scope Teacher analyzer; exact
owned trace analysis is allowed only within the live worker scope.

The admin-only Teacher batch endpoint now analyzes exactly the selected
trace IDs, not unrelated recent traces. Human review records the actual
authenticated administrator, trace and feedback identity, and a durable
local audit file, without claiming or applying promotion or action
authorization. Runtime Teacher/Judge independent validation remains
separate. Real model quality and on/off ablation require a genuine model
run; synthetic integration tests do not establish benchmark superiority.

### Private Brain review/resume coordinator and atomic quota

The server-only `run_reviewed_fill_experiment` in
`aria.core.brain.reviewed_fill` coordinates preparation, actual owner HITL,
and dispatch through the dedicated Hand path in one active worker. It
requires the existing live injected fixture lease and default-off flag.
It does not run the generic planning graph, create a browser, recover a
checkpoint, or register an HTTP/WS route. Private field/value remain in
the retained worker target and owner-only preview, never AgentState.
The coordinator rejects an existing pending review, concurrent invocation,
missing owner, or wrong transport. Only the exact returned owner decision
and current retained target may reach typed readiness. On rejection,
timeout, cancellation or completion, the target and preview are revoked;
a cancelled worker resolves only its exact still-pending record.
Scoped review responses discard unneeded free-form content before
persistence and event emission.

Shared rate quota uses one Redis server-time Lua check-and-reserve
operation against the existing fixed-window cache key; the in-memory
fixture uses an atomic lock for the same contract. No split shared
read/modify/write or retry of an ambiguous reservation is allowed.
The last available slot is usable; subsequent reservations are denied.
Generic safety checks honor the reservation result, and the reviewed
dispatcher reserves quota after final advisory checks and before exact
approval consumption. Rate reservations may be conservatively spent
if later approval/DOM checks fail. The process-local fallback is not a
distributed guarantee; strict-mode quota checks reject fallback stores.
Production still requires the configured strict infrastructure and
security gates.

These remain synthetic review/dispatch and concurrency tests. They do
not establish arbitrary live-web execution, OS egress isolation, model
quality, or a released production capability.

### Real local advisory evaluation is opt-in; synthetic approval is not runtime authority

The Brain previously initialized a synthetic accepting Judge (fixed score)
and reported an improved outcome without inference. Actual runtime no longer
constructs that mini-pipeline. Unconfigured, unavailable, invalid, exhausted
or killed advisory evaluation is explicitly `not_evaluated`, with no
fabricated critique/verdict identity and no learning admission.

An operator may enable the bounded local advisory path using
`ARIA_TJ_LOCAL_ADVISORY_ENABLED=1`, `ARIA_TJ_LOCAL_MODEL` (an installed
local Ollama model tag), and optional `ARIA_TJ_LOCAL_PORT` (default 11434).
The connector requests only numeric 127.0.0.1 via HTTP, ignores proxy
environment settings, follows no redirects, pulls no models, and has no
external endpoint fallback. The operator must independently ensure the
Ollama instance and model weights are local/offline. A returned cloud
service cannot be ruled out by loopback alone. An exact model tag must
match the response; a tag is not an immutable weights digest.

Teacher and Judge each receive a separate structured role prompt and only
a bounded structural capability/trigger/risk/failure/confidence case;
Judge additionally receives the constrained Teacher advice. No task goal,
raw error, action parameters, page source, identity or free-form notes are
sent. Strict enum/boolean/number schema, actual response token counts,
time/size limits and conservative per-run role reservations are enforced.
Teacher/Judge evidence records actual returned model tag, tokens, duration,
and the structured opinion. A successful response is advisory only,
not Brain/Hand consumption, human authorization, learning promotion or
observed improvement. Existing synthetic test harness remains for explicit
contract tests only. External Judge parsing now rejects string booleans,
nonfinite/duplicate/extra fields, wrappers, and malformed outcomes; cache
entries bind exact case and identity, including tenant.

Loopback HTTP fixture tests are transport/schema/control-flow evidence,
not genuine model inference. Paired off/trigger/always-on evaluation on
the target model and hardware remains required for quality claims.
