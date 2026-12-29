---
title: "Capability Catalog (MVP → Future)"
version: v1
date: "2026-01-31"
---

# Capability Catalog (MVP → Future)

**Version:** v1 (2026-01-31)

---

## Part 1 — MVP Capability Catalog (Base)

### 1) Goal

Formal definition of capabilities as the system's internal API:

- Brain uses only these capabilities
- Hand/Adapters execute these capabilities
- Policies gate on these same capabilities
- Replay/metrics are comparable based on these

### 2) Capability Schema (Conceptual)

Each capability must have: **capability_id** (unique name), **purpose**, **inputs** (parameters), **outputs**, **preconditions**, **risk_level** (low/medium/high), **evidence_required** (none/on_failure/always), **supported_adapters** (web_rpa, desktop_rpa, molbot, cursor, api), **idempotency** (required/optional/not_applicable), **timeouts** (default/limits), **error_codes** (common).

### 3) MVP Capabilities — Job Apply (Web)

#### A) Navigation & Discovery (Low risk)

- **web.open_page:** Purpose: Open URL. Inputs: url, (optional) wait_until. Outputs: page_signature, final_url. Evidence: on_failure. Adapters: web_rpa, molbot(web). Errors: NAVIGATION_FAILED, TIMEOUT.
- **web.search_jobs:** Purpose: Search jobs (keyword + filters). Inputs: keywords[], location?, seniority?, filters?. Outputs: results_ref (list of job cards/links). Evidence: on_failure. Adapters: web_rpa, molbot(web).
- **web.open_job_post:** Purpose: Open job post page. Inputs: job_ref or url. Outputs: job_post_ref. Evidence: on_failure. Adapters: web_rpa, molbot(web).
- **web.extract_job_post:** Purpose: Extract structured data from post. Inputs: (optional) fields[]. Outputs: {title, company, description_ref, apply_method_hint}. Evidence: on_failure. Adapters: web_rpa, molbot(web).

#### B) Apply Entry & Form (Low/Medium risk)

- **web.detect_apply_entry:** Purpose: Find apply entry (button/link). Inputs: ui_ref_hint? (e.g. apply_button). Outputs: {apply_entry_ui_ref_id, confidence}. Evidence: on_failure (for vision fallback). Adapters: web_rpa, molbot(web). Errors: UI_NOT_FOUND (recoverable).
- **web.start_application_flow:** Purpose: Enter apply form/modal. Inputs: apply_entry_ui_ref_id. Outputs: application_flow_signature. Evidence: on_failure. Adapters: web_rpa, molbot(web).
- **web.extract_application_form:** Purpose: Turn form into high-level schema. Inputs: none. Outputs: form_schema_ref (fields, required, types). Evidence: on_failure. Adapters: web_rpa, molbot(web).
- **web.fill_application_form (Medium risk):** Purpose: Fill form from profile. Inputs: form_schema_ref, profile_ref, field_overrides?. Outputs: {filled_fields_count, skipped_fields}. Evidence: on_failure. Adapters: web_rpa, molbot(web). Notes: PII values must not be stored in events (refs-only).
- **web.validate_form_ready:** Purpose: Check if form is ready to submit. Inputs: none. Outputs: {is_ready, missing_fields[], warnings[]}. Evidence: on_failure. Adapters: web_rpa, molbot(web).

#### C) High-Risk Actions (Require gates)

- **web.upload_file (High risk):** Purpose: Upload file (resume/cover). Inputs: file_ref, target_ui_ref_id. Outputs: {upload_status, detected_filename?}. Evidence: always (for audit). Adapters: web_rpa, molbot(web). Idempotency: required (avoid duplicate upload). Gate: require_human (default).
- **web.submit_application (High risk):** Purpose: Final submit. Inputs: confirmation_token, (optional) idempotency_key. Outputs: {submit_status, receipt_ref?}. Evidence: always. Adapters: web_rpa, molbot(web). Gate: require_human (default). Errors: SAFETY_BLOCKED, BLOCKER_DETECTED, TIMEOUT.

#### D) Blockers & Recovery (Cross-cutting)

- **web.detect_blockers:** Purpose: Detect captcha/login_wall/consent overlays. Inputs: none. Outputs: blockers[]. Evidence: on_failure. Adapters: web_rpa, molbot(web).
- **human.confirm (High risk gate primitive):** Purpose: Get human confirmation for an action. Inputs: action_summary_ref. Outputs: confirmation_token. Adapters: HITL UI.
- **eye.locate_ui_element:** Purpose: Vision proposal to find element. Inputs: screenshot_ref, semantic_label. Outputs: {bbox, confidence, ui_ref_patch?}. Adapters: eye. **Model:** VLM (e.g. Qwen3-VL) — details in [Runtime Model Stack](runtime-models.md).

### 4) Future Capabilities (Roadmap hooks)

