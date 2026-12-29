# Selector Coverage Analysis

- Candidate source selector: `document.querySelectorAll('a[href]')` (`scripts/e2e/run_windows_real_world_scenarios.py:824-827`)
- Link pool is broad (all anchors), not product-card-specific.
- `.slice(0, 1200)` cap applies before scoring.
- Bridge only keeps dict items from `snapshot.links` (`run_phase7_scenario2_digikala.py:1056-1058`); no product-card scoping, no visibility/context metadata.
- This supports contamination risk (`F`) but does not prove a narrow selector miss (`B`).
- Historical learning events include both Samsung (`dkp-20519609`) and Redmi (`dkp-17580036`) product URLs, so selector path can capture valid product URLs in some runs.
