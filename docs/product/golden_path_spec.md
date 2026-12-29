# Golden Path Spec (Phase 9)

## Goal
First-time user reaches value in <= 5 minutes:
`create run -> execute -> report -> tweak -> re-run -> share`.

## Journey Identity
- `golden_path_journey_id` is generated at client/session start.
- Journey id is propagated to:
  - task creation payload
  - task state
  - share link metadata
  - telemetry events

## Steps and Invariants
1. Create Run
- API: `POST /api/tasks/`
- Invariants:
  - `task_id` exists
  - `session_id` exists
  - `golden_path_journey_id` persisted
  - initial state is `created|running|quarantined`

2. Execute
- API: `GET /api/tasks/{task_id}` polling or event stream
- Invariants:
  - status transitions are monotonic
  - no terminal-state regressions

3. Report Ready
- API: `GET /api/tasks/{task_id}` and `GET /api/tasks/{task_id}/share`
- Invariants:
  - report-ready status is observable
  - share link can be minted for task id

4. Tweak and Re-run
- API: `POST /api/tasks/` with previous goal/domain + changes
- Invariants:
  - new run id created
  - journey id retained or linked as parent

5. Share
- API: `GET /api/tasks/{task_id}/share`
- Invariants:
  - deterministic share token generated
  - report link is stable for the same run

## Failure Modes and User Recovery
- Tool failure:
  - user sees retriable message and retry path
  - run state remains consistent
- Permission denied/partial grant:
  - state is `limited` with explicit missing scopes
  - user receives reauth CTA
- Integration disconnect:
  - state transitions to `expired|revoked`
  - reconnect guidance provided

## Time-To-Value Definition
- Start: first landing event (`golden_path_started`)
- End: shareable report visible (`golden_path_share_ready`)
- Target: p95 <= 300 seconds
