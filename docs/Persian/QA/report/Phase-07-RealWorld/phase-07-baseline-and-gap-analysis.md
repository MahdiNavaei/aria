# Phase 07 Baseline & Gap Analysis

## Existing baseline reused for comparison
- `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/scenario-01-indeed/runtime/scenario1_manifest.json`
- `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/scenario-01-indeed/verify_scenario1_result.json`

## Reproduced gaps in current formal run
1. Indeed anti-bot block (`Blocked - Indeed.com`).
2. `python-jobspy` missing in Scenario-01 search path.
3. Reverted `about:blank` canonicalizer crash still reproducible.
4. Digikala scenario now reaches homepage after gate progression, but fails at `web.agent` with `phase7_test_web_agent_bridge_no_rows`.
