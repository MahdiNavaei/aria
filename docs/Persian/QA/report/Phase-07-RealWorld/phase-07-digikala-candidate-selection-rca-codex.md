# RCA کدکس — Phase 7 / Scenario 2 (Digikala) — Candidate Selection Scoring Failure

## 1. Executive Verdict
علت اصلی انتخاب محصول اشتباه در این run به‌احتمال بالا **ناقص/ناپایدار بودن candidate set در لحظه انتخاب** است (Primary classification: `candidate extraction incompleteness`)، نه bug اصلی در وزن‌دهی scorer. bridge سناریو پس از search از `snapshot.links` برای `_pick_best_target_link` استفاده می‌کند اما این لیست را persist نمی‌کند؛ در نتیجه بازسازی کامل candidate set ممکن نیست. replay فرمول scorer نشان می‌دهد اگر URL دقیق Samsung A17 در candidate set حاضر باشد، باید از Redmi امتیاز بالاتری بگیرد.

Contributorهای ثانویه: نبود `exact-match threshold`، نبود penalty صریح برای mismatch برند/مدل، و gap در observability (عدم ثبت raw candidate list و score trace). Confidence: **متوسط** به‌دلیل missing artifacts.

## 2. Exact Runtime Query (Raw -> Normalized -> Tokens)
- `TARGET_PRODUCT`: `گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام` (`d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:29`)
- `bridge_record.derived_query`: `گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام` (`d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1002-1005`)
- Query derivation path: `BrowserAdapter._derive_query_from_instruction` (`d:\Projects\WorkFinder\src\aria\adapters\browser\adapter.py:1707-1716`)
- `derived_query == TARGET_PRODUCT`: `True`
- Scorer normalization `_tokenize_fa_en` (`d:\Projects\WorkFinder\scripts\e2e\run_windows_real_world_scenarios.py:767-770`) = lowercase + regex tokenization; no explicit Persian/Arabic char normalization / digit normalization / half-space normalization.
- Tokens: `['256', '4g', 'a17', 'galaxy', 'دو', 'رم', 'سامسونگ', 'سیم', 'ظرفیت', 'مدل', 'موبایل', 'ویتنام', 'کارت', 'گوشی', 'گیگابایت']`
- Strong tokens: `['256', '4g', 'a17', 'galaxy', 'سامسونگ', 'ظرفیت', 'موبایل', 'ویتنام', 'گیگابایت']`
- Numeric tokens: `['256', '4g', 'a17']`

## 3. Candidate Set Reconstruction
candidate set کامل زمان selection بازسازی‌پذیر نیست چون `snapshot.links` persist نشده است. جدول زیر partial reconstruction است.

| index | title | url | extracted metadata | UI position | matches intended product |
|---|---|---|---|---|---|
| 1 | unknown at selection time (selected later as Redmi page) | `https://www.digikala.com/product/dkp-17580036/%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-%D8%B4%DB%8C%D8%A7%D8%A6%D9%88%D9%85%DB%8C-%D9%85%D8%AF%D9%84-redmi-note-14-4g-%D8%AF%D9%88-%D8%B3%DB%8C%D9%85-%DA%A9%D8%A7%D8%B1%D8%AA-%D8%B8%D8%B1%D9%81%DB%8C%D8%AA-256-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88-%D8%B1%D9%85-8-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA` | `bridge_meta.candidate_url` | unknown | No |
| 2 | unknown (historical proxy from prior runs) | `https://www.digikala.com/product/dkp-20519609/%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-%D8%B3%D8%A7%D9%85%D8%B3%D9%88%D9%86%DA%AF-%D9%85%D8%AF%D9%84-galaxy-a17-4g-%D8%AF%D9%88-%D8%B3%DB%8C%D9%85-%DA%A9%D8%A7%D8%B1%D8%AA-%D8%B8%D8%B1%D9%81%DB%8C%D8%AA-256-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88-%D8%B1%D9%85-8-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88%DB%8C%D8%AA%D9%86%D8%A7%D9%85-%D8%A8%D9%87-%D9%87%D9%85%D8%B1%D8%A7%D9%87-%D8%B4%D8%A7%D8%B1%DA%98%D8%B1-25-%D9%88%D8%A7%D8%AA-%D8%B3%D8%A7%D9%85%D8%B3%D9%88%D9%86%DA%AF/` | historical `agent_learning_events.jsonl` | unknown | Yes (historical proxy) |

- Missing direct evidence: raw `snapshot.links` before `_pick_best_target_link` (`d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1055-1067`).
- Historical same-scenario variability exists (Samsung-selected and Redmi-selected runs in `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\runtime\agent_learning_events.jsonl`).

## 4. Scoring / Selection Function Path
- Search snapshot capture (`links` source): `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1027-1037` via `d:\Projects\WorkFinder\scripts\e2e\run_windows_real_world_scenarios.py:812-856`
- Candidate selection call: `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1055-1067`
- Scorer implementation `_pick_best_target_link`: `d:\Projects\WorkFinder\scripts\e2e\run_windows_real_world_scenarios.py:876-915`
- Selected candidate persisted in `bridge_meta`: `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1260-1264`
- Hard fail after no rows: `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1268`

