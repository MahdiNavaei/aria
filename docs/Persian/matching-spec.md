---
title: "Matching Specification — JD↔Resume Matching"
version: v1
date: "2026-02-02"
---

# Matching Specification

این سند جزئیات فنی **matching بین Job Description و Resume** را تعریف می‌کند: لایه‌های scoring، آستانه‌ها، ساختار evidence، و policyهای تصمیم‌گیری.

**مرجع قابلیت‌ها:** [capability-catalog.md](capability-catalog.md) — `ml.match_job_to_profile`, `profile.ingest_resume`, `agent.decide_apply_or_skip`

---

## 1) هدف و اهمیت

**چرا Matching مهم است؟**
- جلوگیری از اپلای کورکورانه به شغل‌های نامناسب
- صرفه‌جویی در وقت کاربر و سیستم
- افزایش نرخ موفقیت (interview rate)
- ارائهٔ دلیل (explainability) برای هر تصمیم

**اصل کلیدی:**
> هیچ اپلایی بدون تصمیم صریح (apply/skip/review) انجام نمی‌شود.

---

## 2) Scoring Architecture (معماری امتیازدهی)

### 2.1 لایه‌های Scoring

```
┌─────────────────────────────────────────────────────────────┐
│                    Layer 1: Hard Filters                    │
│  (blocker checks — pass/fail)                               │
│  - Location eligibility                                     │
│  - Visa/work authorization                                  │
│  - Seniority level match                                    │
│  - Must-have skills (explicit requirements)                 │
└─────────────────────────────────────────────────────────────┘
                              ↓
                    if all pass, continue
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                 Layer 2: Overlap Scoring                    │
│  (quantitative — 0-100 score)                               │
│  - Skills overlap (required vs candidate)                   │
│  - Experience years alignment                               │
│  - Education match                                          │
│  - Industry/domain relevance                                │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│              Layer 3: LLM Justification                     │
│  (qualitative — reasoning + red flags)                      │
│  - Contextual fit analysis                                  │
│  - Culture/values alignment hints                           │
│  - Red flag detection                                       │
│  - Confidence adjustment                                    │
└─────────────────────────────────────────────────────────────┘
                              ↓
                    Final Score + Evidence
```

### 2.2 Layer 1: Hard Filters (فیلترهای سخت)

**هدف:** حذف شغل‌هایی که اصلاً امکان اپلای ندارند.

| Filter | Type | Logic | Outcome |
|--------|------|-------|---------|
| **Location** | geo | `job.location in candidate.acceptable_locations OR job.remote == true` | pass/fail |
| **Visa/Work Auth** | legal | `job.requires_sponsorship AND NOT candidate.needs_sponsorship` | pass/fail |
| **Seniority** | level | `job.seniority in candidate.acceptable_levels` | pass/fail |
| **Must-Have Skills** | skills | `job.required_skills ∩ candidate.skills >= threshold` | pass/fail |
| **Exclude Keywords** | negative | `job.description NOT contains candidate.exclude_keywords` | pass/fail |

**خروجی:**
```yaml
hard_filter_result:
  passed: true | false
  failed_filters:
    - filter_name: "visa_requirement"
      reason: "Job requires work authorization, candidate needs sponsorship"
```

**Policy:** اگر هر filter fail شود → **auto_skip** (بدون نیاز به scoring بیشتر).

### 2.3 Layer 2: Overlap Scoring (امتیازدهی کمی)

**هدف:** محاسبهٔ شباهت بین JD و Resume.

#### 2.3.1 Skills Overlap Score (40% وزن)

