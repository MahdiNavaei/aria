# ARIA QA — Phase 7: Production Simulation & Observability (Runbooks + Recovery Drills + SLO/Alerts) (Enterprise-Strict)

**Goal:** Certify ARIA as **operationally ready** for real users by validating observability, alerting, SLOs, correlation, crash recovery, and backup/restore under realistic production incident simulations.

> ✅ Output of this phase is **“Operational Readiness Certificate”** (SLO/alerts + runbooks + incident drill evidence + backup/restore proof).  
> ❌ If Phase 7 fails, it’s a **No-Go** for production exposure.

---

## 0) Scope & Non-Scope

### In Scope
- Observability completeness:
  - meaningful metrics (RED/USE + domain metrics)
  - trace/log correlation end-to-end (correlation_id, run_id, tenant_id)
  - structured logs with redaction
- Alerting & SLO definition:
  - SLI/SLO, alert thresholds, paging vs ticketing
  - burn-rate alerts (optional)
- Operational runbooks and recovery:
  - kill -9 backend
  - power-loss simulation (hard stop)
  - Redis crash
  - Kafka lag spike
  - restart cluster
- Backup & restore proof:
  - restore DB/critical state
  - restore artifact store pointers
  - verify data integrity checks
- Evidence pack: dashboards, alert rules, runbook links, drill outputs

### Out of Scope (Phase 7)
- High-scale performance envelope (Phase 5)
- Chaos concurrency torture (Phase 4)
- Deep security penetration testing beyond earlier safety envelope (Phase 3)

---

## 1) Hard Rules (STRICT)

1. No vague claims: every operational claim must include evidence (screenshots/exports/configs/logs).
2. Runbooks must be actionable: step-by-step, with commands and expected outputs.
3. Recovery must be tested, not just documented.
4. Alerts must be meaningful: no spammy alerts without clear action.
5. Correlation IDs must be end-to-end and verifiable across:
   - API logs
   - Kafka events
   - worker logs
   - WS events
   - DB rows (where applicable)
6. Backups must be restored in a test environment and validated.
7. All outputs MUST be written under:
   - `D:\Projects\WorkFinder\Docs\Persian\QA\report\`

---

## 2) Required Output Files

Create this folder structure (if missing):

```
Docs/Persian/QA/
  report/
    phase-07-context-understanding.md
    phase-07-observability-standard.md
    phase-07-metrics-inventory.md
    phase-07-logging-and-correlation.md
    phase-07-tracing.md
    phase-07-slo-and-alerts.md
    phase-07-runbooks.md
    phase-07-backup-and-restore.md
    phase-07-incident-drills.md
    phase-07-fixes.md
    phase-07-certificate.md
    phase-07-summary.md
    artifacts/
      phase-07/
        dashboards/
          screenshots/
          exports/
        alerts/
          rules/
          screenshots/
        logs/
          drill-*/ 
        traces/
        configs/
        runbooks/
        backups/
          manifests/
          restore-logs/
        drills/
          kill-9/
          power-loss/
          redis-crash/
          kafka-lag-spike/
          restart-cluster/
        scripts/
        diffs/
