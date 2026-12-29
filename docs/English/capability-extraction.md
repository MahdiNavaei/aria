# Complete Capability Extraction from capability-catalog.md

**Extracted from:** capability-catalog.md (v1.1, 2026-01-31)
**Extraction Date:** 2026-02-04

---

## MVP Capabilities (Part 1 & Part 2 - Revised)

### A) Candidate Profile Management

#### 1. profile.ingest_resume
- **Capability Name:** profile.ingest_resume
- **Risk Level:** Low/Medium (data sensitive)
- **Purpose:** تبدیل رزومه به Candidate Profile ساخت‌یافته (Convert resume to structured Candidate Profile)
- **Input Parameters:**
  - resume_file_ref (PDF/DOCX) - required
  - source_hint? (linkedin/manual) - optional
- **Output:** candidate_profile_ref
- **Evidence Required:** on_failure (و در حالت debug)
- **Required Adapters/Tools:** ml_ai_service (local OCR/VLM/LLM), (future) external OCR
- **Common Errors:** INVALID_FILE, OCR_FAILED, PARSE_FAILED
- **Notes:** Eventها فقط candidate_profile_ref را حمل کنند؛ متن خام رزومه در event ذخیره نشود (PII sensitive)

---

### B) Navigation & Discovery (Web)

#### 2. web.open_page
- **Capability Name:** web.open_page
- **Risk Level:** Low
- **Purpose:** باز کردن URL (Open URL)
- **Input Parameters:**
  - url - required
  - wait_until? - optional
- **Output:** 
  - page_signature
  - final_url
- **Evidence Required:** on_failure
- **Required Adapters/Tools:** web_rpa, molbot(web)
- **Common Errors:** NAVIGATION_FAILED, TIMEOUT

#### 3. web.search_jobs
- **Capability Name:** web.search_jobs
- **Risk Level:** Low
- **Purpose:** جستجوی jobs (keyword + filters) (Search jobs with keywords and filters)
- **Input Parameters:**
  - keywords[] - required (array)
  - location? - optional
  - seniority? - optional
  - filters? - optional
- **Output:** job_results_ref (list of job cards/links)
- **Evidence Required:** on_failure
- **Required Adapters/Tools:** web_rpa, molbot(web)

#### 4. web.open_job_post
- **Capability Name:** web.open_job_post
- **Risk Level:** Low
- **Purpose:** باز کردن صفحه آگهی (Open job posting page)
- **Input Parameters:**
  - job_ref یا url - required (either job_ref or url)
- **Output:** job_post_ref
- **Evidence Required:** on_failure
- **Required Adapters/Tools:** web_rpa, molbot(web)

#### 5. web.extract_job_post
- **Capability Name:** web.extract_job_post
- **Risk Level:** Low
- **Purpose:** استخراج structured JD + metadata (Extract structured job description + metadata)
- **Input Parameters:**
  - fields? - optional (array)
- **Output:** 
  - jd_text_ref
  - job_struct_ref (title/company/location/seniority/requirements refs)
  - apply_method_hint (greenhouse/lever/custom)
- **Evidence Required:** on_failure
- **Required Adapters/Tools:** web_rpa, molbot(web)
- **Common Errors:** PARSE_FAILED, DOM_MISSING

---

### C) JD ↔ Resume Matching (Decision Backbone)

#### 6. ml.match_job_to_profile
- **Capability Name:** ml.match_job_to_profile
- **Risk Level:** Medium (decision-critical)
- **Purpose:** محاسبه سازگاری JD با پروفایل (Calculate JD compatibility with profile)
- **Model:** LLM محلی (مثلاً Qwen2.5-7B یا Dorna2-Llama3.1-8B) — جزئیات در Runtime Model Stack
- **Input Parameters:**
  - candidate_profile_ref - required
  - jd_text_ref - required
  - job_struct_ref? - optional
  - constraints? - optional object containing:
    - remote/location
    - seniority
    - must_have_skills[]
    - exclude_keywords[]
    - visa_required_policy (optional)
- **Output:** 
  - match_score (0..100)
  - match_label (strong/medium/weak)
  - evidence_ref containing:
    - matched_skills[]
    - missing_skills[]
    - seniority_fit_notes
    - red_flags[]
- **Evidence Required:** always (چون explainability مهم است، ولی payload در evidence_ref)
- **Required Adapters/Tools:** ml_ai_service (local LLM), (future) vector search + LLM
- **Common Errors:** MODEL_UNAVAILABLE, TIMEOUT, INVALID_PROFILE