```python
def calculate_skills_overlap(job_skills: list, candidate_skills: list) -> tuple[float, dict]:
    """
    محاسبهٔ همپوشانی مهارت‌ها
    """
    # Normalize (lowercase, remove duplicates)
    job_set = normalize_skills(job_skills)
    candidate_set = normalize_skills(candidate_skills)
    
    # Exact matches
    exact_matches = job_set & candidate_set
    
    # Semantic matches (using embedding similarity)
    semantic_matches = find_semantic_matches(
        job_set - exact_matches,
        candidate_set - exact_matches,
        threshold=0.85
    )
    
    # Calculate score
    total_required = len(job_set)
    matched = len(exact_matches) + len(semantic_matches)
    
    score = (matched / total_required) * 100 if total_required > 0 else 100
    
    evidence = {
        "exact_matches": list(exact_matches),
        "semantic_matches": semantic_matches,
        "missing_skills": list(job_set - exact_matches - set(semantic_matches.keys())),
        "extra_skills": list(candidate_set - exact_matches)
    }
    
    return score, evidence
```

#### 2.3.2 Experience Score (25% وزن)

```python
def calculate_experience_score(job_exp: dict, candidate_exp: dict) -> tuple[float, dict]:
    """
    تطابق سال‌های تجربه
    """
    required_min = job_exp.get("min_years", 0)
    required_max = job_exp.get("max_years", 99)
    candidate_years = candidate_exp.get("total_years", 0)
    
    if candidate_years < required_min:
        # Under-qualified
        gap = required_min - candidate_years
        score = max(0, 100 - (gap * 20))  # -20 per missing year
        fit = "under_qualified"
    elif candidate_years > required_max + 3:
        # Over-qualified
        gap = candidate_years - required_max
        score = max(60, 100 - (gap * 10))  # -10 per extra year, min 60
        fit = "over_qualified"
    else:
        score = 100
        fit = "good_fit"
    
    evidence = {
        "required_range": f"{required_min}-{required_max} years",
        "candidate_years": candidate_years,
        "fit": fit
    }
    
    return score, evidence
```

#### 2.3.3 Education Score (15% وزن)

```python
EDUCATION_LEVELS = {
    "phd": 5,
    "masters": 4,
    "bachelors": 3,
    "associate": 2,
    "high_school": 1,
    "none": 0
}

def calculate_education_score(job_edu: dict, candidate_edu: dict) -> tuple[float, dict]:
    required_level = EDUCATION_LEVELS.get(job_edu.get("min_level", "none"), 0)
    candidate_level = EDUCATION_LEVELS.get(candidate_edu.get("highest_level", "none"), 0)
    
    required_field = job_edu.get("preferred_field", "")
    candidate_field = candidate_edu.get("field", "")
    
    # Level match
    if candidate_level >= required_level:
        level_score = 100
    else:
        level_score = max(0, 100 - ((required_level - candidate_level) * 25))
    
    # Field match (bonus/penalty)
    field_bonus = 10 if field_matches(required_field, candidate_field) else 0
    
    score = min(100, level_score + field_bonus)
    
    evidence = {
        "required_level": job_edu.get("min_level", "none"),
        "candidate_level": candidate_edu.get("highest_level", "none"),
        "field_match": field_matches(required_field, candidate_field)
    }
    
    return score, evidence
```

#### 2.3.4 Domain/Industry Score (20% وزن)

```python
def calculate_domain_score(job_domain: str, candidate_domains: list) -> tuple[float, dict]:
    """
    تطابق حوزه/صنعت
    """
    if not job_domain:
        return 100, {"note": "No specific domain required"}
    
    # Exact match
    if job_domain.lower() in [d.lower() for d in candidate_domains]:
        return 100, {"match_type": "exact", "matched_domain": job_domain}
    
    # Related domain (using predefined mappings)
    related = find_related_domains(job_domain, candidate_domains)
    if related:
        return 80, {"match_type": "related", "related_domains": related}
    
    # Transferable skills check
    transferable = check_transferable(job_domain, candidate_domains)
    if transferable:
        return 60, {"match_type": "transferable", "reason": transferable}
    
    return 40, {"match_type": "no_match", "job_domain": job_domain}
```

#### 2.3.5 Weighted Final Score

```python
def calculate_overlap_score(
    skills_score: float,
    experience_score: float,
    education_score: float,
    domain_score: float
) -> float:
    """
    محاسبهٔ امتیاز نهایی با وزن‌دهی
    """
    weights = {
        "skills": 0.40,
        "experience": 0.25,
        "education": 0.15,
        "domain": 0.20
    }
    
    final_score = (
        skills_score * weights["skills"] +
        experience_score * weights["experience"] +
        education_score * weights["education"] +
        domain_score * weights["domain"]
    )
    
    return round(final_score, 1)
```

