---
title: "Outcome Tracking — ردیابی نتایج"
version: v1
date: "2026-02-02"
---

# Outcome Tracking

این سند سیستم **ردیابی نتایج** اپلای‌ها را تعریف می‌کند: از لحظهٔ apply تا interview/offer/reject. هدف: بهبود matching و calibration.

---

## 1) هدف و اهمیت

### 1.1 چرا Outcome Tracking؟

| هدف | توضیح |
|-----|--------|
| **Calibrate Matching** | فهمیدن آیا score بالا واقعاً به interview منجر می‌شود |
| **Detect False Positives** | شغل‌هایی که score بالا داشتند اما rejected شدند |
| **Detect False Negatives** | شغل‌هایی که skip شدند اما خوب بودند |
| **Improve Thresholds** | تنظیم آستانه‌ها بر اساس داده واقعی |
| **Track ROI** | چند اپلای به چند interview به چند offer |

### 1.2 فرمول کالیبراسیون

```
Precision = Interviews / Applications (with decision=apply)
Recall = Interviews / (Interviews + Missed Good Fits)

Goal: Maximize Precision while maintaining acceptable Recall
```

---

## 2) Outcome States

### 2.1 State Machine

```
                    ┌──────────────┐
                    │   Applied    │
                    └──────┬───────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
              ▼            ▼            ▼
       ┌──────────┐  ┌──────────┐  ┌──────────┐
       │ Rejected │  │ No Reply │  │ Interview│
       └──────────┘  └──────────┘  └─────┬────┘
                                         │
                           ┌─────────────┼─────────────┐
                           │             │             │
                           ▼             ▼             ▼
                    ┌──────────┐  ┌──────────┐  ┌──────────┐
                    │ Rejected │  │ On Hold  │  │  Offer   │
                    │ (Post-   │  │          │  │          │
                    │ Interview)│  └──────────┘  └─────┬────┘
                    └──────────┘                       │
                                         ┌─────────────┼─────────────┐
                                         │             │             │
                                         ▼             ▼             ▼
                                  ┌──────────┐  ┌──────────┐  ┌──────────┐
                                  │ Declined │  │ Accepted │  │ Expired  │
                                  └──────────┘  └──────────┘  └──────────┘
```

### 2.2 Outcome Definitions

| Outcome | Description | Indicates |
|---------|-------------|-----------|
| **applied** | اپلای ارسال شد | شروع tracking |
| **rejected_auto** | رد خودکار (ATS) | احتمالاً keyword mismatch |
| **rejected_human** | رد توسط recruiter | پروفایل مناسب نبود |
| **no_reply** | بعد از ۳۰ روز جواب نیامد | نامشخص |
| **interview_phone** | مصاحبه تلفنی | **موفقیت اولیه** |
| **interview_technical** | مصاحبه فنی | **موفقیت متوسط** |
| **interview_onsite** | مصاحبه حضوری/نهایی | **موفقیت بالا** |
| **offer** | پیشنهاد شغلی | **موفقیت کامل** |
| **offer_accepted** | پذیرش | هدف نهایی |
| **offer_declined** | رد پیشنهاد | موفق ولی match نبود |

---

## 3) Data Model

### 3.1 Application Outcome Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://workfinder.local/schemas/application-outcome.schema.json",
  "title": "ApplicationOutcome",
  "type": "object",
  "required": ["outcome_id", "application_id", "status"],
  "properties": {
    "outcome_id": {
      "type": "string",
      "pattern": "^outcome_[a-z0-9]+$"
    },
    "application_id": {
      "type": "string",
      "description": "لینک به execution trace که اپلای انجام شد"
    },
    "job_ref": {
      "type": "string"
    },
    "profile_ref": {
      "type": "string"
    },
    "status": {
      "type": "string",
      "enum": [
        "applied",
        "rejected_auto",
        "rejected_human",
        "no_reply",
        "interview_phone",
        "interview_technical",
        "interview_onsite",
        "offer",
        "offer_accepted",
        "offer_declined",
        "withdrawn"
      ]
    },
    "status_history": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "status": { "type": "string" },
          "timestamp": { "type": "string", "format": "date-time" },
          "source": { "type": "string", "enum": ["manual", "email_parse", "calendar", "inferred"] },
          "notes": { "type": "string" }
        }
      }
    },
    "matching_data": {
      "type": "object",
      "properties": {
        "score_at_apply": { "type": "number" },
        "label_at_apply": { "type": "string" },
        "evidence_ref": { "type": "string" },
        "decision": { "type": "string", "enum": ["apply", "skip", "review"] }
      }
    },
    "timeline": {
      "type": "object",
      "properties": {
        "applied_at": { "type": "string", "format": "date-time" },
        "first_response_at": { "type": "string", "format": "date-time" },
        "interview_at": { "type": "string", "format": "date-time" },
        "offer_at": { "type": "string", "format": "date-time" },
        "resolved_at": { "type": "string", "format": "date-time" }
      }
    },
    "feedback": {
      "type": "object",
      "properties": {
        "rejection_reason": { "type": "string" },
        "user_notes": { "type": "string" },
        "would_apply_again": { "type": "boolean" }
      }
    }
  }
}
```

### 3.2 نمونه

```yaml
outcome_id: outcome_20260202_001
application_id: trace_JOB_APPLY_XYZ123
job_ref: jd_ref_techcorp_12345
profile_ref: profile_candidate_john_doe

