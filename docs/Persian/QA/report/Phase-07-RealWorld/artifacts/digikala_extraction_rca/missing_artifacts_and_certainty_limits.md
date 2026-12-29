# Missing Artifacts and Certainty Limits

Missing in current run artifacts:
1. Runtime raw search DOM/HTML at `snapshot_after_search`
2. Runtime screenshot at `snapshot_after_search`
3. Persisted `snapshot.links` and `snapshot.links_count` before `_pick_best_target_link(...)`
4. Runtime top-N candidate scoring breakdown
5. Runtime search hydration/XHR traces near selection

Certainty impact:
- Confidence remains `Medium` (code path + bad selected URL are proven; source candidate pool completeness is not directly inspectable).
