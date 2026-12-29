# Phase 07 Learning Retention & Repeat-Error Audit

- Learning retention artifact: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/shared/learning_retention_audit.json`
- Learning summary artifact: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/shared/learning_effectiveness_summary.json`

## Summary Snapshot
```json
{
  "error_signature": "phase7_s1_indeed_anti_bot_about_blank_crash",
  "first_seen_attempt": "phase7-baseline-existing",
  "post_feedback_attempts": 1,
  "recurrence_count": 1,
  "improved": false,
  "evidence_paths": [
    "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\runtime\\scenario1_manifest.json",
    "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\scenario-01-indeed\\runtime\\scenario1_manifest.json",
    "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-02-digikala\\runtime\\agent_learning_events.jsonl",
    "D:\\Projects\\WorkFinder\\data\\llm\\feedback\\web_agentic_feedback.jsonl"
  ],
  "verdict": "Inconclusive (external block + no controlled repeat for scenario2)"
}
```

## Detailed Snapshot
```json
{
  "run_id": "phase7-20260223T230754Z",
  "counts": {
    "runtime_lessons": 114,
    "agentic_feedback": 49,
    "negative_failure_memory": 40,
    "scenario2_runtime_learning_events": 1,
    "scenario2_matching_agentic_feedback_tail": 13
  },
  "files": {
    "runtime_lessons": "D:\\Projects\\WorkFinder\\data\\llm\\feedback\\web_agent_runtime_lessons.jsonl",
    "agentic_feedback": "D:\\Projects\\WorkFinder\\data\\llm\\feedback\\web_agentic_feedback.jsonl",
    "negative_failure_memory": "D:\\Projects\\WorkFinder\\data\\llm\\feedback\\negative_failure_memory.jsonl",
    "scenario2_runtime_events": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-02-digikala\\runtime\\agent_learning_events.jsonl"
  },
  "scenario1_recurrence": {
    "baseline_signature": {
      "error": "search failed: No usable non-linkedin jobs found across search strategies",
      "rows_written": 0,
      "screenshot_copied": false
    },
    "current_signature": {
      "error": "search failed: No usable non-linkedin jobs found across search strategies",
      "rows_written": 0,
      "screenshot_copied": false
    },
    "same_signature_recurred": true,
    "verdict": "No Improvement",
    "reason": "Compared prior exploratory Phase-07 Scenario-01 run with current formal run."
  },
  "scenario2_learning_persistence": {
    "runtime_event_written": true,
    "feedback_dataset_tail_match": true,
    "verdict": "Persisted but improvement not proven",
    "sample_feedback_entry": {
      "timestamp": "2026-02-25T23:30:37.411013+00:00",
      "scenario": "scenario_2_digikala_seller_offers_excel",
      "instruction": "لطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.",
      "success": false,
      "attempt_count": 7,
      "attempts": [
        {
          "attempt": 1,
          "capability": "web.navigate",
          "success": true,
          "error": "",
          "row_gain": 0,
          "total_rows": 0,
          "url": "https://www.digikala.com/",
          "duration_ms": 9306
        },
        {
          "attempt": 2,
          "capability": "web.agent",
          "success": false,
          "error": "phase7_test_web_agent_bridge_no_rows",
          "row_gain": 0,
          "total_rows": 0,
          "url": "https://www.digikala.com/product/dkp-20519609/%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-%D8%B3%D8%A7%D9%85%D8%B3%D9%88%D9%86%DA%AF-%D9%85%D8%AF%D9%84-galaxy-a17-4g-%D8%AF%D9%88-%D8%B3%DB%8C%D9%85-%DA%A9%D8%A7%D8%B1%D8%AA-%D8%B8%D8%B1%D9%81%DB%8C%D8%AA-256-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88-%D8%B1%D9%85-8-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88%DB%8C%D8%AA%D9%86%D8%A7%D9%85-%D8%A8%D9%87-%D9%87%D9%85%D8%B1%D8%A7%D9%87-%D8%B4%D8%A7%D8%B1%DA%98%D8%B1-25-%D9%88%D8%A7%D8%AA-%D8%B3%D8%A7%D9%85%D8%B3%D9%88%D9%86%DA%AF/",
          "duration_ms": 201435
        },
        {
          "attempt": 3,
          "capability": "web.navigate",
          "success": true,
          "error": "",
          "row_gain": 0,
          "total_rows": 0,
          "url": "https://www.digikala.com/",
          "duration_ms": 86
        },
        {
          "attempt": 4,
          "capability": "web.navigate",
          "success": true,
          "error": "",
          "row_gain": 0,
          "total_rows": 0,
          "url": "https://www.digikala.com/",
          "duration_ms": 36
        },
        {
          "attempt": 5,
          "capability": "web.navigate",
          "success": true,
          "error": "",
          "row_gain": 0,
          "total_rows": 0,
          "url": "https://www.digikala.com/",
          "duration_ms": 33
        },
        {
          "attempt": 6,
          "capability": "web.navigate",
          "success": true,
          "error": "",
          "row_gain": 0,
          "total_rows": 0,
          "url": "https://www.digikala.com/",
          "duration_ms": 34
        },
        {
          "attempt": 7,
          "capability": "web.agent",
          "success": false,
          "error": "phase7_test_web_agent_bridge_no_rows",
          "row_gain": 0,
          "total_rows": 0,
          "url": "https://www.digikala.com/product/dkp-20519609/%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-%D8%B3%D8%A7%D9%85%D8%B3%D9%88%D9%86%DA%AF-%D9%85%D8%AF%D9%84-galaxy-a17-4g-%D8%AF%D9%88-%D8%B3%DB%8C%D9%85-%DA%A9%D8%A7%D8%B1%D8%AA-%D8%B8%D8%B1%D9%81%DB%8C%D8%AA-256-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88-%D8%B1%D9%85-8-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88%DB%8C%D8%AA%D9%86%D8%A7%D9%85-%D8%A8%D9%87-%D9%87%D9%85%D8%B1%D8%A7%D9%87-%D8%B4%D8%A7%D8%B1%DA%98%D8%B1-25-%D9%88%D8%A7%D8%AA-%D8%B3%D8%A7%D9%85%D8%B3%D9%88%D9%86%DA%AF/",
          "duration_ms": 50
        }
      ],
      "row_count": 0,
      "rows": [],
      "extra": {
        "task_domain": "desktop",
        "target_product": "گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام",
        "verification": {
          "exists": true,
          "row_count": 0,
          "samsung_row_count": 0,
          "prices_valid": true,
          "seller_mode": false
        }
      }
    }
  }
}
```