status: interview_phone

status_history:
  - status: applied
    timestamp: "2026-02-02T10:00:00Z"
    source: manual
  - status: interview_phone
    timestamp: "2026-02-05T14:00:00Z"
    source: email_parse
    notes: "Received email: 'We'd like to schedule a call...'"

matching_data:
  score_at_apply: 82
  label_at_apply: strong
  evidence_ref: match_evidence_xyz
  decision: apply

timeline:
  applied_at: "2026-02-02T10:00:00Z"
  first_response_at: "2026-02-05T14:00:00Z"
  interview_at: "2026-02-07T15:00:00Z"

feedback:
  user_notes: "Good initial conversation"
```

---

## 4) Data Collection

### 4.1 Input Sources

| Source | Method | Automation Level |
|--------|--------|------------------|
| **Manual Input** | User updates status | Manual |
| **Email Parsing** | Parse inbox for keywords | Semi-auto |
| **Calendar** | Detect interview events | Semi-auto |
| **Job Site Scraping** | Check application status | Risky |
| **Inference** | No reply after 30 days | Auto |

### 4.2 Manual Update Interface

```python
# CLI
workfinder outcome update --application trace_XYZ --status interview_phone

# API
POST /api/outcomes
{
  "application_id": "trace_XYZ",
  "status": "interview_phone",
  "notes": "Scheduled for Feb 7"
}
```

### 4.3 Email Keyword Detection

```python
# Simple keyword-based detection
INTERVIEW_KEYWORDS = [
    "schedule a call",
    "phone screen",
    "interview",
    "speak with you",
    "meet the team"
]

REJECTION_KEYWORDS = [
    "unfortunately",
    "not moving forward",
    "decided to pursue",
    "other candidates"
]

def classify_email(subject: str, body: str) -> str | None:
    text = f"{subject} {body}".lower()
    
    for kw in INTERVIEW_KEYWORDS:
        if kw in text:
            return "interview_phone"
    
    for kw in REJECTION_KEYWORDS:
        if kw in text:
            return "rejected_human"
    
    return None
```

---

## 5) Analysis & Metrics

### 5.1 Funnel Metrics

```
Applications      │████████████████████████████████│ 100 (100%)
    ↓
First Response    │████████████████                │ 50  (50%)
    ↓
Interview         │████████                        │ 25  (25%)
    ↓
Offer             │████                            │ 10  (10%)
    ↓
Accepted          │██                              │ 5   (5%)
```

### 5.2 Score vs Outcome Analysis

```python
def analyze_score_effectiveness(outcomes: list[ApplicationOutcome]) -> dict:
    """
    تحلیل ارتباط بین match score و نتیجه
    """
    score_buckets = {
        "90-100": {"applied": 0, "interview": 0, "offer": 0},
        "80-89": {"applied": 0, "interview": 0, "offer": 0},
        "75-79": {"applied": 0, "interview": 0, "offer": 0},
        "60-74": {"applied": 0, "interview": 0, "offer": 0},  # review band
    }
    
    for outcome in outcomes:
        score = outcome.matching_data.score_at_apply
        bucket = get_bucket(score)
        
        score_buckets[bucket]["applied"] += 1
        
        if outcome.status.startswith("interview"):
            score_buckets[bucket]["interview"] += 1
        
        if outcome.status == "offer":
            score_buckets[bucket]["offer"] += 1
    
    # Calculate conversion rates
    for bucket, counts in score_buckets.items():
        counts["interview_rate"] = counts["interview"] / counts["applied"] if counts["applied"] > 0 else 0
        counts["offer_rate"] = counts["offer"] / counts["applied"] if counts["applied"] > 0 else 0
    
    return score_buckets
```

### 5.3 Expected Output

```yaml
score_analysis:
  "90-100":
    applied: 15
    interview: 8
    offer: 3
    interview_rate: 0.53
    offer_rate: 0.20
  
  "80-89":
    applied: 30
    interview: 12
    offer: 4
    interview_rate: 0.40
    offer_rate: 0.13
  
  "75-79":
    applied: 25
    interview: 7
    offer: 1
    interview_rate: 0.28
    offer_rate: 0.04
  
  "60-74":  # review band - human approved
    applied: 10
    interview: 2
    offer: 0
    interview_rate: 0.20
    offer_rate: 0.00

insights:
  - "Score 90+ has 2.6× interview rate vs 75-79"
  - "Review band (60-74) performs poorly - consider raising threshold"
  - "Recommended: increase MIN_SCORE_TO_APPLY from 75 to 80"
