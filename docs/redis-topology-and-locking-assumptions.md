# Redis Topology and Locking Assumptions (Phase 1 / Path A)

## Topology Declaration
- V1 runtime topology is **single primary Redis** (`redis:7.2-alpine` in `docker-compose.yml`).
- Sentinel/Cluster/Redlock are **not** part of Phase 1.
- Availability risk from primary restart/failover is accepted for V1 with compensating correctness controls.

## Correctness Strategy (Path A)
- Tokenized leases: `SET ... NX PX` with owner + token payload.
- Safe renew/release: Lua scripts renew/release only when lease token matches.
- Fencing: each successful lease acquire gets a monotonic fencing token (`INCR` counter family).
- Transition CAS: HITL terminal writes enforce expected-state checks, version increments, transition-id dedupe, and stale-fencing rejection.
- Terminal-once invariant: duplicate retries are converted to deterministic skipped reasons.

## Known Risk and Mitigation
- Risk: single-primary failover may lose volatile lock state replication.
- Mitigation:
  - transition-level fencing check rejects stale owners.
  - CAS + version + transition dedupe prevent duplicate terminal writes.
  - HITL timeout worker emits terminal event only when `changed=true`.

## Renewal and Backoff Rules
- Lease renew only near expiry window.
- Lock acquire is bounded retry with exponential backoff + jitter.
- Renew/release are fail-closed when token mismatch occurs.

## Recovery Sweep Rules
- Bounded sweep (configurable limit) validates pending indexes against HITL state.
- Invalid/non-pending entries are removed (quarantined count tracked).
- No unbounded SCAN loops in critical lock/transition Lua paths.

## Failover Drill Pass Criteria
- Under concurrency/restart-like drills:
  - exactly one terminal transition (`applied==1`) per HITL item.
  - remaining attempts are deterministic `skipped`.
  - final state remains terminal and stable.
