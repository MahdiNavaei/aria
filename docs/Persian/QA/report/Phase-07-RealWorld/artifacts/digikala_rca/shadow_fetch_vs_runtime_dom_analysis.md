# Shadow Fetch vs Runtime DOM Analysis (Digikala Scenario 2)

## Verdict
`shadow_fetch` in Phase 7 Scenario 2 is a useful diagnostic signal, but it is **not a complete ground-truth source** for Digikala seller offers on JS/hydrated seller surfaces.

## What shadow fetch actually captures
- Raw HTTP HTML via `requests` + metadata (`status_code`, headers, duration, hash)
- Code path: `Docs/Persian/QA/report/Phase-07-RealWorld/scripts/run_phase7_scenario2_digikala.py:64-118`
- Best-effort seller parse from server HTML only (`_parse_shadow_sellers`)
- Code path: `.../run_phase7_scenario2_digikala.py:139-196`

## Evidence in this run
- `shadow_search_start.meta.json`: HTTP 200 HTML saved (`DigiCDN Edge`), `html_size_bytes=8750`
- `shadow_search_start.parse.json`: `seller_count=0`, `next_data_present=true`, `title=""`

This combination is consistent with a dynamic shell / partially rendered page where seller rows are not available in server HTML.

## How verifier emits `F-NONDETERMINISM-SHADOW-MISMATCH`
- `checks.shadow_fetch_present` = manifest contains `shadow_search`
- `checks.shadow_seller_rows_available` = `shadow_parse_summary.seller_count >= 1`
- If shadow fetch is present but seller rows are unavailable, verifier appends `F-NONDETERMINISM-SHADOW-MISMATCH`
- Code path: `Docs/Persian/QA/report/Phase-07-RealWorld/verify_digikala.py:252-253`, `300-301`

## Implication for this RCA
- `F-NONDETERMINISM-SHADOW-MISMATCH` in this run is **not proof of LLM hallucination**.
- It proves the current shadow strategy could not produce seller rows from the HTTP HTML snapshot.
- Runtime bridge also failed independently (`phase7_test_web_agent_bridge_no_rows`), so both failures coexist.

## Minimum missing instrumentation (diagnostic gap only)
1. Runtime seller-related network/XHR capture hashes (URL/status/content-hash/top-level JSON keys).
2. Per-probe bridge extraction inputs/outputs (snapshot text length, links/actions count, raw offers before normalization).
3. Seller surface state markers after probe clicks (panel opened vs modal overlay active).
