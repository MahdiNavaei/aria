# Schema Change Note Template

Date: `YYYY-MM-DD`
Owner: `<team-or-person>`
Affected Subjects: `<topic-value-subjects>`

## Summary
- What changed and why.

## Consumer Rollout
- **Consumer-first rule:** upgrade consumers before producers.
- Deployment order and environments.
- Backward-read verification plan.

## Producer Rollout
- Start producer rollout only after all consumers are confirmed compatible.
- Flag strategy / rollback toggle.

## Verification
- Compatibility check command(s).
- Integration consume test evidence.
- Observability signals checked in production-like environment.

## Rollback Plan
- How to stop producer rollout and revert safely.
