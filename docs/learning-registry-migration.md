# Learning Artifact Registry Migration Plan

## Current State
- Default backend: filesystem (`LearningArtifactRegistry`).
- Phase 6.1 abstraction: `RegistryBackend` with `filesystem` and `memory_optimistic` modes.
- Canonical artifact integrity remains content-addressed via digest.

## Why Migrate
Move from single-node filesystem behavior to a backend that supports multi-worker coordination and optimistic conflict handling.

## Migration Triggers
- Multiple promotion workers must coordinate concurrently.
- Shared filesystem reliability is insufficient for rollout state guarantees.
- Need stronger transactional semantics for transition sequencing.

## Migration Strategy
1. Keep filesystem backend as baseline and source of truth during dry-run.
2. Stand up optional backend in shadow mode (e.g., Postgres/S3+lock service).
3. Replay promotion events into candidate backend and compare:
   - digest parity
   - state parity
   - transition count parity
4. Enable optimistic conflict checks in production-like workload.
5. Cut over with rollback switch to filesystem mode.

## Integrity Checks
- Digest parity test between backends (`registry_backend_digest_parity` gate).
- Deterministic optimistic conflict behavior (`OptimisticTransitionConflict`).
- Rollout attribution completeness must remain unchanged.

## Rollback Plan
1. Switch config:
   - `learning_artifacts.registry.backend_mode=filesystem`
2. Re-run phase6.1 hardening gate:
   - `python scripts/ci/check_phase6_1_learning_prod_hardening.py --repo-root .`
3. Verify promotion and rollback state continuity from existing artifacts.

## Operational Notes
- No backend switch should change artifact digest computation.
- Transition idempotency and replay safety are non-negotiable.
