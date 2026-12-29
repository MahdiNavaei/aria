# Redaction Policy

## What Was Added
- `src/aria/core/teacher_judge/redaction.py`
  - `OutboundRedactor`, `OutboundRedactionPolicy`
  - Secret/PII scrubbing for tokens, emails, phones, basic addresses
  - Forbidden raw fields replacement (`raw_html`, `resume_text`, `page_content`, ...)
  - Payload size guard with truncation + digest summary

## Applied In Code
- Teacher request builder: `build_teacher_request(...)`
- Judge request builder: `build_judge_request(...)`
- Judge adapter call payload redaction before external model invocation

## Contract Guarantee
- Outbound Teacher/Judge payloads avoid raw sensitive blobs and prefer digest/pointer form.

## How To Run Tests
```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest -q tests/unit/teacher_judge/test_adapters_redaction.py
```
