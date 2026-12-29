# RCA Forensic — Phase 07 / Scenario 02 (Digikala) — Candidate Extraction (Before Scoring)

## 1. Executive Verdict

**Primary classification: `A) early-capture / hydration race`**.

شواهد runtime نشان می‌دهد bridge سناریو بعد از `search_query` و یک wait ثابت (`WEB_WAIT=1800ms`) بلافاصله `snapshot_after_search` می‌گیرد، `extract_snapshot_rows` را روی همان snapshot اجرا می‌کند (نتیجه `0`)، و سپس از همان `snapshot.links` candidate را انتخاب می‌کند. در هر دو bridge execution ثبت‌شده، candidate انتخابی `Redmi/Xiaomi (dkp-17580036)` است، در حالی‌که query دقیقاً target Samsung A17 است. این الگو با **ناپایداری/ناقص‌بودن candidate set در زمان capture** سازگار است، نه با خرابی اثبات‌شده scorer.

Secondary contributors: `H) wrong page state captured`, `F) promoted/noise contamination risk`, و `G) truncation/loss` فقط به‌عنوان احتمال (به دلیل نبود raw `snapshot.links`). Confidence = **Medium**.

## 2. Extraction Pipeline (Code Path)

- Query derivation: `src/aria/adapters/browser/adapter.py:1707-1716` (`_derive_query_from_instruction`)
- Search execution: `src/aria/adapters/browser/adapter.py:2010-2029` (`_run_search_query`) -> `src/aria/adapters/browser/adapter.py:2134-2188` (`_fill_search_input_and_submit`)
- Bridge fixed wait then snapshot: `Docs/Persian/QA/report/Phase-07-RealWorld/scripts/run_phase7_scenario2_digikala.py:1020-1029`
- Snapshot link extraction source (`snapshot.links`): `scripts/e2e/run_windows_real_world_scenarios.py:824-827`
- Zero-row parse then candidate scoring from same snapshot: `Docs/Persian/QA/report/Phase-07-RealWorld/scripts/run_phase7_scenario2_digikala.py:1038-1068`
- Scorer function path (downstream of extraction): `scripts/e2e/run_windows_real_world_scenarios.py:876-915`

## 3. Capture-Time Page State (Evidence)

### URL / state evidence from runtime bridge artifact
Artifact: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/scenario-02-digikala/runtime/scenario2_web_agent_bridge_overrides.json`

Observed (both bridge entries):
- `derived_query` = exact Samsung A17 target string
- `search_query.meta.url` = `https://www.digikala.com/search/?q=...Galaxy A17...`
- `snapshot_after_search.url` = same search URL
- `snapshot_after_search.title` = generic Digikala store title (`فروشگاه اینترنتی دیجی‌کالا`)
- `extract_snapshot_rows.rows_found = 0`
- then `candidate_url = ...dkp-17580036...Redmi...`

### Readiness signals present/missing
Present:
- Search URL is correct.

Missing:
- Result-container readiness proof
- Product-card count > 0
- `snapshot.links_count`
- Runtime search DOM/HTML snapshot
- Runtime search screenshot
- Retry-before-scoring after empty snapshot parse

### Hydration / shell indicators (supporting only)
- `shadow_search_start.html` contains `__NEXT_DATA__` and empty `<div id="__next"></div>`.
- `shadow_search_start.parse.json` has `next_data_present=true`, `seller_count=0`, `title=""`.
- این‌ها shell/hydration risk را پشتیبانی می‌کنند ولی runtime browser capture لحظه selection نیستند.

### Anti-bot evidence
- `scenario2_brain_diagnostics.jsonl` and `scenario2_eye_diagnostics.jsonl` inspected.
- `has_captcha=true` observed: `0`.
- anti-bot partial shell as primary cause is not supported by current evidence.

## 4. Selector Coverage Analysis

See: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/digikala_extraction_rca/selector_coverage_analysis.md`

Key points:
- `snapshot.links` uses broad `document.querySelectorAll('a[href]')`, not a product-card-specific selector.
- This creates contamination risk (promos/nav/filter links) but is not itself proof of a narrow selector miss.
- Historical learning events contain both Samsung (`dkp-20519609`) and Redmi (`dkp-17580036`) URLs, so valid product URLs can pass through this extraction path in some runs.

## 5. Snapshot Strategy Assessment

See: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/digikala_extraction_rca/snapshot_strategy_limitations.md`

Core finding:
- Strategy is structured and fast, but not forensic-grade for exact-product candidate failures because raw candidate pool (`snapshot.links`) and counts are not persisted.

## 6. Root Cause Classification (Choose ONE primary)

**Chosen primary:** `early-capture / hydration race`

Why (evidence-backed):
- Search success in adapter is based on fixed waits / URL change, not results-ready conditions.
- Bridge adds only fixed `WEB_WAIT(1800)` then snapshots.
- Bridge proceeds to candidate selection immediately after `extract_snapshot_rows == 0` on the same snapshot.
- Historical variability in `agent_learning_events.jsonl` (Samsung exact candidate in earlier runs; Redmi in current run) supports unstable candidate availability at selection time.