#### 7. agent.decide_apply_or_skip
- **Capability Name:** agent.decide_apply_or_skip
- **Risk Level:** Low (policy application)
- **Purpose:** اعمال policy روی خروجی match و تولید تصمیم اجرایی (Apply policy on match output and generate execution decision)
- **Input Parameters:**
  - match_score - required
  - match_label - required
  - evidence_ref - required
  - policies_ref (active policies) - required
- **Output:** 
  - decision (apply/skip/review)
  - decision_reason_ref
  - risk_flags[]
- **Evidence Required:** none (refs کافی است)
- **Required Adapters/Tools:** (Not explicitly specified, but implied: agent/brain service)
- **Notes:** 
  - **review** یعنی human باید job را تایید کند قبل از ورود به apply flow
  - **پالیسی‌های MVP پیشنهادی:** 
    - min_match_score_to_apply = 75
    - review_band = 60..74
    - auto_skip_below = 60
    - auto_skip_if_red_flag (مثلاً relocation impossible)

---

### D) Apply Entry & Form Execution (Web)

#### 8. web.detect_apply_entry
- **Capability Name:** web.detect_apply_entry
- **Risk Level:** Low (recoverable)
- **Purpose:** پیدا کردن ورودی اپلای (دکمه/لینک) (Find apply entry point - button/link)
- **Input Parameters:**
  - ui_ref_hint? (مثل apply_button) - optional
- **Output:** 
  - apply_entry_ui_ref_id
  - confidence
- **Evidence Required:** on_failure (برای vision fallback)
- **Required Adapters/Tools:** web_rpa, molbot(web)
- **Common Errors:** UI_NOT_FOUND (recoverable=true)

#### 9. web.start_application_flow
- **Capability Name:** web.start_application_flow
- **Risk Level:** Low
- **Purpose:** ورود به فرم اپلای/modal (Enter application form/modal)
- **Input Parameters:**
  - apply_entry_ui_ref_id - required
- **Output:** application_flow_signature
- **Evidence Required:** on_failure
- **Required Adapters/Tools:** web_rpa, molbot(web)

#### 10. web.extract_application_form
- **Capability Name:** web.extract_application_form
- **Risk Level:** Low
- **Purpose:** تبدیل فرم به schema سطح بالا (Convert form to high-level schema)
- **Input Parameters:** none
- **Output:** form_schema_ref (fields, required, types)
- **Evidence Required:** on_failure
- **Required Adapters/Tools:** web_rpa, molbot(web)

#### 11. web.fill_application_form
- **Capability Name:** web.fill_application_form
- **Risk Level:** Medium (PII sensitive)
- **Purpose:** پر کردن فرم از profile (Fill form from profile)
- **Input Parameters:**
  - form_schema_ref - required
  - profile_ref - required
  - field_overrides? - optional
- **Output:** 
  - filled_fields_count
  - skipped_fields
- **Evidence Required:** on_failure
- **Required Adapters/Tools:** web_rpa, molbot(web)
- **Notes:** مقادیر PII در event ذخیره نشود (refs-only) - PII values should not be stored in events (refs-only)

#### 12. web.validate_form_ready
- **Capability Name:** web.validate_form_ready
- **Risk Level:** Low
- **Purpose:** بررسی اینکه فرم آماده submit هست یا نه (Check if form is ready for submit)
- **Input Parameters:** none
- **Output:** 
  - is_ready
  - missing_fields[]
  - warnings[]
- **Evidence Required:** on_failure
- **Required Adapters/Tools:** web_rpa, molbot(web)

---

### E) High-Risk Actions (Gated)

#### 13. human.confirm
- **Capability Name:** human.confirm
- **Risk Level:** High (gate primitive)
- **Purpose:** گرفتن تایید انسانی برای یک action (Get human confirmation for an action)
- **Input Parameters:**
  - action_summary_ref - required (دامنه/کار/خلاصه - domain/work/summary)
- **Output:** confirmation_token
- **Evidence Required:** (Not explicitly specified, but implied: always for high-risk)
- **Required Adapters/Tools:** HITL UI

#### 14. web.upload_file
- **Capability Name:** web.upload_file
- **Risk Level:** High (gated)
- **Purpose:** آپلود فایل (رزومه/کاور) (Upload file - resume/cover letter)
- **Input Parameters:**
  - file_ref - required
  - target_ui_ref_id - required
  - confirmation_token - required (from human.confirm)
  - idempotency_key - required