- **Cursor / IDE:** cursor.open_workspace، cursor.apply_patch (high risk)، cursor.run_tests، cursor.open_pr (high risk)
- **ML/Ranking (MLOps-friendly):** ml.rank_jobs_by_relevance, ml.generate_cover_letter (high risk if auto-send), ml.extract_profile_from_resume (OCR/VLM pipeline)
- **Data + Caching:** store.upsert_job_post، store.search_similar_jobs

### 5) Evidence Policy (Execution-time)

low-risk: evidence on failure؛ medium-risk: evidence on failure + sampling؛ high-risk: evidence always + confirmation record.

### 6) Adapter Coverage Matrix (MVP)

web_rpa: all web.*; molbot(web): subset or full (depending on tool availability); eye: only eye.*; hitl: only human.*.

### 7) Acceptance Criteria (MVP)

All MVP capabilities must have fixed schema and standard error codes; high-risk must be gated; web.detect_apply_entry must be recoverable so vision/human can help; each capability must produce at least one observation ref.

---

## Part 2 — Capability Catalog (Revised with JD↔Resume Matching)

**Version:** v1.1 (2026-01-31)

### 1) Core Principle for Job Apply

No application is performed unless:

- JD has been extracted (structured + refs)
- Candidate profile (resume) exists
- Matching has been done
- Brain's policy decision is one of: **apply**, **skip**, **review** (needs human review)

This gate prevents the system from applying "blindly".

### 2) Capability Schema (Conceptual)

Each capability includes: capability_id, purpose, inputs, outputs, preconditions, risk_level (low/medium/high), evidence_required (none/on_failure/always), supported_adapters, idempotency, timeouts, common_error_codes.

### 3) End-to-End MVP Flow (Canonical)

**Flow:** Search → Extract JD → Match → Decide → Apply

1. **profile.ingest_resume** (once per session / on resume update)
2. **web.search_jobs**
3. loop روی jobها:
   - web.open_job_post
   - web.extract_job_post
   - **ml.match_job_to_profile**
   - **agent.decide_apply_or_skip**
   - اگر apply:
     - web.detect_apply_entry
     - web.start_application_flow
     - web.extract_application_form
     - web.fill_application_form
     - web.validate_form_ready
     - human.confirm (برای high-risk)
     - web.upload_file (اگر لازم)
     - human.confirm
     - web.submit_application

### 4) MVP Capabilities (Revised)

#### A) Candidate Profile (Resume Ingestion)

**1) profile.ingest_resume (Low/Medium risk – data sensitive)**

- Purpose: تبدیل رزومه به Candidate Profile ساخت‌یافته
- Inputs: resume_file_ref (PDF/DOCX), source_hint? (linkedin/manual)
- Outputs: candidate_profile_ref
- Evidence: on_failure (و در حالت debug)
- Adapters: ml_ai_service (local OCR/VLM/LLM), (future) external OCR
- Notes (PII): eventها فقط candidate_profile_ref را حمل کنند؛ متن خام رزومه در event ذخیره نشود
- Common Errors: INVALID_FILE, OCR_FAILED, PARSE_FAILED

#### B) Job Discovery & JD Extraction (Web)

**2) web.open_page (Low)** — Inputs: url, wait_until?. Outputs: page_signature, final_url. Evidence: on_failure. Adapters: web_rpa, molbot(web). Errors: NAVIGATION_FAILED, TIMEOUT.

**3) web.search_jobs (Low)** — Inputs: keywords[], location?, filters?. Outputs: job_results_ref (list of job cards/links). Evidence: on_failure. Adapters: web_rpa, molbot(web).

**4) web.open_job_post (Low)** — Inputs: job_ref یا url. Outputs: job_post_ref. Evidence: on_failure. Adapters: web_rpa, molbot(web).

**5) web.extract_job_post (Low)** — Purpose: استخراج structured JD + metadata. Inputs: fields?. Outputs: jd_text_ref، job_struct_ref (title/company/location/seniority/requirements refs)، apply_method_hint (greenhouse/lever/custom). Evidence: on_failure. Adapters: web_rpa, molbot(web). Errors: PARSE_FAILED, DOM_MISSING.

#### C) JD ↔ Resume Matching (Decision Backbone)

**6) ml.match_job_to_profile (Medium — decision-critical)**

- **Model:** LLM محلی (مثلاً Qwen2.5-7B یا Dorna2-Llama3.1-8B) — جزئیات در [Runtime Model Stack](runtime-models.md).
- Purpose: محاسبه سازگاری JD با پروفایل
- Inputs: candidate_profile_ref، jd_text_ref، job_struct_ref?، constraints?: remote/location، seniority، must_have_skills[]، exclude_keywords[]، visa_required_policy (optional)
- Outputs: match_score (0..100)، match_label (strong/medium/weak)، evidence_ref: matched_skills[]، missing_skills[]، seniority_fit_notes، red_flags[]
- Evidence: always (چون explainability مهم است، ولی payload در evidence_ref)
- Adapters: ml_ai_service (local LLM), (future) vector search + LLM
- Common Errors: MODEL_UNAVAILABLE, TIMEOUT, INVALID_PROFILE

**7) agent.decide_apply_or_skip (Low — policy application)**