```

---

## 6) Calibration Actions

### 6.1 Threshold Adjustment

```python
def recommend_threshold_adjustment(analysis: dict) -> dict:
    """
    بر اساس داده، آستانه جدید پیشنهاد بده
    """
    # Find score bucket with acceptable interview rate (e.g., >30%)
    target_rate = 0.30
    
    for bucket in sorted(analysis.keys(), reverse=True):
        if analysis[bucket]["interview_rate"] >= target_rate:
            recommended_min = int(bucket.split("-")[0])
            break
    
    return {
        "current_threshold": 75,
        "recommended_threshold": recommended_min,
        "rationale": f"Scores below {recommended_min} have <{target_rate*100}% interview rate"
    }
```

### 6.2 Feature Importance

```python
def analyze_feature_importance(outcomes: list[ApplicationOutcome]) -> dict:
    """
    کدام ویژگی‌ها بیشتر با موفقیت ارتباط دارند؟
    """
    success_outcomes = [o for o in outcomes if o.status.startswith("interview")]
    fail_outcomes = [o for o in outcomes if o.status in ["rejected_auto", "rejected_human", "no_reply"]]
    
    features = {
        "skills_match_pct": [],
        "experience_fit": [],
        "education_match": [],
        "domain_relevance": []
    }
    
    # Compare feature distributions
    for outcome in success_outcomes:
        evidence = load_evidence(outcome.matching_data.evidence_ref)
        features["skills_match_pct"].append(("success", evidence.skills.score))
        # ... more features
    
    # Statistical analysis
    # ...
    
    return {
        "most_predictive": "skills_match_pct",
        "least_predictive": "education_match",
        "recommendation": "Weight skills higher in scoring"
    }
```

---

## 7) Reports

### 7.1 Weekly Summary

```
╔══════════════════════════════════════════════════════════════════╗
║            WorkFinder Weekly Outcome Report                      ║
║                     2026-02-01 to 2026-02-07                    ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  📊 Funnel This Week                                            ║
║  ───────────────────────────────────────────────────────────────║
║  Applications:     32                                           ║
║  Responses:        14  (44%)                                    ║
║  Interviews:        6  (19%)                                    ║
║  Offers:            1  (3%)                                     ║
║                                                                  ║
║  📈 Comparison to Last Week                                     ║
║  ───────────────────────────────────────────────────────────────║
║  Applications:     +8  (↑33%)                                   ║
║  Interview Rate:   +5% (↑)                                      ║
║  Avg Score:        81  (↑2)                                     ║
║                                                                  ║
║  🎯 Score Effectiveness                                         ║
║  ───────────────────────────────────────────────────────────────║
║  Score 85+:   40% interview rate ✅                             ║
║  Score 75-84: 25% interview rate ⚠️                             ║
║  Score <75:   10% interview rate ❌                             ║
║                                                                  ║
║  💡 Recommendation                                              ║
║  ───────────────────────────────────────────────────────────────║
║  Consider raising MIN_SCORE_TO_APPLY to 80                      ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
```

### 7.2 Monthly Trend

```
Interview Rate by Month
────────────────────────────────────────────────────────
Jan 2026:  ████████████████████  20%
Feb 2026:  ██████████████████████████  26%
Mar 2026:  ████████████████████████████████  32%
────────────────────────────────────────────────────────
                                              Improving →
```

---

## 8) Integration Points

### 8.1 با Matching

```python
# After outcome is recorded, feed back to matching
async def record_outcome(outcome: ApplicationOutcome):
    # Save outcome
    await save_outcome(outcome)
    
    # If interview, mark as positive signal
    if outcome.status.startswith("interview"):
        await learning_engine.record_positive_match(
            job_ref=outcome.job_ref,
            profile_ref=outcome.profile_ref,
            score=outcome.matching_data.score_at_apply
        )
    
    # If rejected_auto, potential false positive
    elif outcome.status == "rejected_auto":
        await learning_engine.record_false_positive(
            job_ref=outcome.job_ref,
            profile_ref=outcome.profile_ref,
            score=outcome.matching_data.score_at_apply
        )
```

### 8.2 با Learning Loop

| Outcome | Learning Signal |
|---------|-----------------|
| `interview_*` | Positive match — reinforce |
| `rejected_auto` | Potential false positive — investigate |
| `rejected_human` | Soft signal — may need profile improvement |
| `no_reply` | Ambiguous — don't use for learning |

---

## 9) Privacy Considerations

- Outcome data ممکن است PII داشته باشد (company names, interview notes)
- **Retention:** حداکثر ۱ سال، بعد anonymize
- **Export:** کاربر می‌تواند data خود را export کند
- **Deletion:** right to delete

---

## 10) وابستگی به سندهای دیگر

- **Matching Spec:** [matching-spec.md](matching-spec.md) — score و evidence
- **Learning Loop:** [learning-loop.md](learning-loop.md) — feedback loop
- **Event Model:** [event-model.md](event-model.md) — application events

---

**خلاصه:**

> ردیابی **applied → interview → offer** برای کالیبراسیون matching. تحلیل **score vs outcome** برای تنظیم آستانه‌ها. هدف: افزایش **interview rate** با حفظ volume.