- **Output:** 
  - upload_status
  - detected_filename? - optional
- **Evidence Required:** always (برای audit)
- **Required Adapters/Tools:** web_rpa, molbot(web)
- **Idempotency:** required (avoid duplicate upload)
- **Gate:** require_human (default)
- **Common Errors:** SAFETY_BLOCKED, UI_NOT_FOUND, TIMEOUT

#### 15. web.submit_application
- **Capability Name:** web.submit_application
- **Risk Level:** High (gated)
- **Purpose:** submit نهایی (Final submit)
- **Input Parameters:**
  - confirmation_token - required
  - idempotency_key - optional
- **Output:** 
  - submit_status
  - receipt_ref? - optional
- **Evidence Required:** always
- **Required Adapters/Tools:** web_rpa, molbot(web)
- **Gate:** require_human (default)
- **Common Errors:** SAFETY_BLOCKED, BLOCKER_DETECTED, TIMEOUT

---

### F) Recovery & Blockers (Cross-cutting)

#### 16. web.detect_blockers
- **Capability Name:** web.detect_blockers
- **Risk Level:** Low
- **Purpose:** تشخیص captcha/login_wall/consent overlays (Detect captcha/login_wall/consent overlays)
- **Input Parameters:** none
- **Output:** blockers[] (captcha/login_wall/consent_overlay)
- **Evidence Required:** on_failure
- **Required Adapters/Tools:** web_rpa, molbot(web)
- **Notes:** If captcha → policy: require_human

#### 17. eye.locate_ui_element
- **Capability Name:** eye.locate_ui_element
- **Risk Level:** (Not specified, but used as fallback)
- **Purpose:** vision proposal برای پیدا کردن element (Vision proposal to find element)
- **Input Parameters:**
  - screenshot_ref - required
  - semantic_label - required
- **Output:** 
  - bbox
  - confidence
  - ui_ref_patch? - optional
- **Evidence Required:** (Not explicitly specified)
- **Required Adapters/Tools:** eye
- **Model:** VLM (مثلاً Qwen3-VL) — جزئیات در Runtime Model Stack
- **Notes:** Used when: UI_NOT_FOUND recoverable

---

## Future Capabilities (Roadmap Hooks)

### Cursor / IDE Capabilities

#### 18. cursor.open_workspace
- **Capability Name:** cursor.open_workspace
- **Risk Level:** (Not specified)
- **Purpose:** (Not detailed)
- **Input Parameters:** (Not specified)
- **Output:** (Not specified)
- **Required Adapters/Tools:** cursor

#### 19. cursor.apply_patch
- **Capability Name:** cursor.apply_patch
- **Risk Level:** High
- **Purpose:** (Not detailed)
- **Input Parameters:** (Not specified)
- **Output:** (Not specified)
- **Required Adapters/Tools:** cursor

#### 20. cursor.run_tests
- **Capability Name:** cursor.run_tests
- **Risk Level:** (Not specified)
- **Purpose:** (Not detailed)
- **Input Parameters:** (Not specified)
- **Output:** (Not specified)
- **Required Adapters/Tools:** cursor

#### 21. cursor.open_pr
- **Capability Name:** cursor.open_pr
- **Risk Level:** High
- **Purpose:** (Not detailed)
- **Input Parameters:** (Not specified)
- **Output:** (Not specified)
- **Required Adapters/Tools:** cursor

---

### ML/Ranking Capabilities

#### 22. ml.rank_jobs_by_relevance
- **Capability Name:** ml.rank_jobs_by_relevance
- **Risk Level:** (Not specified)
- **Purpose:** batch ranking روی results_ref (Batch ranking on results_ref)
- **Input Parameters:** (Not specified, but implied: results_ref)
- **Output:** (Not specified)
- **Required Adapters/Tools:** (MLOps-friendly)

#### 23. ml.generate_cover_letter
- **Capability Name:** ml.generate_cover_letter
- **Risk Level:** High (if auto-send)
- **Purpose:** (Not detailed)
- **Input Parameters:** (Not specified)
- **Output:** (Not specified)
- **Required Adapters/Tools:** (MLOps-friendly)
- **Notes:** High risk اگر auto-send شود (high risk if auto-send)