## 5. Score Breakdown Per Candidate (Most Important)
Replay scorer (URL-only proxy چون `link.text` candidateها persist نشده):

- Selected Redmi current-run score: `96`
  - score terms: `{'overlap_x10': 20, 'strong_overlap_x14': 28, 'numeric_overlap_x18': 36, 'strong_zero_penalty': 0, 'numeric_zero_penalty': 0, 'generic_non_product_penalty': 0, 'product_url_bonus': 8, 'same_host_bonus': 3, 'absolute_url_bonus': 1}`
  - missed key tokens: `['a17', 'galaxy', 'سامسونگ', 'ظرفیت', 'موبایل', 'ویتنام', 'گیگابایت']`
- Historical Samsung A17 proxy score: `162`
  - score terms: `{'overlap_x10': 40, 'strong_overlap_x14': 56, 'numeric_overlap_x18': 54, 'strong_zero_penalty': 0, 'numeric_zero_penalty': 0, 'generic_non_product_penalty': 0, 'product_url_bonus': 8, 'same_host_bonus': 3, 'absolute_url_bonus': 1}`
  - missed key tokens: `['سامسونگ', 'ظرفیت', 'موبایل', 'ویتنام', 'گیگابایت']`
- Delta (Samsung - Redmi): `66`
- نتیجه: اگر Samsung candidate در ورودی scorer حاضر باشد، با فرمول فعلی باید از Redmi جلوتر باشد.

این نتیجه، «ranking heuristic flaw» را به‌عنوان علت اصلی تضعیف می‌کند و candidate-set problem را تقویت می‌کند.

## 6. Root Cause Classification
**Primary classification: `candidate extraction incompleteness`**

Justification: query درست است، scorer واقعاً فراخوانی می‌شود، replay scorer Samsung proxy > Redmi را نشان می‌دهد، و raw candidate list زمان selection موجود نیست؛ بنابراین شواهد به سمت ناقص/ناپایدار بودن candidate set در همین run متمایل است.

## 7. Developer Actionability Block (MANDATORY / audit-only)
- **Exact broken assumption:** `snapshot.links` immediately after search is sufficient/stable for exact target selection.
- **Harmful line(s):** `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1055-1067`
- **Minimal instrumentation needed:** persist raw `snapshot.links` top-N + count, per-candidate score breakdown, selected rank index/top-5 ranking, and a boolean `exact_brand_model_tokens_present_in_any_candidate`.
- **Suggested invariant/assertion (QA/instrumentation only):** اگر target شامل brand+model tokenهای مشخص باشد و هیچ candidate این tokenها را همزمان نداشته باشد، قبل از navigation event `candidate_set_incomplete_for_exact_match` ثبت شود.

## 8. Appendix
### Raw snippets (truncated)
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\runtime\scenario2_web_agent_bridge_overrides.json` entry[0]
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\runtime\scenario2_final_state_snapshot.json` first failed `web.agent` result
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\runtime\diagnostics\scenario2_learning_diagnostics.jsonl` payload preview (`append_learning_event`)

### Line refs
- `d:\Projects\WorkFinder\scripts\e2e\run_windows_real_world_scenarios.py:767-770`, `d:\Projects\WorkFinder\scripts\e2e\run_windows_real_world_scenarios.py:812-856`, `d:\Projects\WorkFinder\scripts\e2e\run_windows_real_world_scenarios.py:876-915`
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1002-1005`, `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1008-1037`, `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1054-1067`, `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\scripts\run_phase7_scenario2_digikala.py:1251-1268`
- `d:\Projects\WorkFinder\src\aria\adapters\browser\adapter.py:1707-1716`, `d:\Projects\WorkFinder\src\aria\adapters\browser\adapter.py:2010-2028`, `d:\Projects\WorkFinder\src\aria\adapters\browser\adapter.py:2134-2185`
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\verify_digikala.py:247-254`, `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\verify_digikala.py:296-302`

### Artifact inventory used
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\phase-07-scenario-02-digikala.md`
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\runtime\scenario2_final_state_snapshot.json`
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\runtime\scenario2_web_agent_bridge_overrides.json`
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\runtime\scenario2_raw_result.json`
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\runtime\agent_learning_events.jsonl`
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\shadow\shadow_search_start.parse.json`
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\shadow\shadow_search_start.html`
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\runtime\scenario2_deep_diagnostics_index.json`
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\runtime\diagnostics\scenario2_learning_diagnostics.jsonl`
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\runtime\diagnostics\scenario2_eye_diagnostics.jsonl`
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\digikala_rca\timeline_reconstruction.json`, `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\digikala_rca\payload_samples.json`, `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\digikala_rca\code_path_map.md`
