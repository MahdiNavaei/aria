# Snapshot Strategy Limitations

- Snapshot is structured JS-evaluated capture (`url/title/text/links/actions/inputs`), not persisted raw runtime HTML.
- `links` capped at `1200` (`scripts/e2e/run_windows_real_world_scenarios.py:825`).
- Raw `snapshot.links` and `links_count` are not persisted in bridge artifacts.
- No screenshot/DOM hash persisted at `snapshot_after_search`.
- No readiness-gated recapture after `extract_snapshot_rows == 0` before candidate scoring.
- Therefore post-hoc certainty about candidate completeness is limited.