#### 24. ml.extract_profile_from_resume
- **Capability Name:** ml.extract_profile_from_resume
- **Risk Level:** (Not specified)
- **Purpose:** OCR/VLM pipeline (OCR/VLM pipeline)
- **Input Parameters:** (Not specified)
- **Output:** (Not specified)
- **Required Adapters/Tools:** OCR/VLM pipeline

#### 25. ml.calibrate_thresholds_from_outcomes
- **Capability Name:** ml.calibrate_thresholds_from_outcomes
- **Risk Level:** (Not specified)
- **Purpose:** پس از جمع شدن داده (After data collection)
- **Input Parameters:** (Not specified)
- **Output:** (Not specified)
- **Required Adapters/Tools:** (MLOps)

#### 26. ml.suggest_resume_tweaks_for_jd
- **Capability Name:** ml.suggest_resume_tweaks_for_jd
- **Risk Level:** (Not specified)
- **Purpose:** tailoring suggestions (Tailoring suggestions)
- **Input Parameters:** (Not specified)
- **Output:** (Not specified)
- **Required Adapters/Tools:** (MLOps)

---

### Data + Caching Capabilities

#### 27. store.upsert_job_post
- **Capability Name:** store.upsert_job_post
- **Risk Level:** (Not specified)
- **Purpose:** (Not detailed)
- **Input Parameters:** (Not specified)
- **Output:** (Not specified)
- **Required Adapters/Tools:** store

#### 28. store.search_similar_jobs
- **Capability Name:** store.search_similar_jobs
- **Risk Level:** (Not specified)
- **Purpose:** (Not detailed)
- **Input Parameters:** (Not specified)
- **Output:** (Not specified)
- **Required Adapters/Tools:** store

#### 29. store.upsert_job_post_embeddings
- **Capability Name:** store.upsert_job_post_embeddings
- **Risk Level:** (Not specified)
- **Purpose:** vector store (Vector store)
- **Input Parameters:** (Not specified)
- **Output:** (Not specified)
- **Required Adapters/Tools:** store (vector store)

---

### Analytics Capabilities

#### 30. analytics.track_outcome
- **Capability Name:** analytics.track_outcome
- **Risk Level:** (Not specified)
- **Purpose:** applied → interview/reject/no_response (Track outcome: applied → interview/reject/no_response)
- **Input Parameters:** (Not specified)
- **Output:** (Not specified)
- **Required Adapters/Tools:** analytics

---

## Summary Statistics

- **Total MVP Capabilities:** 17
- **Total Future Capabilities:** 13
- **Total Capabilities:** 30

### Risk Level Distribution

**High Risk:**
- human.confirm
- web.upload_file
- web.submit_application
- cursor.apply_patch (future)
- cursor.open_pr (future)
- ml.generate_cover_letter (future, if auto-send)

**Medium Risk:**
- profile.ingest_resume (data sensitive)
- ml.match_job_to_profile (decision-critical)
- web.fill_application_form (PII sensitive)

**Low Risk:**
- web.open_page
- web.search_jobs
- web.open_job_post
- web.extract_job_post
- agent.decide_apply_or_skip
- web.detect_apply_entry
- web.start_application_flow
- web.extract_application_form
- web.validate_form_ready
- web.detect_blockers

### Adapter Coverage

**web_rpa:** All web.* capabilities
**molbot(web):** Subset or complete web.* capabilities (depending on tool availability)
**eye:** Only eye.* capabilities
**HITL:** Only human.* capabilities
**ml_ai_service:** profile.ingest_resume, ml.match_job_to_profile
**cursor:** cursor.* capabilities (future)
**store:** store.* capabilities (future)
**analytics:** analytics.* capabilities (future)

---

## Evidence Policy (Execution-time)

- **low-risk:** evidence on failure
- **medium-risk:** evidence on failure + sampling
- **high-risk:** evidence always + confirmation record

---

## Notes

1. **PII Handling:** Capabilities dealing with PII (profile.ingest_resume, web.fill_application_form) should not store raw PII values in events - only refs.

2. **Gate Requirements:** High-risk capabilities (web.upload_file, web.submit_application) require human.confirm gate by default.

3. **Recovery:** web.detect_apply_entry is recoverable - if UI_NOT_FOUND, can fallback to eye.locate_ui_element.

4. **Matching Flow:** No application should proceed without:
   - JD extraction (structured + refs)
   - Candidate profile (resume) available
   - Matching performed
   - Brain decision: apply/skip/review

5. **Idempotency:** web.upload_file requires idempotency to avoid duplicate uploads.
