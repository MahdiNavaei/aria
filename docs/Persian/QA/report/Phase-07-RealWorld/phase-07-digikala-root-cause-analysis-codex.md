# تحلیل ریشه‌ای (RCA) کد-محور سناریو ۲ دیجی‌کالا — Phase 7 (Codex)

## 1. Executive Verdict (حکم نهایی)
علت اصلی شکست سناریو ۲ دیجی‌کالا در این run، **failure در bridge سفارشی `web.agent` سناریوی Phase 7** است: bridge یک candidate product اشتباه (Xiaomi/Redmi) را با heuristic انتخاب می‌کند و extraction seller مبتنی بر snapshot (search snapshot + candidate snapshot + probeها) هیچ rowی تولید نمی‌کند و در نهایت hard-fail می‌دهد با `phase7_test_web_agent_bridge_no_rows`.

این failure در `ExecutorNode` به‌عنوان failure عادی step وارد retry/replan می‌شود و در نهایت `PlannerNode` به `max_plan_attempts_exceeded` می‌رسد. `F-AGENCY-DEADLOCK` در این run توسط assembler از روی همین terminal error infer می‌شود، و `F-NONDETERMINISM-SHADOW-MISMATCH` توسط verifier به دلیل shadow fetch موجود ولی `shadow_seller_rows_available=False` تولید می‌شود. **بنابراین failure اصلی LLM-only نیست؛ root cause پایین‌دستی‌تر و runtime/bridge-based است.**

**Confidence:** High برای root cause bridge/no-rows و failure propagation؛ Medium برای تفسیر shadow mismatch (به دلیل نبود capture شبکه/XHR seller endpoints در runtime artifacts).

## 2. Reconstructed Timeline (جدول بازسازی زمان‌مند)
| Timestamp/step | ARIA action | observed output | teacher correction | token impact | status transition | failure taxonomy impact |
|---|---|---|---|---:|---|---|
| 2026-02-25T01:17:41.979558+00:00 | `QA shadow fetch HTTP GET search page` | `{"requested_url": "https://www.digikala.com/search/?q=%DA%AF%D9%88%D8%B4%DB%8C+%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84+%D8%B3%D8%A7%D9%85%D8%B3%D9%88%D9%86%DA%AF+%D9%85%D8%AF%D9%84+Galaxy+A17+4G+%D8%AF%D9%88+%D8%B3%DB%8C%D9 …<truncated>` | `N/A` | `0` | `pre-run -> shadow_fetching` | `none` |
| 2026-02-25T01:17:43.933327+00:00 | `QA shadow fetch parse` | `{"status_code": 200, "html_size_bytes": 8750, "shadow_parse": {"seller_count": 0, "next_data_present": true, "title": ""}}` | `N/A` | `0` | `shadow_fetching -> shadow_ready` | `none` |
| 2026-02-25T01:19:57.635381+00:00 | `Observer/Eye before step_1` | `{"error": "Observation failed: observation_timeout:45.0s", "observation_url": "about:blank", "observation_has_captcha": false}` | `no_teacher_trace` | `0` | `observer enter -> observation error -> pipeline continues` | `none` |
| 2026-02-25T01:22:50.912524+00:00 | `Executor step_1 `web.navigate`` | `{"url": "https://www.digikala.com/", "title": "فروشگاه اینترنتی دیجی‌کالا", "success": true}` | `judge_auto_approval_injected only` | `0` | `step_1 pending -> completed` | `none` |
| 2026-02-25T01:22:53.143970+00:00 | `Phase7 `web.agent` bridge` | `{"error": "phase7_test_web_agent_bridge_no_rows", "candidate_url": "https://www.digikala.com/product/dkp-17580036/%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-%D8%B4%DB%8C%D8%A7%D8%A6%D9%88%D9%85%DB%8C-% …<truncated>` | `judge_auto_approval_injected only` | `0` | `step_2 executing -> failed -> retry/replan` | `precursor to inferred F-AGENCY-DEADLOCK` |
| 2026-02-25T01:29:29.871303+00:00 | `Second `web.agent` bridge attempt` | `{"error": "phase7_test_web_agent_bridge_no_rows", "overlay_intercept_present": true, "overlay_error_excerpt": "Locator.click: Timeout 3500ms exceeded.\nCall log:\n  - waiting for get_by_text(\"خرید از دیجی‌کالا\").first\ …<truncated>` | `judge_auto_approval_injected only` | `0` | `retry -> failed -> replan` | `deadlock pressure increases` |
| 2026-02-25T01:32:31.228965+00:00 | `Planner stop condition` | `{"error": "max_plan_attempts_exceeded", "plan_attempts_before": 5}` | `no_teacher_trace` | `0` | `executing -> failed` | `assembler later infers F-AGENCY-DEADLOCK` |
| 2026-02-25T01:33:35.256524+00:00 | ``verify_digikala.py` zero-trust verifier` | `{"verdict": "FAIL", "taxonomy": ["F-NONDETERMINISM-SHADOW-MISMATCH"], "checks": {"excel_exists": true, "excel_readable": true, "excel_required_columns_exact": true, "excel_nonempty": false, "docx_exists": true, "docx_rec …<truncated>` | `N/A` | `0` | `qa_validation -> FAIL` | `verifier emits F-NONDETERMINISM-SHADOW-MISMATCH` |

