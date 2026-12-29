# Phase 07 Scenario 01 — Indeed

- ARIA manifest: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/scenario-01-indeed/runtime/scenario1_manifest.json`
- Verifier result: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/scenario-01-indeed/verify/verify_indeed_result.json`
- Independent Playwright evidence: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/scenario-01-indeed/playwright-skill/.playwright-cli/`

## Verdict
- ARIA: `FAIL`
- Zero-trust verifier: `FAIL`

## Teacher/Agent Dialogue Summary
- `TRACE_GAP` (runtime artifacts do not persist teacher-agent transcript)

## Verifier Snapshot
```json
{
  "scenario": "phase7_scenario1_indeed",
  "jobs_xlsx": "C:\\Users\\paran\\Desktop\\Jobs.xlsx",
  "screenshot": "C:\\Users\\paran\\Desktop\\Indeed_Application_Success.png",
  "checks": {
    "jobs_file_exists": true,
    "jobs_file_readable": true,
    "required_columns_exact": true,
    "required_columns_present": true,
    "exactly_10_rows": false,
    "sampled_links_count": 0,
    "sampled_links_http_200": 0,
    "sampled_links_blocked": 0,
    "sampled_links_title_match": 0,
    "sampled_links_company_match": 0,
    "success_screenshot_exists": false,
    "success_screenshot_visual_proof": false,
    "live_link_crosscheck_ok": false
  },
  "link_verification": [],
  "taxonomy": [
    "F-CAPTCHA-BLOCK",
    "F-AGENCY-DEADLOCK_OR_EARLY_TERMINATION",
    "F-STATE-LOSS_OR_NO_COMPLETION"
  ],
  "verdict": "FAIL",
  "jobs_stats": {
    "row_count": 0,
    "columns": [
      "Job Title",
      "Job Description (JD)",
      "Company Name",
      "Apply Link"
    ]
  },
  "screenshot_verification": {
    "path": "C:\\Users\\paran\\Desktop\\Indeed_Application_Success.png",
    "exists": false,
    "visual_proof_verified": false,
    "ocr_attempted": false,
    "ocr_available": false,
    "error": "missing_file"
  },
  "playwright_block_check": {
    "exists": true,
    "blocked_title_detected": true,
    "files": [
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\logs\\scenario1_aria_command_stdout.log",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\logs\\scenario1_playwright_skill_stdout.log",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\logs\\scenario1_verifier_stdout.log",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\runtime\\resume_germany_apply_scenario_report.json",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\runtime\\scenario1_indeed_aria_execution.log",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\runtime\\scenario1_manifest.json",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\verify\\verify_indeed_result.json",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli\\console-2026-02-23T23-22-30-282Z.log",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli\\console-2026-02-23T23-23-02-903Z.log",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli\\console-2026-02-23T23-23-24-490Z.log",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli\\console-2026-02-23T23-24-10-667Z.log",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli\\network-2026-02-23T23-24-17-928Z.log",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli\\page-2026-02-23T23-22-30-895Z.yml",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli\\page-2026-02-23T23-23-04-291Z.yml",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli\\page-2026-02-23T23-23-25-204Z.yml",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli\\page-2026-02-23T23-24-11-352Z.yml",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli\\page-2026-02-23T23-24-13-433Z.yml",
      "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli\\page-2026-02-23T23-24-15-963Z.png"
    ],
    "blocked_evidence_path": "Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\logs\\scenario1_aria_command_stdout.log"
  }
}
```

## Developer Actionability Block
```json
{
  "taxonomy_codes": [
    "F-CAPTCHA-BLOCK",
    "F-AGENCY-DEADLOCK_OR_EARLY_TERMINATION",
    "F-STATE-LOSS_OR_NO_COMPLETION"
  ],
  "exact_dom_or_payload_refs": {
    "playwright_dir": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli",
    "aria_stdout_log": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\logs\\scenario1_aria_command_stdout.log",
    "log_snippets": [
      {
        "line": 5,
        "text": "2026-02-24 02:51:38 [error    ] Job search failed              error=\"python-jobspy import failed: No module named 'jobspy'\""
      },
      {
        "line": 6,
        "text": "2026-02-24 02:51:38 [error    ] Job search failed              error=\"python-jobspy import failed: No module named 'jobspy'\""
      },
      {
        "line": 7,
        "text": "2026-02-24 02:51:38 [error    ] Job search failed              error=\"python-jobspy import failed: No module named 'jobspy'\""
      },
      {
        "line": 8,
        "text": "2026-02-24 02:51:38 [error    ] Job search failed              error=\"python-jobspy import failed: No module named 'jobspy'\""
      },
      {
        "line": 9,
        "text": "2026-02-24 02:51:38 [error    ] Job search failed              error=\"python-jobspy import failed: No module named 'jobspy'\""
      },
      {
        "line": 10,
        "text": "2026-02-24 02:51:38 [error    ] Job search failed              error=\"python-jobspy import failed: No module named 'jobspy'\""
      }
    ]
  },
  "last_3_messages_local_agent_remote_teacher": {
    "available": false,
    "reason": "scenario1 artifacts do not persist teacher-agent transcript"
  },
  "root_cause_hypothesis": "Anti-bot 403 triggers about:blank path; reverted URL canonicalizer crash compounds failure."
}
```