## 7. Developer Actionability Block (MANDATORY / audit-only)

- **Broken assumption:** Fixed wait after search is enough for a stable, complete candidate pool in Digikala search DOM.
- **Harmful point in code:**
  - `run_phase7_scenario2_digikala.py:1020-1029` (wait then snapshot)
  - `run_phase7_scenario2_digikala.py:1054-1068` (score from same snapshot after zero rows)
- **Minimum instrumentation needed (no patch in this RCA):**
  1. Persist `snapshot.links_count` and top-N anchors before `_pick_best_target_link(...)`
  2. Persist top-N score breakdown at runtime
  3. Persist search-page screenshot + DOM/HTML hash at `snapshot_after_search`
  4. Persist readiness metrics (result-card count / skeleton markers / `#__next` child count)
- **QA invariant recommendation (assertion only):** if `extract_snapshot_rows == 0` and candidate selection is invoked, require candidate-pool diagnostics artifact (`links_count`, top-N anchors, scoring summary).

## 8. Appendix

### Raw snippets (truncated)
#### Bridge search -> wait -> snapshot -> candidate selection
```python
1002:                query = ""
1003:                with suppress(Exception):
1004:                    query = str(browser_adapter._derive_query_from_instruction(instruction) or "").strip()  # type: ignore[attr-defined]
1005:                bridge_record["derived_query"] = query
1006:
1007:                # Try visible site search first on current page.
1008:                if query:
1009:                    try:
1010:                        search_ok, search_meta = await browser_adapter._run_search_query(query)  # type: ignore[attr-defined]
1011:                    except Exception as exc:  # noqa: BLE001
1012:                        search_ok, search_meta = False, {"error": str(exc), "url": current_url}
1013:                    bridge_record["steps"].append(
1014:                        {
1015:                            "action": "search_query",
1016:                            "success": bool(search_ok),
1017:                            "meta": search_meta,
1018:                        },
1019:                    )
1020:                    with suppress(Exception):
1021:                        await original_browser_execute_capability(  # type: ignore[misc]
1022:                            Capability.WEB_WAIT,
1023:                            {"timeout": 1800},
1024:                            context,
1025:                        )
1026:
1027:                page = browser_adapter.page
1028:                snapshot = await rw._capture_page_snapshot(page) if page is not None else {"error": "page_missing"}
1029:                bridge_record["steps"].append(
1030:                    {
1031:                        "action": "snapshot_after_search",
1032:                        "success": not bool(snapshot.get("error")),
1033:                        "error": str(snapshot.get("error") or ""),
1034:                        "url": str(snapshot.get("url") or ""),
1035:                        "title": str(snapshot.get("title") or "")[:240],
1036:                    },
1037:                )
1038:                if not snapshot.get("error"):
1039:                    snapshot_rows = await rw._extract_offers_from_snapshot_with_llm(
1040:                        snapshot=snapshot,
1041:                        instruction=instruction or DIGIKALA_PROMPT,
1042:                        product_name=TARGET_PRODUCT,
1043:                    )
1044:                    rows = rw._merge_offer_rows(rows, snapshot_rows)
1045:                    bridge_record["steps"].append(
1046:                        {
1047:                            "action": "extract_snapshot_rows",
1048:                            "success": True,
1049:                            "rows_found": len(snapshot_rows),
1050:                            "total_rows": len(rows),
1051:                        },
1052:                    )
1053:
1054:                # If no rows yet, try best candidate product link and extract again.
1055:                if not rows and isinstance(snapshot, dict) and not snapshot.get("error"):
1056:                    links_raw = snapshot.get("links")
1057:                    links = [item for item in links_raw if isinstance(item, dict)] if isinstance(links_raw, list) else []
1058:                    current_host = ""
1059:                    snap_url = str(snapshot.get("url") or "")
1060:                    with suppress(Exception):
1061:                        current_host = (urlparse(snap_url).netloc or "").lower()
1062:                    candidate_url = rw._pick_best_target_link(
1063:                        TARGET_PRODUCT,
1064:                        links,
1065:                        current_host=current_host,
1066:                    ) if links else ""
1067:                    bridge_record["candidate_url"] = candidate_url
1068:                    if candidate_url:
1069:                        nav_result = await original_browser_execute_capability(  # type: ignore[misc]
1070:                            Capability.WEB_NAVIGATE,
1071:                            {"url": candidate_url, "timeout": 90_000, "wait_until": "domcontentloaded"},
1072:                            context,
```

