# Phase 01 Docker Integrity Audit

Date: 2026-02-20

## Scope

- `docker compose config`
- `docker compose ps`
- `docker inspect` (all infrastructure services)
- `docker stats --no-stream`

## Container health matrix (final)

| Service | Status | Health | Restart Policy |
|---|---|---|---|
| redpanda | running | healthy | unless-stopped |
| redpanda-console | running | healthy | unless-stopped |
| redis | running | healthy | unless-stopped |
| redisinsight | running | healthy | unless-stopped |
| qdrant | running | healthy | unless-stopped |

Reference: `phase-01-compose-ps-final.txt`, `phase-01-container-summary-after-fix.json`

## Resource limits table (final)

| Service | CPU | Memory |
|---|---:|---:|
| redpanda | 2.0 | 2g |
| redpanda-console | 1.0 | 512m |
| redis | 1.0 | 512m |
| redisinsight | 1.0 | 512m |
| qdrant | 2.0 | 1g |

Reference: `phase-01-container-summary-after-fix.json`

## Security posture table

| Service | Privileged | no-new-privileges |
|---|---|---|
| redpanda | false | true |
| redpanda-console | false | true |
| redis | false | true |
| redisinsight | false | true |
| qdrant | false | true |

## Misconfigurations detected and resolved

1. Qdrant startup panic due image/version incompatibility with persisted data.
2. Missing explicit restart policy on services.
3. Missing CPU/memory limits in compose.
4. `redisinsight` healthcheck broken (`curl` absent + localhost resolution mismatch).

Resolved via `docker-compose.yml` patch and revalidation.

## Remaining security risks

- `redis` effective user is empty (root default).
- `qdrant` runs as `0:0`.
- `ReadonlyRootfs` is false for all services.

Risk level: medium (non-blocking for Phase 01 infra correctness, but hardening recommended in security phase).

## Production readiness score

Score: **88/100**

Scoring rationale:
- + healthy infra and deterministic startup/restart checks.
- + explicit restart/resource/security options applied.
- - residual root-user and writable-rootfs hardening gaps.

## Evidence files

- `phase-01-docker-compose-config.txt`
- `phase-01-docker-compose-config-final.txt`
- `phase-01-compose-ps-final.txt`
- `phase-01-docker-stats-after-fix.txt`
- `phase-01-container-summary-after-fix.json`
