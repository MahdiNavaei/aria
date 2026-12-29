# QLoRA Data Hygiene

## Implemented
- Data hygiene pipeline exists in `src/aria/core/models/qlora_hygiene.py`.
- Trainable signal policy allows only safe personalization classes (`preference/style/tone/ui_choice/safe_pattern`).
- Sensitive signals are detected via:
  - sensitive key hints
  - PII detector (`aria.core.safety.pii_handler`)
  - regex patterns (email/phone/card/token/password style markers)
- Sensitive payloads are redacted before persistence.
- Classification tags are produced:
  - `preference`
  - `sensitive`
  - `unknown`
- Per-user personalization model versioning is implemented (`next_model_version`).
- Frozen-eval drift gate is implemented:
  - baseline initialization
  - reject candidate when regression exceeds threshold

## Pipeline Integration
- `src/aria/core/models/qlora_pipeline.py` uses hygiene gates:
  - blocks non-trainable personalization signals
  - evaluates frozen-eval gate during candidate evaluation

## Tests
- `tests/unit/core/test_qlora_hygiene.py`
  - sensitive signal blocked + redaction verified
  - per-user version increment verified
  - frozen-eval regression rejection verified
  - pipeline rejects sensitive personalization signal
  - pipeline rejects drifted candidate via eval gate