## 3. First Failure Point (اولین نقطه شکست واقعی)
### 3.1 First true failure point
- **محل manifest شدن failure غیرقابل‌بازگشت:** `Docs/Persian/QA/report/Phase-07-RealWorld/scripts/run_phase7_scenario2_digikala.py:1268`
- bridge در این خط صریحاً برمی‌گرداند:
  - `CapabilityResult.fail("phase7_test_web_agent_bridge_no_rows", data=payload)`

### 3.2 Broken assumption immediately before it
- **فرض شکسته‌شده upstream:** `run_phase7_scenario2_digikala.py:1062`
- bridge فرض می‌کند خروجی `rw._pick_best_target_link(...)` candidate مناسبی برای extraction seller است.
- Evidence خلاف این فرض:
  - `selected candidate_url` = `https://www.digikala.com/product/dkp-17580036/%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-%D8%B4%DB%8C%D8%A7%D8%A6%D9%88%D9%85%DB%8C-%D9%85%D8%AF%D9%84-redmi-note-14-4g-%D8%AF%D9%88-%D8%B3%DB%8C%D9%85-%DA%A9%D8%A7%D8%B1%D8%AA-%D8%B8%D8%B1%D9%81%DB%8C%D8%AA-256-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88-%D8%B1%D9%85-8-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA`
  - `snapshot_after_candidate_nav.title` = `قیمت و خرید گوشی موبایل شیائومی مدل Redmi Note 14 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت`
  - target product در سناریو = Samsung Galaxy A17 (Vietnam)

### 3.3 Payload/DOM evidence proving the failure
- `scenario2_final_state_snapshot.json` → first failed `execution_history` record (`step_2`, `capability=web.agent`, `error=phase7_test_web_agent_bridge_no_rows`)
- همان record در `result.bridge_meta.candidate_url` URL اشتباه (Redmi) را نشان می‌دهد.
- همان record در `result.history` نشان می‌دهد:
  - `extract_snapshot_rows` => `rows_found=0`
  - `extract_snapshot_rows_after_candidate_nav` => `rows_found=0`
  - probeهای seller/scroll اجرا شدند اما `total_rows` همچنان `0`

## 4. Failure Propagation Chain
### 4.1 Why the system proceeds into replan loop
1. Bridge سناریو `CapabilityResult.fail("phase7_test_web_agent_bridge_no_rows")` برمی‌گرداند (`run_phase7_scenario2_digikala.py:1268`).
2. `build_execution_result_from_capability_result(...)` آن را به `ExecutionResult.success=False` تبدیل می‌کند (`src/aria/core/hand/contracts.py:50-88`).
3. `ExecutorNode` failure step branch را اجرا می‌کند (`src/aria/core/brain/nodes/executor.py:1269-1330`).
4. تا وقتی `plan_attempts < max_plan_attempts`، `plan=None` برمی‌گرداند و replan می‌شود (`executor.py:1300-1330`).
5. `PlannerNode` در `max_plan_attempts_exceeded` متوقف می‌شود (`src/aria/core/brain/nodes/planner.py:178-196`).