#### Snapshot capture (`snapshot.links` source)
```python
820:        snapshot = await page.evaluate(
821:        """
822:() => {
823:  const normalize = (value) => (value || '').replace(/\\s+/g, ' ').trim();
824:  const links = Array.from(document.querySelectorAll('a[href]'))
825:    .slice(0, 1200)
826:    .map((a) => ({ href: a.href || '', text: normalize(a.textContent) }))
827:    .filter((item) => item.href);
828:  const actions = Array.from(
829:    document.querySelectorAll("button, [role='button'], input[type='button'], input[type='submit'], a[href]")
830:  )
831:    .slice(0, 200)
832:    .map((item) => normalize(item.textContent || item.value || ''))
833:    .filter((item) => item.length >= 2 && item.length <= 160);
834:  const inputs = Array.from(document.querySelectorAll('input, textarea, select'))
835:    .slice(0, 120)
836:    .map((item) => ({
837:      tag: (item.tagName || '').toLowerCase(),
838:      type: (item.type || '').toLowerCase(),
839:      name: item.name || '',
840:      placeholder: normalize(item.placeholder || ''),
841:      id: item.id || '',
842:    }));
843:  return {
844:    url: window.location.href,
845:    title: document.title || '',
846:    text: normalize(document.body ? document.body.innerText : '').slice(0, 15000),
847:    links,
848:    actions,
849:    inputs,
850:  };
```

#### BrowserAdapter search timing path
```python
2010:    async def _run_search_query(self, query: str) -> tuple[bool, dict[str, str]]:
2011:        if self._page is None:
2012:            return False, {"error": "page_not_ready", "url": ""}
2013:        meta: dict[str, str] = {"error": "search_input_not_found", "url": str(self._page.url or "")}
2014:        ok, meta = await self._fill_search_input_and_submit(query)
2015:        if ok:
2016:            return True, meta
2017:        dismissed, _ = await self._dismiss_overlay("", [])
2018:        if dismissed:
2019:            ok, meta = await self._fill_search_input_and_submit(query)
2020:            if ok:
2021:                return True, meta
2022:
2023:        opened_search = await self._open_search_surface()
2024:        if opened_search:
2025:            ok, meta = await self._fill_search_input_and_submit(query)
2026:            if ok:
2027:                return True, meta
2028:
2029:        snapshot = await self._collect_page_snapshot()
```

```python
2134:    async def _fill_search_input_and_submit(self, query: str) -> tuple[bool, dict[str, str]]:
2135:        if self._page is None:
2136:            return False, {"error": "page_not_ready", "url": ""}
2137:        page = self._page
2138:        previous_url = str(page.url or "")
2139:        try:
2140:            searchbox = page.get_by_role("searchbox")
2141:            if await searchbox.count() > 0:
2142:                locator = searchbox.first
2143:                await locator.click(timeout=2_000)
2144:                await locator.fill(query, timeout=3_000)
2145:                await locator.press("Enter", timeout=2_000)
2146:                await page.wait_for_timeout(1_500)
2147:                return True, {"url": str(page.url or "")}
2148:        except Exception:
2149:            pass
2150:        # Heuristic fallback: attempt placeholder/label-based input discovery.
2151:        for token in list(_SEARCH_TOKENS)[:8]:
2152:            token_text = str(token).strip()
2153:            if not token_text:
2154:                continue
2155:            locators = []
2156:            try:
2157:                locators.append(page.get_by_placeholder(token_text))
2158:            except Exception:
2159:                pass
2160:            try:
2161:                locators.append(page.get_by_label(token_text))
2162:            except Exception:
2163:                pass
2164:            for locator in locators:
2165:                try:
2166:                    if await locator.count() <= 0:
2167:                        continue
2168:                    field = locator.first
2169:                    await field.click(timeout=2_000)
2170:                    await field.fill(query, timeout=3_000)
2171:                    await field.press("Enter", timeout=2_000)
2172:                    await page.wait_for_timeout(1_500)
2173:                    return True, {"url": str(page.url or "")}
2174:                except Exception:
2175:                    continue
2176:
2177:        try:
2178:            await page.keyboard.type(query, delay=22)
2179:            await page.keyboard.press("Enter")
2180:            await page.wait_for_timeout(1_200)
2181:            if str(page.url or "") != previous_url:
2182:                return True, {"url": str(page.url or "")}
2183:        except Exception:
2184:            pass
2185:
2186:        if str(page.url or "") != previous_url:
2187:            return True, {"url": str(page.url or "")}
2188:        return False, {"error": "search_input_not_found", "url": str(page.url or "")}
```

### Artifact inventory used
- `Docs/Persian/QA/report/Phase-07-RealWorld/phase-07-scenario-02-digikala.md`
- `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/scenario-02-digikala/runtime/scenario2_web_agent_bridge_overrides.json`
- `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/scenario-02-digikala/runtime/scenario2_final_state_snapshot.json`
- `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/scenario-02-digikala/runtime/agent_learning_events.jsonl`
- `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/scenario-02-digikala/runtime/diagnostics/scenario2_brain_diagnostics.jsonl`
- `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/scenario-02-digikala/runtime/diagnostics/scenario2_eye_diagnostics.jsonl`
- `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/scenario-02-digikala/shadow/shadow_search_start.html`
- `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/scenario-02-digikala/shadow/shadow_search_start.meta.json`
- `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/scenario-02-digikala/shadow/shadow_search_start.parse.json`
- `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/digikala_candidate_rca/*` (cross-reference only)