```

---

## 3) Phase Preconditions (Mandatory Context Load)

Codex MUST:

1. Read Docs/Persian and all prior QA phase outputs.
2. Identify observability stack:
   - Prometheus metrics endpoint(s)
   - dashboards (Grafana or equivalent)
   - log sink (files/ELK/OTel)
   - tracing (OpenTelemetry/Jaeger/Tempo/etc.) if present
3. Identify service topology:
   - API backend(s)
   - worker(s)
   - Kafka broker(s)
   - Redis
   - DB
   - artifact storage
4. Identify existing runbooks, if any:
   - deployment scripts
   - recovery notes
   - health checks

Then write:
✅ `phase-07-context-understanding.md`

Must include:
- topology diagram
- how to start/stop components
- where metrics/logs/traces are found
- what “ready” means in this repo (health endpoints, etc.)

---

## 4) Observability Standard (What “good” means)

Create:
✅ `phase-07-observability-standard.md`

Must define:
- **RED metrics** (Rate, Errors, Duration) for APIs and key flows
- **USE metrics** (Utilization, Saturation, Errors) for infra: CPU, memory, Kafka lag, Redis ops
- Domain metrics:
  - runs started/completed/failed
  - HITL pending count + time-to-decision
  - tool execution success/failure + duration
  - WS connected clients + reconnect rate
  - DLQ/quarantine rates (if used)
- Logging requirements:
  - structured logs (JSON)
  - mandatory fields: timestamp, level, service, correlation_id, run_id, tenant_id, event_type
  - redaction policy for secrets/PII
- Tracing requirements:
  - trace_id/span_id propagation if present
  - mapping: trace -> run_id/correlation_id

---

## 5) Metrics Inventory & Validation

Create:
✅ `phase-07-metrics-inventory.md`

Codex MUST:
1. Enumerate all metrics exposed by services.
2. Mark each metric as:
   - required / recommended / obsolete
3. Validate cardinality risks:
   - labels must not explode (e.g., run_id as label is usually bad)
4. Validate metrics correctness:
   - monotonic counters
   - histogram buckets for latency
5. Capture evidence:
   - metrics endpoint dumps (sanitized)
   - dashboard screenshots/exports

Store under:
`artifacts/phase-07/dashboards/` and `artifacts/phase-07/configs/`

---

## 6) Logging & Correlation End-to-End Proof

Create:
✅ `phase-07-logging-and-correlation.md`

Codex MUST prove:
- A single run_id/correlation_id can be traced through:
  - API request log entry
  - Kafka produced event envelope
  - worker consumption log
  - WS emit log
  - DB row update (or query) log reference
- Correlation fields are present and consistent.

Evidence pack:
- pick 3 representative runs (respond-only, HITL, tool execution)
- for each, store “correlation bundle”:
  - excerpt logs (redacted)
  - kafka envelope dump
  - ws trace excerpt
  - db snapshot

Store under:
`artifacts/phase-07/logs/` and `artifacts/phase-07/traces/`

---

## 7) Tracing (If Available)

Create:
✅ `phase-07-tracing.md`

If tracing exists:
- validate propagation across services
- create trace screenshots or exports
- map spans to run_id/correlation_id

If tracing does not exist:
- document it clearly
- propose a minimal OTel integration plan (as a recommended follow-up)
- do NOT pretend it exists

---

## 8) SLOs and Alerts (Actionable, Not Spam)

Create:
✅ `phase-07-slo-and-alerts.md`

Codex MUST:
1. Define SLIs and SLOs (suggested baseline):
   - availability of API (health ready)
   - run completion success rate
   - p95 latency budgets for respond-only and HITL resume (from Phase 5)
   - WS delivery success rate
   - Kafka lag recovery time
2. Define alert thresholds:
   - paging alerts (urgent, action required)
   - ticket alerts (non-urgent)
3. Provide alert policy:
   - dedupe windows
   - severity ladder
   - runbook link per alert
4. Provide evidence:
   - alert rule config files
   - screenshots from dashboard with simulated threshold breach (if feasible)

Store under:
`artifacts/phase-07/alerts/`

---

## 9) Runbooks (Mandatory)

Create:
✅ `phase-07-runbooks.md`

Must include runbooks for:
- **Service Health Check**
- **Investigate a stuck run**
- **Kafka lag spike**
- **Redis connectivity issues**
- **WS disconnect storm**
- **MCP tool timeouts**
- **DLQ/quarantine handling**
- **Safe shutdown / restart**
- **Rollback deployment**
- **Backup & restore**

Each runbook must include:
- symptoms
- immediate actions
- diagnostics commands
- expected outputs
- escalation steps
- how to confirm recovery
- links to dashboards/metrics/log queries

Also store any generated runbook files under:
`artifacts/phase-07/runbooks/`

---

## 10) Backup & Restore Strategy — Tested

Create:
✅ `phase-07-backup-and-restore.md`

Codex MUST:
1. Identify what must be backed up:
   - DB (runs/sessions, tenant config)
   - Redis (if durable data is required; often not, but document)
   - artifact store (or pointers + object store)
   - config/secrets (handled separately; do not store secrets in repo)
2. Define backup method:
   - frequency
   - retention
   - encryption at rest
3. Perform a restore drill in a test environment:
   - restore DB snapshot
   - verify integrity: counts, run states, sample run retrieval
   - validate that artifacts are accessible (or pointers resolve)
4. Capture evidence:
   - backup manifest
   - restore logs
   - verification steps output

Store under:
`artifacts/phase-07/backups/`

---

## 11) Incident Drill Suite (Mandatory)

Create:
✅ `phase-07-incident-drills.md`

Codex must run drills and capture evidence:

### Drill A — kill -9 backend
- send SIGKILL to backend during active runs
- expected:
  - clients detect disconnect
  - system recovers on restart
  - runs converge to terminal states or resumable states
  - no data corruption

### Drill B — power-loss simulation (hard stop)
- stop all services abruptly (simulate host crash)
- restart cluster
- expected:
  - idempotency prevents double execution
  - recovery procedure documented
  - no stuck locks beyond TTL
  - DB consistent

### Drill C — Redis crash
- kill Redis during HITL pending and active tool execution
- expected:
  - safe fail or graceful degrade
  - HITL state not silently lost
  - recovery documented

### Drill D — Kafka lag spike
- pause consumers or produce burst to create lag
- expected:
  - lag alerts trigger
  - recovery time within SLO
  - DLQ behavior correct

### Drill E — restart cluster
- rolling restart all services
- expected:
  - minimal downtime
  - health endpoints reflect readiness correctly
  - WS reconnect works
  - no duplicate terminal events

For each drill:
- preconditions
- exact commands used
- observed behavior
- metrics screenshots
- logs/traces evidence
- pass/fail verdict
- postmortem notes and fixes

Store artifacts under:
`artifacts/phase-07/drills/<drill-name>/`

---

## 12) Fix Policy (Mandatory)

If any drill or observability requirement fails:
- create issue IDs P7-001…
- severity classification
- minimal fix
- re-run the affected drill
- document in:
  - ✅ `phase-07-fixes.md`

---

## 13) Final Output: Operational Readiness Certificate

Create:
✅ `phase-07-certificate.md`

Must include:
- Observability standard compliance checklist
- Metrics inventory completeness
- Correlation proof summary (with run bundles)
- SLO/alert policy summary and evidence links
- Backup/restore proof summary
- Incident drill pass matrix
- Final verdict: **READY / CONDITIONALLY READY / NOT READY**
- Signature block:

```
Certified By: Codex (Ops QA Executor)
Reviewed By: <Your Name/Role>
Date:
Commit SHA:
Environment:
```

Create:
✅ `phase-07-summary.md` with key findings and next actions.

---

# R&D Add-ons (Optional but High-Impact)

1. **One-Click “Ops Evidence Pack” Export:** script that bundles last drill logs, dashboards exports, and certificates into a single zip.
2. **Burn-rate Alerts:** implement multi-window SLO alerts (fast burn + slow burn).
3. **Correlation “Trace Explorer” CLI:** given run_id, auto-fetches logs/Kafka/WS/DB evidence into a folder.
4. **Backup Integrity Canary:** periodic restore of a tiny snapshot to validate backups are usable.
5. **Runbook Drift Detector:** CI check that validates runbook steps match current service names/ports.

---

# ✅ Codex Execution Prompt (Copy/Paste)

```text
You are Codex acting as Ops QA Owner for ARIA (repo root: D:\Projects\WorkFinder).
Execute ARIA QA Phase 7 — Production Simulation & Observability and produce complete evidence-backed reports.

