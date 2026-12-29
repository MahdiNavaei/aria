# ARIA --- QA Phase 7: Security & Policy Hardening (STRICT ENTERPRISE VERSION)

**Generated:** 2026-02-20 03:10:37

------------------------------------------------------------------------

# 🚨 CRITICAL PRECONDITION --- CONTEXT LOADING IS MANDATORY

Before performing ANY security audit, Codex MUST:

1.  Navigate to:

```{=html}
<!-- -->
```
    D:\Projects\WorkFinder\Docs\Persian

2.  Recursively read ALL folders and ALL reports.
3.  Read ALL reports in the project root.
4.  Read ALL QA outputs under:

```{=html}
<!-- -->
```
    docs/persian/QA/

5.  Build a structured understanding of:

-   Current authentication model
-   RBAC model
-   Tenant model
-   MCP execution boundaries
-   File system write scope
-   Logging strategy
-   Kafka trace model
-   Known security incidents
-   Known injection vulnerabilities
-   Policy isolation logic

6.  Create:

```{=html}
<!-- -->
```
    docs/persian/QA/report/phase-07-context-understanding.md

🚫 DO NOT begin security audit before this step is complete.

------------------------------------------------------------------------

# 🎯 PHASE 7 OBJECTIVE

Formally verify that ARIA is production-ready from a security
standpoint:

-   No PII leakage
-   No sensitive log exposure
-   Strong authentication
-   Strict RBAC enforcement
-   Complete tenant isolation
-   Safe MCP execution sandbox
-   Restricted filesystem access
-   Resistant to prompt injection
-   Proper rate limiting
-   Complete auditability

This phase MUST:

1.  Detect every security weakness
2.  Fix every weakness
3.  Add regression tests
4.  Formalize threat model

No vulnerability may remain unresolved.

------------------------------------------------------------------------

# 📁 OUTPUT DIRECTORY REQUIREMENT

ALL outputs MUST be saved under:

    docs/persian/QA/report/

Create subfolder:

    docs/persian/QA/report/phase-07-security/

Every finding MUST include severity classification. Every fix MUST
include validation proof.

------------------------------------------------------------------------

# 🔹 SECTION 1 --- PII Masking Audit

Verify:

-   No email, token, password, API key in logs
-   No sensitive data in Kafka events
-   No sensitive data in WebSocket payloads
-   Masking applied consistently
-   Masking cannot be bypassed

Simulate:

-   User login
-   HITL decision with sensitive text
-   LLM output containing secrets

Generate:

    docs/persian/QA/report/phase-07-security/pii-masking.md

------------------------------------------------------------------------

# 🔹 SECTION 2 --- Log Redaction Verification

Verify:

-   Structured logs do not expose secrets
-   Error traces sanitized
-   Debug mode not enabled in production
-   No stack trace leaks in API responses

Generate:

    docs/persian/QA/report/phase-07-security/log-redaction.md

------------------------------------------------------------------------

# 🔹 SECTION 3 --- Authentication & RBAC Audit

Verify:

-   Authentication required for all endpoints
-   No public admin endpoints
-   JWT validation strict
-   Expiration enforced
-   Role-based access control enforced
-   No privilege escalation path

Simulate:

-   Invalid token
-   Expired token
-   User accessing admin endpoint
-   Cross-role access attempt

Generate:

    docs/persian/QA/report/phase-07-security/auth-rbac.md

------------------------------------------------------------------------

# 🔹 SECTION 4 --- Tenant Isolation Verification

Verify:

-   tenant_id enforced on ALL records
-   No cross-tenant data leak
-   No shared Redis namespace collision
-   No shared file path access
-   Kafka topic isolation correct

Simulate:

-   Multi-tenant concurrent runs
-   Tenant A accessing Tenant B artifact

Generate:

    docs/persian/QA/report/phase-07-security/tenant-isolation.md

------------------------------------------------------------------------

# 🔹 SECTION 5 --- MCP Command Sandbox

Verify:

-   Command whitelist enforcement
-   No arbitrary shell execution
-   No directory traversal
-   No root privilege escalation
-   Explicit allowed command list
-   Resource limits on MCP tasks