- Purpose: اعمال policy روی خروجی match و تولید تصمیم اجرایی
- Inputs: match_score، match_label، evidence_ref، policies_ref (active policies)
- Outputs: decision (apply/skip/review)، decision_reason_ref، risk_flags[]
- Evidence: none (refs کافی است)
- Notes: **review** یعنی human باید job را تایید کند قبل از ورود به apply flow
- **پالیسی‌های MVP پیشنهادی:** min_match_score_to_apply = 75؛ review_band = 60..74؛ auto_skip_below = 60؛ auto_skip_if_red_flag (مثلاً relocation impossible)

#### D) Apply Entry & Form Execution (Web)

**8) web.detect_apply_entry (Low, recoverable)** — Inputs: ui_ref_hint? (apply_button). Outputs: {apply_entry_ui_ref_id, confidence}. Evidence: on_failure. Errors: UI_NOT_FOUND (recoverable=true). Adapters: web_rpa, molbot(web).

**9) web.start_application_flow (Low)** — Inputs: apply_entry_ui_ref_id. Outputs: application_flow_signature. Evidence: on_failure.

**10) web.extract_application_form (Low)** — Outputs: form_schema_ref. Evidence: on_failure.

**11) web.fill_application_form (Medium — PII sensitive)** — Inputs: form_schema_ref, profile_ref, field_overrides?. Outputs: {filled_fields_count, skipped_fields}. Evidence: on_failure. Notes: مقادیر PII در event نیاید.

**12) web.validate_form_ready (Low)** — Outputs: {is_ready, missing_fields[], warnings[]}. Evidence: on_failure.

#### E) High-Risk Actions (Gated)

**13) human.confirm (Gate primitive)** — Purpose: گرفتن تایید انسانی برای action پرریسک. Inputs: action_summary_ref (دامنه/کار/خلاصه). Outputs: confirmation_token. Adapters: HITL UI.

**14) web.upload_file (High — gated)** — Inputs: file_ref, target_ui_ref_id, confirmation_token, idempotency_key. Outputs: {upload_status, detected_filename?}. Evidence: always. Errors: SAFETY_BLOCKED, UI_NOT_FOUND, TIMEOUT.

**15) web.submit_application (High — gated)** — Inputs: confirmation_token, idempotency_key. Outputs: {submit_status, receipt_ref?}. Evidence: always. Errors: SAFETY_BLOCKED, BLOCKER_DETECTED, TIMEOUT.

#### F) Recovery & Blockers (Cross-cutting)

**16) web.detect_blockers (Low)** — Outputs: blockers[] (captcha/login_wall/consent_overlay). If captcha → policy: require_human.

**17) eye.locate_ui_element (Fallback)** — Inputs: screenshot_ref, semantic_label. Outputs: {bbox, confidence, ui_ref_patch_ref?}. Used when: UI_NOT_FOUND recoverable.

### 5) Artifacts Added by This Revision

**New Artifact Types:** candidate_profile (versioned)، match_evidence (explainability).

**Event Model Impact:** بدون event جدید هم کار می‌کند: match نتیجه‌اش در hand.execution برای capability ml.match_job_to_profile ثبت می‌شود؛ evidence در artifact store و فقط ref در event.

### 6) Acceptance Criteria (MVP with Matching)

- سیستم قبل از هر apply تصمیم apply/skip/review تولید کند
- زیر آستانه match هیچ وقت وارد web.detect_apply_entry نشود
- band وسط به review انسانی برود (اختیاری ولی توصیه‌شده)
- تمام تصمیم‌ها explainable باشند (evidence_ref)
- high-risk actions همچنان gated باشند

### 7) Roadmap Hooks (MLOps / آینده)

- ml.rank_jobs_by_relevance (batch ranking روی results_ref)
- store.upsert_job_post_embeddings (vector store)
- ml.calibrate_thresholds_from_outcomes (پس از جمع شدن داده)
- ml.suggest_resume_tweaks_for_jd (tailoring suggestions)
- ml.generate_cover_letter (gated if auto-submit)
- analytics.track_outcome (applied → interview/reject/no_response)

---

## خلاصه تفاوت نسخهٔ اصلاح‌شده (JD↔Resume Matching)

| جنبه | نسخهٔ MVP (Part 1) | نسخهٔ اصلاح‌شده (Part 2) |
|------|---------------------|---------------------------|
| **Flow** | search → open → extract → detect_apply → … | search → extract JD → **match** → **decide apply/skip/review** → (اگر apply) detect_apply → … |
| **Capabilities جدید** | — | profile.ingest_resume، ml.match_job_to_profile، agent.decide_apply_or_skip |
| **Artifacts جدید** | — | candidate_profile، match_evidence |
| **Policy** | high-risk gates | + min_match_score_to_apply، review_band، auto_skip_below، auto_skip_if_red_flag |
| **گیت اپلای** | فقط human confirm برای submit/upload | هیچ اپلایی بدون match + تصمیم apply/skip/review انجام نمی‌شود |