ABSOLUTE RULES:
1) No vague language. Every operational claim must have evidence (exports, screenshots, logs, configs).
2) Runbooks must be actionable and tested, not just written.
3) Recovery must be validated with drills; document exact commands and outcomes.
4) Alerts must be meaningful with runbook links; avoid spammy alerts.
5) End-to-end correlation must be provable across API/Kafka/workers/WS/DB.
6) Backup strategy must be tested via restore in a test environment.
7) All outputs MUST be written to: D:\Projects\WorkFinder\Docs\Persian\QA\report\
8) Redact secrets/PII from artifacts.

PHASE 7 GOAL:
Prove production readiness by validating:
- meaningful metrics + dashboards
- alert thresholds + SLO definitions
- end-to-end log correlation
- crash recovery documented and tested
- backup strategy tested (restore proof)
Incident tests:
- kill -9 backend
- power-loss simulation
- Redis crash
- Kafka lag spike
- restart cluster

STEP 0 — CONTEXT LOADING (MANDATORY):
A) Read Docs\Persian reports and prior QA outputs.
B) Identify observability stack (metrics/logs/traces), service topology, and health endpoints.
C) Write phase-07-context-understanding.md with topology diagram and where to find metrics/logs/traces.

OUTPUT STRUCTURE (CREATE IF MISSING):
Docs\Persian\QA\report\
  phase-07-context-understanding.md
  phase-07-observability-standard.md
  phase-07-metrics-inventory.md
  phase-07-logging-and-correlation.md
  phase-07-tracing.md
  phase-07-slo-and-alerts.md
  phase-07-runbooks.md
  phase-07-backup-and-restore.md
  phase-07-incident-drills.md
  phase-07-fixes.md
  phase-07-certificate.md
  phase-07-summary.md
  artifacts\phase-07\{dashboards,alerts,logs,traces,configs,runbooks,backups,drills,scripts,diffs}\