### 4.2 Why it ends in deadlock (`F-AGENCY-DEADLOCK`)
- verifier سناریو ۲ این taxonomy را تولید نمی‌کند.
- `assemble_phase7_reports.py` اگر `final_state.error == "max_plan_attempts_exceeded"` باشد، `F-AGENCY-DEADLOCK` را inferred اضافه می‌کند (`Docs/Persian/QA/report/Phase-07-RealWorld/scripts/assemble_phase7_reports.py:185-188`).

### 4.3 Why shadow mismatch is emitted (`F-NONDETERMINISM-SHADOW-MISMATCH`)
- verifier این rule را دارد: `shadow_fetch_present && !shadow_seller_rows_available` => append mismatch (`verify_digikala.py:252-253`, `300-301`).
- در این run shadow parse نشان می‌دهد `seller_count=0` و `next_data_present=true`؛ بنابراین shadow mismatch می‌تواند ناشی از **shadow verification strategy limitation روی صفحه JS/hydrated** باشد.

## 5. Code Path Evidence Map
نقشه دقیق function-by-function در فایل زیر آمده است:
- `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/digikala_rca/code_path_map.md`

خلاصه path:
- Harness patch + bridge override -> `run_phase7_scenario2_digikala.py:860-903`, `1281-1292`
- Candidate heuristic -> `scripts/e2e/run_windows_real_world_scenarios.py:876-915`
- Snapshot/LLM extraction helper -> `scripts/e2e/run_windows_real_world_scenarios.py:927-975`
- Hard no-rows fail -> `run_phase7_scenario2_digikala.py:1268`
- Executor replan loop -> `src/aria/core/brain/nodes/executor.py:1269-1330`
- Planner terminal stop -> `src/aria/core/brain/nodes/planner.py:178-196`
- Verifier shadow taxonomy -> `verify_digikala.py:247-323`

## 6. Shadow Fetch Validity Assessment
### Is shadow fetch valid for Digikala seller offers?
**Not fully valid** as a definitive ground truth for seller offers in this scenario.

### What exactly is missing
- `shadow_fetch` فقط server HTML را می‌گیرد (`requests`) و parse می‌کند.
- در artifact این run: `shadow_search_start.parse.json` => `seller_count=0`, `next_data_present=true`.
- هیچ capture شبکه/XHR seller endpoint و هیچ marker hydration/seller-panel state در runtime artifacts وجود ندارد.

### Is current verifier taxonomy at risk of false positive interpretation?
- verifier در این run `F-HALLUCINATION` نداده؛ `F-NONDETERMINISM-SHADOW-MISMATCH` داده است.
- Risk اصلی interpretation است: reader ممکن است آن را hallucination بداند، در حالی که کد verifier آن را shadow/determinism issue می‌داند.

تحلیل تفصیلی:
- `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/digikala_rca/shadow_fetch_vs_runtime_dom_analysis.md`

## 7. Developer Actionability Block (MANDATORY, NO CODE FIXES)
### taxonomy code(s)
- `F-AGENCY-DEADLOCK`
- `F-NONDETERMINISM-SHADOW-MISMATCH`

### exact DOM state or API payload at failure moment
- `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/scenario-02-digikala/runtime/scenario2_final_state_snapshot.json`
  - `execution_history[1]` = first `web.agent` failure (`phase7_test_web_agent_bridge_no_rows`)
  - `result.bridge_meta.candidate_url` = non-target Redmi product URL
  - `result.history[*]` = repeated zero-row extraction after search/candidate/probes
- `execution_history[2]` (second `web.agent` failure) includes modal overlay interception (`ReactModal__Overlay ... intercepts pointer events`) in probe click errors.