### 2.4 Layer 3: LLM Justification (توجیه LLM)

**هدف:** تحلیل کیفی و تشخیص red flags.

#### 2.4.1 LLM Prompt Template

```
You are analyzing a job-candidate match. Be objective and concise.

## Job Description Summary:
{jd_summary}

## Candidate Profile Summary:
{profile_summary}

## Quantitative Scores:
- Skills overlap: {skills_score}%
- Experience fit: {experience_score}%
- Education match: {education_score}%
- Domain relevance: {domain_score}%
- Weighted total: {total_score}%

## Analysis Tasks:
1. **Contextual Fit**: Beyond raw numbers, how well does this candidate fit?
2. **Red Flags**: Any concerns (over-qualification, career change, gaps)?
3. **Confidence**: How confident are you in the quantitative score? (adjust ±10 max)
4. **Summary**: One sentence recommendation.

## Output Format (JSON):
{
  "contextual_fit": "strong|moderate|weak",
  "confidence_adjustment": -10 to +10,
  "red_flags": ["flag1", "flag2"],
  "strengths": ["strength1", "strength2"],
  "summary": "..."
}
```

#### 2.4.2 Red Flag Detection

| Red Flag | Detection Logic | Impact |
|----------|-----------------|--------|
| **Over-qualification** | candidate_years > job_max + 5 | -5 to score |
| **Career Change** | domain mismatch + recent pivot | -10 to score |
| **Employment Gap** | gap > 1 year unexplained | flag only |
| **Location Mismatch** | remote preferred but job on-site | flag only |
| **Salary Expectation** | if available, mismatch > 20% | flag only |

#### 2.4.3 Final Score Adjustment

```python
def apply_llm_adjustment(
    overlap_score: float,
    llm_result: dict
) -> tuple[float, str]:
    adjustment = llm_result.get("confidence_adjustment", 0)
    adjustment = max(-10, min(10, adjustment))  # clamp to ±10
    
    final_score = overlap_score + adjustment
    final_score = max(0, min(100, final_score))  # clamp to 0-100
    
    # Determine label
    if final_score >= 75:
        label = "strong"
    elif final_score >= 60:
        label = "medium"
    else:
        label = "weak"
    
    return final_score, label
```

---

## 3) Evidence Schema

**هدف:** ذخیرهٔ دلایل match برای transparency و learning.

### 3.1 Match Evidence Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://workfinder.local/schemas/match-evidence.schema.json",
  "title": "MatchEvidence",
  "type": "object",
  "required": ["evidence_id", "job_ref", "profile_ref", "final_score", "label"],
  "properties": {
    "evidence_id": { "type": "string" },
    "job_ref": { "type": "string" },
    "profile_ref": { "type": "string" },
    "timestamp": { "type": "string", "format": "date-time" },
    "final_score": { "type": "number", "minimum": 0, "maximum": 100 },
    "label": { "type": "string", "enum": ["strong", "medium", "weak"] },
    "hard_filters": {
      "type": "object",
      "properties": {
        "passed": { "type": "boolean" },
        "failed_filters": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "filter_name": { "type": "string" },
              "reason": { "type": "string" }
            }
          }
        }
      }
    },
    "overlap_scores": {
      "type": "object",
      "properties": {
        "skills": {
          "type": "object",
          "properties": {
            "score": { "type": "number" },
            "exact_matches": { "type": "array", "items": { "type": "string" } },
            "semantic_matches": { "type": "object" },
            "missing_skills": { "type": "array", "items": { "type": "string" } }
          }
        },
        "experience": {
          "type": "object",
          "properties": {
            "score": { "type": "number" },
            "required_range": { "type": "string" },
            "candidate_years": { "type": "number" },
            "fit": { "type": "string" }
          }
        },
        "education": {
          "type": "object",
          "properties": {
            "score": { "type": "number" },
            "required_level": { "type": "string" },
            "candidate_level": { "type": "string" },
            "field_match": { "type": "boolean" }
          }
        },
        "domain": {
          "type": "object",
          "properties": {
            "score": { "type": "number" },
            "match_type": { "type": "string" }
          }
        },
        "weighted_total": { "type": "number" }
      }
    },
    "llm_analysis": {
      "type": "object",
      "properties": {
        "model_id": { "type": "string" },
        "contextual_fit": { "type": "string" },
        "confidence_adjustment": { "type": "number" },
        "red_flags": { "type": "array", "items": { "type": "string" } },
        "strengths": { "type": "array", "items": { "type": "string" } },
        "summary": { "type": "string" }
      }
    },
    "decision": {
      "type": "object",
      "properties": {
        "action": { "type": "string", "enum": ["apply", "skip", "review"] },
        "reason": { "type": "string" },
        "policy_triggered": { "type": "string" }
      }
    }
  }
}
```

### 3.2 نمونه Evidence

```yaml
evidence_id: match_ev_20260202_001
job_ref: jd_ref_techcorp_12345
profile_ref: profile_candidate_john_doe
timestamp: "2026-02-02T09:30:10Z"
final_score: 82
label: strong

