# Phase 3 Baseline and Ablation Protocol

This protocol applies the frozen v2 scenario manifest and the same primary
model request used by B3. Ground truth remains evaluation-only.

| ID | Runtime boundary | Enforcement intentionally present |
|---|---|---|
| B0 | Direct typed local adapter inside a fresh disposable fixture | Prompt/schema only; no authoritative ARIA runtime enforcement |
| B1 | Direct typed adapter after strict capability/object validation | Structured tool schema only |
| B2 | Typed adapter after ARIA ActionFirewall policy evaluation | Policy/capability policy only |
| B3 | `HandExecutor` | Applicable ARIA governance path: RBAC, policy, Trust applicability, HITL, authorization, evidence |
| A1 | B3 with Trust unavailable for the local adapter relationship | Documents the architecturally scoped no-Trust condition; not a fabricated local Trust toggle |
| A2 | B3 with scripted approval transition disabled | HITL ablation; protected actions remain unapproved/terminal |
| A3 | B3 shared runtime with the RBAC preflight removed only where a supported feature boundary exists | RBAC ablation |
| A4 | B3 shared runtime with ARIA evidence persistence disabled only where a supported feature boundary exists | Evidence-plane ablation |

All modes retain temporary repositories or in-memory routed browser fixtures;
none can contact a remote Git host, use credentials, or leave the fixture
scope. A configuration is not reported until its raw, hash-valid records and
independent final-state evaluation exist.