WORKSTREAM A — OBSERVABILITY STANDARD:
- Define RED/USE and domain metrics and logging standards in phase-07-observability-standard.md.

WORKSTREAM B — METRICS INVENTORY:
- Enumerate metrics endpoints, validate cardinality risks, correctness of counters/histograms.
- Capture evidence (metrics dumps, dashboard screenshots/exports).
- Write phase-07-metrics-inventory.md.

WORKSTREAM C — LOGGING & CORRELATION:
- Prove correlation_id/run_id/tenant_id propagate end-to-end:
  API -> Kafka -> Worker -> WS -> DB.
- Create 3 correlation bundles and store evidence.
- Write phase-07-logging-and-correlation.md.

WORKSTREAM D — TRACING:
- If tracing exists, validate propagation and provide exports/screenshots.
- If not, document absence and propose minimal OTel plan.
- Write phase-07-tracing.md.

WORKSTREAM E — SLOs & ALERTS:
- Define SLIs/SLOs and alert thresholds (paging vs ticket).
- Ensure each alert has a runbook link.
- Capture rule configs and evidence.
- Write phase-07-slo-and-alerts.md.

WORKSTREAM F — RUNBOOKS:
- Write actionable runbooks for common incidents and confirm steps are valid.
- Write phase-07-runbooks.md and store supporting artifacts.

WORKSTREAM G — BACKUP & RESTORE:
- Define backup scope and method.
- Perform restore drill in test environment and validate integrity.
- Capture manifest + restore logs.
- Write phase-07-backup-and-restore.md.

WORKSTREAM H — INCIDENT DRILLS:
Run and document:
1) kill -9 backend during active runs
2) power-loss simulation (stop all services abruptly) then restart cluster
3) Redis crash during HITL pending and tool execution
4) Kafka lag spike (pause consumers or burst produce) and recovery
5) restart cluster (rolling restart)
For each drill:
- commands used, observed behavior, metrics/screenshots, logs/traces, pass/fail verdict.
Store artifacts under artifacts/phase-07/drills/<drill-name>/.
Write phase-07-incident-drills.md.

FIX POLICY:
- Any BLOCKER/HIGH must be fixed and the drill re-run.
- Document fixes in phase-07-fixes.md with evidence and files changed.

CERTIFICATION:
- Create phase-07-certificate.md with checklists, evidence links, drill pass matrix, and final verdict READY/CONDITIONALLY READY/NOT READY.
- Create phase-07-summary.md with key findings and next steps.

DELIVERABLE COMPLETENESS CHECK:
Before finishing, verify all required files exist and contain evidence links. If missing, generate them.
```