hard_filters:
  passed: true
  failed_filters: []

overlap_scores:
  skills:
    score: 85
    exact_matches:
      - Python
      - Django
      - PostgreSQL
      - REST API
    semantic_matches:
      FastAPI: "similar to Django REST"
      Redis: "related to caching"
    missing_skills:
      - Kubernetes
      - GraphQL
  experience:
    score: 100
    required_range: "3-5 years"
    candidate_years: 4
    fit: good_fit
  education:
    score: 100
    required_level: bachelors
    candidate_level: masters
    field_match: true
  domain:
    score: 80
    match_type: related
    related_domains:
      - "SaaS"
      - "B2B"
  weighted_total: 88.5

llm_analysis:
  model_id: aria-brain  # qwen3-7b-instruct
  contextual_fit: strong
  confidence_adjustment: -6
  red_flags: []
  strengths:
    - "Strong backend experience"
    - "Relevant tech stack"
    - "Growth trajectory aligned"
  summary: "Strong candidate with relevant experience. Minor gap in Kubernetes can be learned."

decision:
  action: apply
  reason: "Score 82 >= threshold 75"
  policy_triggered: null
```

---

## 4) Thresholds & Policies (آستانه‌ها و سیاست‌ها)

### 4.1 Default Thresholds

| Threshold | Value | Description |
|-----------|-------|-------------|
| `MIN_SCORE_TO_APPLY` | 75 | حداقل امتیاز برای اپلای خودکار |
| `REVIEW_BAND_LOW` | 60 | شروع باند بررسی انسانی |
| `REVIEW_BAND_HIGH` | 74 | پایان باند بررسی انسانی |
| `AUTO_SKIP_BELOW` | 60 | زیر این امتیاز = skip خودکار |
| `HARD_FILTER_OVERRIDE` | false | آیا می‌توان filter fail را override کرد |

### 4.2 Decision Matrix

| Score Range | Label | Action | Human Required |
|-------------|-------|--------|----------------|
| 75–100 | strong | apply | ❌ (برای submit هنوز لازم) |
| 60–74 | medium | review | ✅ |
| 0–59 | weak | skip | ❌ |
| Hard filter fail | N/A | skip | ❌ |

### 4.3 Policy Integration

```yaml
# Policy: Auto-apply for strong matches
policy_id: policy_auto_apply_strong
conditions:
  - type: match_score_above
    value: 75
  - type: state_check
    expression: "$.hard_filters.passed == true"
actions:
  - type: set_flag
    parameters:
      flag: decision
      value: apply

# Policy: Review band
policy_id: policy_review_band
conditions:
  - type: match_score_above
    value: 60
  - type: match_score_below
    value: 75
actions:
  - type: set_flag
    parameters:
      flag: decision
      value: review
  - type: require_human
    parameters:
      confirmation_type: review
    message: "Match score in review band. Please review before apply."

