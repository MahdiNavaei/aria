---
title: "Phase 38: Continual QLoRA Pipeline + Release Gate"
version: v1
date: "2026-02-09"
status: done
priority: critical
depends_on: ["phase-37"]
enables: ["phase-39"]
is_new: true
---

# فاز ۳۸: Continual QLoRA Pipeline + Release Gate

## هدف

ساخت یک pipeline عملیاتی برای:
- برنامه‌ریزی runهای QLoRA
- ارزیابی مبتنی بر benchmark
- promotion کنترل‌شده به registry/deployment

به‌گونه‌ای که train/eval/promote قابل audit باشد.

---

## خروجی‌های فنی

- ماژول pipeline:
  - `src/aria/core/models/qlora_pipeline.py`
- ابزار CLI:
  - `scripts/llm/manage_qlora_pipeline.py`
- تنظیمات gate:
  - `config/qlora.yaml`
- تست واحد:
  - `tests/unit/core/test_qlora_pipeline.py`

---

## قابلیت‌ها

1. `create_run`
- تعریف run با role/base_model/adapter/dataset
- ذخیره persistent در `data/qlora/runs.json`

2. `build_training_command`
- تولید command پیشنهادی TRL+PEFT برای train reproducible

3. `mark_trained`
- ثبت metrics آموزشی و تغییر وضعیت run

4. `evaluate`
- ارزیابی بر اساس `reports/llm-benchmark.json`
- اعمال gate متناسب با role (coder/brain/persian/vision)

5. `promote`
- ثبت adapter در `ModelRegistry`
- deploy با `ModelDeployer` و slot مناسب
- استراتژی rollout (`blue_green` پیش‌فرض)

---

## معیار پذیرش

- [x] run lifecycle کامل (plan/train/eval/promote) پیاده‌سازی شد
- [x] role-aware gate برای promotion فعال شد
- [x] registry/deployer موجود پروژه استفاده شد
- [x] تست واحد مسیر promote موفق/ناموفق پاس شد

---

## دستورات سریع

```bash
# ایجاد run
.venv\Scripts\python.exe scripts\llm\manage_qlora_pipeline.py create --role coder --base-model aria-coder --adapter-name aria-coder-qlora --dataset data\llm\feedback\coder.jsonl

# ساخت command آموزشی پیشنهادی
.venv\Scripts\python.exe scripts\llm\manage_qlora_pipeline.py build-train-cmd --run-id <RUN_ID>

# ثبت نتیجه train
.venv\Scripts\python.exe scripts\llm\manage_qlora_pipeline.py mark-trained --run-id <RUN_ID> --metrics-json "{\"loss\":1.2}"

# ارزیابی
.venv\Scripts\python.exe scripts\llm\manage_qlora_pipeline.py evaluate --run-id <RUN_ID> --benchmark reports\llm-benchmark.json

# promotion
.venv\Scripts\python.exe scripts\llm\manage_qlora_pipeline.py promote --run-id <RUN_ID> --provider vllm --strategy blue_green
```