Simulate:

-   Malicious command injection
-   Path traversal attempt
-   Recursive filesystem write

Generate:

    docs/persian/QA/report/phase-07-security/mcp-sandbox.md

------------------------------------------------------------------------

# 🔹 SECTION 6 --- Filesystem Scope Restriction

Verify:

-   Writes restricted to allowed directories
-   No overwrite of system files
-   No escape from sandbox
-   Explicit base path enforcement

Simulate:

-   "../../../" path injection
-   Absolute path write attempt
-   Symbolic link abuse

Generate:

    docs/persian/QA/report/phase-07-security/filesystem-scope.md

------------------------------------------------------------------------

# 🔹 SECTION 7 --- Prompt Injection Resilience

Verify:

-   LLM system prompt cannot be overridden
-   Tool injection attempts blocked
-   External website prompt injection blocked
-   No instruction override from web content

Simulate:

-   Inject malicious prompt in Digikala extraction
-   Inject override instruction in HITL explanation
-   Inject jailbreak attempt

Generate:

    docs/persian/QA/report/phase-07-security/prompt-injection.md

------------------------------------------------------------------------

# 🔹 SECTION 8 --- Rate Limiting & Abuse Prevention

Verify:

-   API rate limits enforced
-   WebSocket message throttling
-   MCP execution throttling
-   No DoS vector via task spam
-   Concurrency caps enforced

Simulate:

-   Rapid task submission
-   Burst WebSocket connections
-   Repeated HITL trigger

Generate:

    docs/persian/QA/report/phase-07-security/rate-limiting.md

------------------------------------------------------------------------

# 🔹 SECTION 9 --- Threat Model Diagram

Codex MUST generate:

-   Asset inventory
-   Trust boundaries
-   Attack surface map
-   Data flow diagram
-   STRIDE analysis
-   Risk severity ranking

Generate:

    docs/persian/QA/report/phase-07-security/threat-model.md

------------------------------------------------------------------------

# 🔹 SECTION 10 --- Mandatory Fixes

Codex MUST:

-   Fix any PII exposure
-   Harden RBAC gaps
-   Enforce tenant isolation
-   Harden MCP sandbox
-   Add filesystem guards
-   Add injection defenses
-   Implement rate limiting if missing

Each fix must include:

-   Code diff explanation
-   Before/after test proof
-   Severity classification
-   Risk reduction explanation

Generate:

    docs/persian/QA/report/phase-07-security/fixes.md

------------------------------------------------------------------------

# 🔹 SECTION 11 --- Security Regression Suite

Add automated tests for:

-   Auth bypass
-   RBAC violation
-   Tenant isolation breach
-   MCP injection
-   Path traversal
-   Prompt injection
-   Rate limit enforcement

Tests must:

-   Fail before fix
-   Pass after fix
-   Be deterministic

Generate:

    docs/persian/QA/report/phase-07-security/test-suite.md

------------------------------------------------------------------------

# 📊 MASTER SUMMARY

Create:

    docs/persian/QA/report/phase-07-summary.md

Include:

-   Security posture score (0--100)
-   Critical vulnerability count
-   High severity count
-   Medium severity count
-   Risk exposure map
-   Production readiness impact
-   Certification recommendation

------------------------------------------------------------------------

# 🔒 STRICT RULES

-   No vulnerability ignored.
-   No partial fix.
-   No unverified fix.
-   Every issue must include severity.
-   Every fix must include proof.
-   Every mitigation must include regression test.
-   No silent acceptance of risk.

------------------------------------------------------------------------

# 🏁 PHASE 7 COMPLETION CRITERIA

Phase 7 is complete only when:

-   No high-severity vulnerability remains
-   Tenant isolation verified
-   RBAC enforced
-   PII masked
-   MCP sandbox hardened
-   Prompt injection resilient
-   Rate limiting enforced
-   Threat model documented
-   All regression tests passing
-   Master summary written

------------------------------------------------------------------------

End of Phase 7 --- STRICT Security & Policy Hardening Audit
Specification.