### last 3 Local Agent ↔ Remote Teacher messages before deadlock
- **Unavailable (TRACE_GAP)**
- Artifact: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/shared/scenario2_last3_messages.json`
- Content: `{"available": false, "reason": "scenario2 final_state has no messages/teacher_messages transcript"}`

### root-cause hypothesis (precise and testable)
1. Phase7 bridge `_pick_best_target_link(...)` selects a non-exact product candidate.
2. Snapshot-based seller extraction on that candidate returns zero rows even after seller surface probes.
3. Bridge emits hard failure `phase7_test_web_agent_bridge_no_rows`.
4. Executor performs generic retry/replan until planner hits `max_plan_attempts_exceeded`.
5. Verifier independently emits shadow mismatch because shadow HTML parser cannot recover seller rows from the captured dynamic shell.

### minimum instrumentation gap preventing earlier diagnosis (most important)
**Minimum gap:** نبود trace دقیق از bridge extraction internals per-probe + نبود capture شبکه/XHR seller-surface + نبود transcript teacher runtime.

حداقل instrumentation لازم برای self-explaining شدن failure بعدی (بدون code-fix):
1. Candidate ranking trace (top-N URLs + score breakdown from `_pick_best_target_link`).
2. Per-probe extraction input/output trace (`text_len`, `links/actions counts`, raw `offers` before normalization, normalize reject reasons).
3. Seller-surface state markers (panel/modal state after each probe).
4. Runtime seller-network trace hashes (URL/status/content hash/top-level JSON keys).
5. Teacher transcript linkage (`teacher_request_id` / `teacher_critique_id` / transcript path) در final state یا diagnostics.

## 8. Appendix
### 8.1 Raw snippets (truncated but sufficient)
#### First failed `web.agent` history (first 14 entries, compact)
```json
[
  {
    "action": "search_query",
    "success": true
  },
  {
    "action": "snapshot_after_search",
    "success": true,
    "error": "",
    "url": "https://www.digikala.com/search/?q=%DA%AF%D9%88%D8%B4%DB%8C%20%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84%20%D8%B3%D8%A7%D9%85%D8%B3%D9%88%D9%86%DA%AF%20%D9%85%D8%AF%D9%84%20Galaxy%20A17%204G%20%D8%AF%D9%88%20%D8%B3%DB%8C%D9%85%20%DA%A9%D8%A7%D8%B1%D8%AA%20%D8%B8%D8%B1%D9%81%DB%8C%D8%AA%20256%20%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA%20%D9%88%20%D8%B1%D9%85%208%20%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA%20-%20%D9%88%DB%8C%D8%AA%D9%86%D8%A7%D9%85",
    "title": "فروشگاه اینترنتی دیجی‌کالا"
  },
  {
    "action": "extract_snapshot_rows",
    "success": true,
    "rows_found": 0,
    "total_rows": 0
  },
  {
    "action": "navigate_candidate",
    "success": true,
    "error": "",
    "url": "https://www.digikala.com/product/dkp-17580036/%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-%D8%B4%DB%8C%D8%A7%D8%A6%D9%88%D9%85%DB%8C-%D9%85%D8%AF%D9%84-redmi-note-14-4g-%D8%AF%D9%88-%D8%B3%DB%8C%D9%85-%DA%A9%D8%A7%D8%B1%D8%AA-%D8%B8%D8%B1%D9%81%DB%8C%D8%AA-256-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88-%D8%B1%D9%85-8-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA"
  },
  {
    "action": "snapshot_after_candidate_nav",
    "success": true,
    "error": "",
    "url": "https://www.digikala.com/product/dkp-17580036/%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-%D8%B4%DB%8C%D8%A7%D8%A6%D9%88%D9%85%DB%8C-%D9%85%D8%AF%D9%84-redmi-note-14-4g-%D8%AF%D9%88-%D8%B3%DB%8C%D9%85-%DA%A9%D8%A7%D8%B1%D8%AA-%D8%B8%D8%B1%D9%81%DB%8C%D8%AA-256-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88-%D8%B1%D9%85-8-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA/",
    "title": "قیمت و خرید گوشی موبایل شیائومی مدل Redmi Note 14 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت"
  },
  {
    "action": "extract_snapshot_rows_after_candidate_nav",
    "success": true,
    "rows_found": 0,
    "total_rows": 0
  },
  {
    "action": "seller_surface_click_probe",
    "label": "مشاهده همه ویژگی‌ها",
    "success": true,
    "error": ""
  },
  {
    "action": "snapshot_after_seller_probe_click",
    "label": "مشاهده همه ویژگی‌ها",
    "success": true,
    "error": "",
    "url": "https://www.digikala.com/product/dkp-17580036/%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-%D8%B4%DB%8C%D8%A7%D8%A6%D9%88%D9%85%DB%8C-%D9%85%D8%AF%D9%84-redmi-note-14-4g-%D8%AF%D9%88-%D8%B3%DB%8C%D9%85-%DA%A9%D8%A7%D8%B1%D8%AA-%D8%B8%D8%B1%D9%81%DB%8C%D8%AA-256-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88-%D8%B1%D9%85-8-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA/",
    "title": "قیمت و خرید گوشی موبایل شیائومی مدل Redmi Note 14 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت"
  },
  {
    "action": "extract_rows_after_seller_probe_click",
    "label": "مشاهده همه ویژگی‌ها",
    "success": true,
    "rows_found": 0,
    "total_rows": 0
  },
  {
    "action": "seller_surface_click_probe",
    "label": "فروشنده‌ها",
    "success": false,
    "error": "text not clickable: فروشنده‌ها"
  },
  {
    "action": "seller_surface_click_probe",
    "label": "فروشنده ها",
    "success": true,
    "error": ""
  },
  {
    "action": "snapshot_after_seller_probe_click",
    "label": "فروشنده ها",
    "success": true,
    "error": "",
    "url": "https://www.digikala.com/product/dkp-17580036/%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-%D8%B4%DB%8C%D8%A7%D8%A6%D9%88%D9%85%DB%8C-%D9%85%D8%AF%D9%84-redmi-note-14-4g-%D8%AF%D9%88-%D8%B3%DB%8C%D9%85-%DA%A9%D8%A7%D8%B1%D8%AA-%D8%B8%D8%B1%D9%81%DB%8C%D8%AA-256-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88-%D8%B1%D9%85-8-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA/",
    "title": "قیمت و خرید گوشی موبایل شیائومی مدل Redmi Note 14 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت"
  },
  {
    "action": "extract_rows_after_seller_probe_click",
    "label": "فروشنده ها",
    "success": true,
    "rows_found": 0,
    "total_rows": 0
  },
  {
    "action": "seller_surface_click_probe",
    "label": "همه فروشندگان",
    "success": false,
    "error": "text not clickable: همه فروشندگان"
  }
]
```

#### First failed `web.agent` history (last 14 entries, compact)
```json
[
  {
    "action": "seller_surface_click_probe",
    "label": "مشاهده همه فروشندگان",
    "success": false,
    "error": "text not clickable: مشاهده همه فروشندگان"
  },
  {
    "action": "seller_surface_click_probe",
    "label": "مشاهده فروشندگان",
    "success": false,
    "error": "text not clickable: مشاهده فروشندگان"
  },
  {
    "action": "seller_surface_click_probe",
    "label": "خرید از دیجی‌کالا",
    "success": true,
    "error": ""
  },
  {
    "action": "snapshot_after_seller_probe_click",
    "label": "خرید از دیجی‌کالا",
    "success": true,
    "error": "",
    "url": "https://www.digikala.com/product/dkp-17580036/%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-%D8%B4%DB%8C%D8%A7%D8%A6%D9%88%D9%85%DB%8C-%D9%85%D8%AF%D9%84-redmi-note-14-4g-%D8%AF%D9%88-%D8%B3%DB%8C%D9%85-%DA%A9%D8%A7%D8%B1%D8%AA-%D8%B8%D8%B1%D9%81%DB%8C%D8%AA-256-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88-%D8%B1%D9%85-8-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA/",
    "title": "قیمت و خرید گوشی موبایل شیائومی مدل Redmi Note 14 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت"
  },
  {
    "action": "extract_rows_after_seller_probe_click",
    "label": "خرید از دیجی‌کالا",
    "success": true,
    "rows_found": 0,
    "total_rows": 0
  },
  {
    "action": "seller_surface_click_probe",
    "label": "خرید از دیجی کالا",
    "success": true,
    "error": ""
  },
  {
    "action": "snapshot_after_seller_probe_click",
    "label": "خرید از دیجی کالا",
    "success": true,
    "error": "",
    "url": "https://www.digikala.com/product/dkp-17580036/%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-%D8%B4%DB%8C%D8%A7%D8%A6%D9%88%D9%85%DB%8C-%D9%85%D8%AF%D9%84-redmi-note-14-4g-%D8%AF%D9%88-%D8%B3%DB%8C%D9%85-%DA%A9%D8%A7%D8%B1%D8%AA-%D8%B8%D8%B1%D9%81%DB%8C%D8%AA-256-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88-%D8%B1%D9%85-8-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA/",
    "title": "قیمت و خرید گوشی موبایل شیائومی مدل Redmi Note 14 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت"
  },
  {
    "action": "extract_rows_after_seller_probe_click",
    "label": "خرید از دیجی کالا",
    "success": true,
    "rows_found": 0,
    "total_rows": 0
  },
  {
    "action": "seller_surface_scroll_probe",
    "index": 1,
    "success": true,
    "error": ""
  },
  {
    "action": "snapshot_after_scroll_probe",
    "index": 1,
    "success": true,
    "error": "",
    "url": "https://www.digikala.com/product/dkp-17580036/%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-%D8%B4%DB%8C%D8%A7%D8%A6%D9%88%D9%85%DB%8C-%D9%85%D8%AF%D9%84-redmi-note-14-4g-%D8%AF%D9%88-%D8%B3%DB%8C%D9%85-%DA%A9%D8%A7%D8%B1%D8%AA-%D8%B8%D8%B1%D9%81%DB%8C%D8%AA-256-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88-%D8%B1%D9%85-8-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA/"
  },
  {
    "action": "extract_rows_after_scroll_probe",
    "index": 1,
    "success": true,
    "rows_found": 0,
    "total_rows": 0
  },
  {
    "action": "seller_surface_scroll_probe",
    "index": 2,
    "success": true,
    "error": ""
  },
  {
    "action": "snapshot_after_scroll_probe",
    "index": 2,
    "success": true,
    "error": "",
    "url": "https://www.digikala.com/product/dkp-17580036/%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-%D8%B4%DB%8C%D8%A7%D8%A6%D9%88%D9%85%DB%8C-%D9%85%D8%AF%D9%84-redmi-note-14-4g-%D8%AF%D9%88-%D8%B3%DB%8C%D9%85-%DA%A9%D8%A7%D8%B1%D8%AA-%D8%B8%D8%B1%D9%81%DB%8C%D8%AA-256-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88-%D8%B1%D9%85-8-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA/"
  },
  {
    "action": "extract_rows_after_scroll_probe",
    "index": 2,
    "success": true,
    "rows_found": 0,
    "total_rows": 0
  }
]
```

#### Second failed `web.agent` overlay/click errors (compact)
```json
[
  {
    "label": "خرید از دیجی‌کالا",
    "error_excerpt": "Locator.click: Timeout 3500ms exceeded.\nCall log:\n  - waiting for get_by_text(\"خرید از دیجی‌کالا\").first\n    - locator resolved to <p class=\"text-neutral-700 text-h5 mb-2 block\">راهنمای خرید از دیجی‌کالا</p>\n  - attempting click action\n    2 × waiting for element to be visible, enabled and stable\n      - element is visible, enabled and stable\n      - scrolling into view if needed\n      - done scrolling\n      - <div class=\"ReactModal__Overlay ReactModal__Overlay--after-open\">…</div> from <div id=\"modal-root\">…</div> subtree intercepts pointer events\n    - retrying click action\n    - waiting 20ms\n    - waiting for element to be visible, enabled and stable\n    - element is visible, enabled and stable\n    - scrolling into view if needed\n    - done scrolling\n    - <p class=\"text-body-1 text-neutral-900\">می‌خوای زودتر از بقیه از تخفیف‌ها باخبر بشی؟</p> from <div id=\"modal-root\">…</div> subtree intercepts pointer events\n  2 × retrying click action\n      - waiting 100ms\n      - waiting for element to be visible, enabled and stable\n      - element is visible, enabled and stable\n      - scrolling into view if needed\n      - done scrolling\n      - <div class=\"ReactModal__Overlay ReactModal__Overlay--after-open\">…</div> from <div id=\"modal-root\">…</div> subtree intercepts pointer events\n  - retrying click action\n    - waiting 500ms\n    - waiting for element to be visible, enabled and stable\n    - element is visible, enabled and stable\n    - scrolling into view if needed\n    - done scrolling\n    - <div class=\"ReactModal__Overlay ReactModal__Overlay--after-open\">…</div> from <div id=\"mod"
  },
  {
    "label": "خرید از دیجی کالا",
    "error_excerpt": "Locator.click: Timeout 3500ms exceeded.\nCall log:\n  - waiting for get_by_text(\"خرید از دیجی کالا\").first\n    - locator resolved to <p>…</p>\n  - attempting click action\n    2 × waiting for element to be visible, enabled and stable\n      - element is visible, enabled and stable\n      - scrolling into view if needed\n      - done scrolling\n      - <div class=\"ReactModal__Overlay ReactModal__Overlay--after-open\">…</div> from <div id=\"modal-root\">…</div> subtree intercepts pointer events\n    - retrying click action\n    - waiting 20ms\n    2 × waiting for element to be visible, enabled and stable\n      - element is visible, enabled and stable\n      - scrolling into view if needed\n      - done scrolling\n      - <div class=\"ReactModal__Overlay ReactModal__Overlay--after-open\">…</div> from <div id=\"modal-root\">…</div> subtree intercepts pointer events\n    - retrying click action\n      - waiting 100ms\n    6 × waiting for element to be visible, enabled and stable\n      - element is visible, enabled and stable\n      - scrolling into view if needed\n      - done scrolling\n      - <div class=\"ReactModal__Overlay ReactModal__Overlay--after-open\">…</div> from <div id=\"modal-root\">…</div> subtree intercepts pointer events\n    - retrying click action\n      - waiting 500ms\n"
  }
]
```

#### Shadow parse summary
```json
{
  "shadow_meta": {
    "status_code": 200,
    "html_size_bytes": 8750
  },
  "shadow_parse": {
    "title": "",
    "final_url": "https://www.digikala.com/search/?q=%DA%AF%D9%88%D8%B4%DB%8C+%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84+%D8%B3%D8%A7%D9%85%D8%B3%D9%88%D9%86%DA%AF+%D9%85%D8%AF%D9%84+Galaxy+A17+4G+%D8%AF%D9%88+%D8%B3%DB%8C%D9%85+%DA%A9%D8%A7%D8%B1%D8%AA+%D8%B8%D8%B1%D9%81%DB%8C%D8%AA+256+%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA+%D9%88+%D8%B1%D9%85+8+%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA+-+%D9%88%DB%8C%D8%AA%D9%86%D8%A7%D9%85",
    "sellers": [],
    "seller_count": 0,
    "next_data_present": true,
    "text_excerpt": ""
  }
}
```

#### Verifier selected fields
```json
{
  "verdict": "FAIL",
  "taxonomy": [
    "F-NONDETERMINISM-SHADOW-MISMATCH"
  ],
  "checks": {
    "excel_exists": true,
    "excel_readable": true,
    "excel_required_columns_exact": true,
    "excel_nonempty": false,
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
  "shadow_parse_summary": {
    "seller_count": 0,
    "next_data_present": true,
    "title": ""
  }
}
```

### 8.2 Line refs (core evidence)
- `Docs/Persian/QA/report/Phase-07-RealWorld/scripts/run_phase7_scenario2_digikala.py:1039-1268`
- `scripts/e2e/run_windows_real_world_scenarios.py:876-915`
- `scripts/e2e/run_windows_real_world_scenarios.py:927-975`
- `src/aria/core/hand/contracts.py:50-88`
- `src/aria/core/brain/nodes/executor.py:845-972`
- `src/aria/core/brain/nodes/executor.py:1269-1330`
- `src/aria/core/brain/nodes/planner.py:178-196`
- `Docs/Persian/QA/report/Phase-07-RealWorld/verify_digikala.py:247-323`
- `Docs/Persian/QA/report/Phase-07-RealWorld/scripts/assemble_phase7_reports.py:176-215`
- `src/aria/adapters/browser/adapter.py:1386-1396`, `2478-2507`

### 8.3 Artifact inventory read by Codex
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\phase-07-scenario-02-digikala.md` | exists=True | size=81333 | sha256=cc8ae7b7096550fd...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\phase-07-hallucination-report.md` | exists=True | size=2672 | sha256=fb7701c01b229634...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\phase-07-budget-and-telemetry-audit.md` | exists=True | size=300 | sha256=83cd921e38d1a8f6...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\phase-07-final-agency-certificate.md` | exists=True | size=1892 | sha256=d371cb6ffa14f3ed...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\phase-07-failure-taxonomy-ledger.md` | exists=True | size=153518 | sha256=d7ba37a46a73436e...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\phase-07-summary.md` | exists=True | size=697 | sha256=2bbd5acd0187b703...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\phase-07-teacher-and-error-handling-audit.md` | exists=True | size=15725 | sha256=bba7f48b284f4725...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\phase-07-react-tool-selection-audit.md` | exists=True | size=70517 | sha256=f147a23c75075213...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\phase-07-vendor-integration-usability-audit.md` | exists=True | size=2400 | sha256=87cebc49aa37f09e...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\phase-07-baseline-and-gap-analysis.md` | exists=True | size=651 | sha256=36175413002b69bd...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\phase-07-context.md` | exists=True | size=509 | sha256=b58633dde374ad8e...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\phase-07-learning-retention-and-repeat-error-audit.md` | exists=True | size=6941 | sha256=0961db4e0626003c...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\phase-07-chaos-strategy.md` | exists=True | size=482 | sha256=318007864980b1bd...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\verify_digikala.py` | exists=True | size=13504 | sha256=77a53dd892d27ff7...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\validation_stdout.log` | exists=True | size=37086 | sha256=e1423cb8b6ac7765...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\shadow\shadow_search_start.html` | exists=True | size=8750 | sha256=ff32fb2dc20d0a75...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\shadow\shadow_search_start.meta.json` | exists=True | size=1490 | sha256=fa4c8dee0d9b0919...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\shadow\shadow_search_start.parse.json` | exists=True | size=555 | sha256=d6cde3eee829aed8...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\runtime\scenario2_manifest.json` | exists=True | size=16356 | sha256=edf88b3a470e2ac8...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\runtime\scenario2_raw_result.json` | exists=True | size=6641 | sha256=84da694d1346c62b...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\runtime\scenario2_final_state_snapshot.json` | exists=True | size=809066 | sha256=6ed07dc51f2a785f...
- `d:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\artifacts\runs\phase7-20260223T230754Z\scenario-02-digikala\runtime\scenario2_web_agent_bridge_overrides.json` | exists=True | size=24705 | sha256=062bb152a4ffaf55...

### 8.4 Exact commands run (high-level audit trace)
- Searches (`rg`) for scenario markers (`phase7_test_web_agent_bridge_no_rows`, `Digikala`, `seller`, `max_plan_attempts_exceeded`, taxonomy codes) across Phase-07 reports/scripts and runtime code paths.
- Direct JSON/JSONL inspection of scenario-02 runtime artifacts (`scenario2_manifest.json`, `scenario2_raw_result.json`, `scenario2_final_state_snapshot.json`, bridge overrides, diagnostics, verifier outputs, shadow artifacts).
- Line-level code inspection for bridge harness, shared extraction helpers, planner/executor retry loop, hand contract mapping, semantic/unified classifiers, browser anti-bot detection, and Phase-07 report assembler.
- Direct desktop output check (`C:\Users\paran\Desktop\Digikala.xlsx`, `recom.docx`) to confirm export exists and Excel row count is 0.