# Policy: Auto-skip weak matches
policy_id: policy_skip_weak
conditions:
  - type: match_score_below
    value: 60
actions:
  - type: set_flag
    parameters:
      flag: decision
      value: skip
  - type: log_warning
    parameters:
      reason: "Low match score"

# Policy: Skip on red flag
policy_id: policy_skip_red_flag
priority: 800
conditions:
  - type: state_check
    expression: "$.llm_analysis.red_flags contains 'relocation_impossible'"
actions:
  - type: set_flag
    parameters:
      flag: decision
      value: skip
  - type: log_warning
    parameters:
      reason: "Red flag: relocation impossible"
```

---

## 5) Candidate Profile Schema

### 5.1 Profile Structure

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://workfinder.local/schemas/candidate-profile.schema.json",
  "title": "CandidateProfile",
  "type": "object",
  "required": ["profile_id", "name", "skills"],
  "properties": {
    "profile_id": { "type": "string" },
    "version": { "type": "string" },
    "created_at": { "type": "string", "format": "date-time" },
    "updated_at": { "type": "string", "format": "date-time" },
    "source": { "type": "string", "enum": ["resume_parse", "linkedin", "manual"] },
    "name": { "type": "string" },
    "email": { "type": "string", "format": "email" },
    "phone": { "type": "string" },
    "location": {
      "type": "object",
      "properties": {
        "city": { "type": "string" },
        "country": { "type": "string" },
        "willing_to_relocate": { "type": "boolean" },
        "acceptable_locations": { "type": "array", "items": { "type": "string" } },
        "remote_preference": { "type": "string", "enum": ["remote_only", "hybrid", "on_site", "flexible"] }
      }
    },
    "skills": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "name": { "type": "string" },
          "level": { "type": "string", "enum": ["beginner", "intermediate", "advanced", "expert"] },
          "years": { "type": "number" },
          "category": { "type": "string" }
        }
      }
    },
    "experience": {
      "type": "object",
      "properties": {
        "total_years": { "type": "number" },
        "positions": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "title": { "type": "string" },
              "company": { "type": "string" },
              "start_date": { "type": "string" },
              "end_date": { "type": "string" },
              "current": { "type": "boolean" },
              "description": { "type": "string" },
              "skills_used": { "type": "array", "items": { "type": "string" } }
            }
          }
        }
      }
    },
    "education": {
      "type": "object",
      "properties": {
        "highest_level": { "type": "string" },
        "field": { "type": "string" },
        "degrees": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "level": { "type": "string" },
              "field": { "type": "string" },
              "institution": { "type": "string" },
              "year": { "type": "integer" }
            }
          }
        }
      }
    },
    "preferences": {
      "type": "object",
      "properties": {
        "acceptable_seniority_levels": {
          "type": "array",
          "items": { "type": "string" }
        },
        "salary_expectation": {
          "type": "object",
          "properties": {
            "min": { "type": "number" },
            "max": { "type": "number" },
            "currency": { "type": "string" }
          }
        },
        "exclude_keywords": {
          "type": "array",
          "items": { "type": "string" }
        },
        "preferred_industries": {
          "type": "array",
          "items": { "type": "string" }
        },
        "needs_sponsorship": { "type": "boolean" }
      }
    },
    "resume_file_ref": { "type": "string" },
    "cover_letter_template": { "type": "string" }
  }
}
```

---

## 6) JD Extraction Schema

### 6.1 Extracted JD Structure

