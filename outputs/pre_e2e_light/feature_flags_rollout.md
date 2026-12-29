# Feature Flags Rollout

## What Was Added
- `src/aria/core/teacher_judge/policy_flags.py`
  - `PolicyPatchFeatureFlag`
  - `PolicyPatchFlagRegistry`
  - `PatchScopeType` and `PatchFlagContext`
  - Deterministic rollout buckets and scope matching
  - Rollback plumbing (disable + emit rollback event)

## Rollout Model
- Fields: `feature_flag_id`, `patch_id`, `enabled`, `rollout_percent`, `scope`, `scope_value`, `created_at`, `metadata`
- Allowed rollout percents: `0`, `5`, `25`, `100`
- Topic for rollout/rollback events: `aria.learning.rollout_events`

## Activation Gate
- `is_patch_enabled(patch_id, context)` is deterministic and scope-aware.

## How To Run Tests
```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest -q tests/unit/teacher_judge/test_policy_flags.py
```
