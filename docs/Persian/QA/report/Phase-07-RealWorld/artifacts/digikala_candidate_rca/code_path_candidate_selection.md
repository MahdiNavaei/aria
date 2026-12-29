# Code Path Candidate Selection (Digikala Scenario-02)

- Query derivation in bridge: `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1002-1005` via `BrowserAdapter._derive_query_from_instruction` (`d:\Projects\WorkFinder\src\aria\adapters\browser\adapter.py:1707-1716`)
- Search execution: `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1008-1019` via `d:\Projects\WorkFinder\src\aria\adapters\browser\adapter.py:2010-2028`, `d:\Projects\WorkFinder\src\aria\adapters\browser\adapter.py:2134-2185`
- Search snapshot capture (`snapshot.links` source): `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1027-1037` via `d:\Projects\WorkFinder\scripts\e2e\run_windows_real_world_scenarios.py:812-856`
- Candidate selection call: `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1055-1067` -> `_pick_best_target_link` (`d:\Projects\WorkFinder\scripts\e2e\run_windows_real_world_scenarios.py:876-915`)
- Selected URL persisted only as `bridge_meta.candidate_url`: `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1260-1264`
- Hard fail if no rows: `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1268`

## Forensic observability gap
Raw `snapshot.links` list and per-candidate scores are not persisted, so exact current-run candidate set and ranking order cannot be reconstructed post-hoc.