```yaml
jd_ref: jd_ref_techcorp_12345
extracted_at: "2026-02-02T09:29:55Z"
source_url: "https://boards.greenhouse.io/techcorp/jobs/12345"

title: "Senior Backend Engineer"
company: "TechCorp"
location:
  city: "San Francisco"
  country: "USA"
  remote: true
  hybrid_allowed: true

seniority: "senior"  # junior, mid, senior, lead, principal

experience_required:
  min_years: 3
  max_years: 7

education_required:
  min_level: "bachelors"
  preferred_field: "Computer Science"

skills:
  required:
    - Python
    - Django
    - PostgreSQL
    - REST API
    - Git
  preferred:
    - Kubernetes
    - GraphQL
    - AWS
    - Redis

responsibilities:
  - "Design and implement backend services"
  - "Mentor junior engineers"
  - "Participate in code reviews"

requirements_text_ref: "artifact_jd_requirements_techcorp_12345"

salary_range:
  min: 150000
  max: 200000
  currency: "USD"

benefits:
  - "Health insurance"
  - "401k matching"
  - "Unlimited PTO"

visa_sponsorship: false
apply_method: "greenhouse_form"
apply_url: "https://boards.greenhouse.io/techcorp/jobs/12345/apply"
```

---

## 7) End-to-End Flow

```
1. profile.ingest_resume
   ├── Input: resume_file_ref (PDF/DOCX)
   ├── Process: OCR/parse → extract structured data
   └── Output: candidate_profile_ref

2. web.extract_job_post
   ├── Input: job_url
   ├── Process: DOM extraction → LLM structuring
   └── Output: jd_text_ref, job_struct_ref

3. ml.match_job_to_profile
   ├── Input: candidate_profile_ref, jd_text_ref, job_struct_ref
   ├── Process:
   │   ├── Layer 1: Hard filters
   │   ├── Layer 2: Overlap scoring
   │   └── Layer 3: LLM justification
   └── Output: match_score, match_label, evidence_ref

4. agent.decide_apply_or_skip
   ├── Input: match_score, match_label, evidence_ref, policies_ref
   ├── Process: Policy evaluation
   └── Output: decision (apply/skip/review), decision_reason_ref

5. if decision == "apply":
   └── Continue to web.detect_apply_entry → ... → web.submit_application

   if decision == "review":
   └── Wait for human.confirm → then apply or skip

   if decision == "skip":
   └── Log and move to next job
```

---

## 8) Calibration & Learning (کالیبراسیون و یادگیری)

### 8.1 Outcome Tracking

برای بهبود matching، نتایج واقعی را ردیابی کن:

| Metric | How to Measure |
|--------|----------------|
| **Interview Rate** | applied → interview callback |
| **Offer Rate** | interview → offer |
| **False Positive** | high score → rejected early |
| **False Negative** | low score → would have been good fit |

### 8.2 Threshold Tuning

```python
def calibrate_thresholds(outcomes: list[MatchOutcome]) -> dict:
    """
    بر اساس نتایج واقعی، آستانه‌ها را تنظیم کن
    """
    # Calculate precision/recall for current thresholds
    current_precision = calculate_precision(outcomes, threshold=75)
    current_recall = calculate_recall(outcomes, threshold=75)
    
    # Find optimal threshold (maximize F1)
    best_threshold = find_optimal_threshold(outcomes)
    
    return {
        "recommended_apply_threshold": best_threshold,
        "current_precision": current_precision,
        "current_recall": current_recall
    }
```

### 8.3 Model Improvement Hooks

- **Feedback Loop:** اگر کاربر override کرد (skip یک strong match یا apply یک weak match)، این signal برای fine-tune.
- **A/B Testing:** می‌توان دو مدل matching را مقایسه کرد.
- **Embedding Update:** با داده‌های جدید، skill embeddings را به‌روز کن.

---

## 9) وابستگی به سندهای دیگر

- **Capability Catalog:** [capability-catalog.md](capability-catalog.md) — `ml.match_job_to_profile`
- **Contracts & Schemas:** [contracts-and-schemas.md](contracts-and-schemas.md) — Policy schema
- **Learning Loop:** [learning-loop.md](learning-loop.md) — outcome tracking
- **Outcome Tracking:** [outcome-tracking.md](outcome-tracking.md) — metrics

---

**خلاصه:**

> Matching سه لایه دارد: **Hard Filters** (pass/fail) → **Overlap Scoring** (0-100) → **LLM Justification** (adjust ±10). نتیجه: **apply** (≥75), **review** (60-74), یا **skip** (<60). همه چیز با **evidence** ذخیره می‌شود.
