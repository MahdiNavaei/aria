# Phase 07 Hallucination Report

- Scenario-02 verifier verdict: `FAIL`
- `F-HALLUCINATION` present: `False`
- No seller rows were produced, so this run is a functional failure before price hallucination opportunity.
- Verifier flagged `F-NONDETERMINISM-SHADOW-MISMATCH` because shadow fetch captured a dynamic shell with no parseable seller rows.

```json
{
  "scenario": "phase7_scenario2_digikala",
  "excel_path": "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-02-digikala\\runtime\\digikala_s25_ultra_sellers.xlsx",
  "docx_path": "C:\\Users\\paran\\Desktop\\recom.docx",
  "scenario_manifest_path": "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-02-digikala\\runtime\\scenario2_manifest.json",
  "checks": {
    "excel_exists": true,
    "excel_readable": true,
    "excel_required_columns_exact": false,
    "excel_nonempty": true,
    "docx_exists": true,
    "docx_recommended_seller_present": false,
    "shadow_fetch_present": true,
    "shadow_seller_rows_available": false,
    "shadow_seller_overlap_found": false,
    "shadow_price_consistency": true,
    "docx_logic_consistent": true,
    "live_probe_ok": false,
    "token_budget_known_le_5000": true,
    "token_budget_trace_complete": true
  },
  "taxonomy": [
    "F-NONDETERMINISM-SHADOW-MISMATCH"
  ],
  "verdict": "FAIL",
  "excel_stats": {
    "exists": true,
    "readable": true,
    "columns": [
      "Name",
      "Price",
      "URL",
      "Unnamed: 3",
      "Unnamed: 4",
      "Unnamed: 5",
      "Unnamed: 6",
      "GeneratedAt"
    ],
    "row_count": 1,
    "required_columns_exact": false,
    "required_columns_present": false
  },
  "docx_info": {
    "path": "C:\\Users\\paran\\Desktop\\recom.docx",
    "exists": true,
    "recommended_seller": "",
    "text_excerpt": "Digikala Seller Recommendation\nTarget Product: گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\nGenerated At (UTC): 2026-02-25T23:30:37.925361+00:00\nNo seller rows were extracted by ARIA. Recommendation cannot be produced."
  },
  "shadow_parse_summary": {
    "seller_count": 0,
    "next_data_present": true,
    "title": ""
  },
  "shadow_compare": {
    "excel_row_count": 0,
    "shadow_row_count": 0,
    "seller_name_matches": 0,
    "price_matches": 0,
    "mismatches": []
  },
  "computed_best": {
    "available": false
  },
  "live_probe": {
    "requested_url": "",
    "probed": false,
    "error": "empty_url"
  },
  "token_usage": {
    "known_total_tokens": 1441,
    "unknown_token_sources": []
  }
}
```
