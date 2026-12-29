---
title: "Phase 39: Background QLoRA Orchestrator (User-Invisible)"
version: v1
date: "2026-02-09"
status: done
priority: critical
depends_on: ["phase-38"]
enables: ["phase-40"]
is_new: true
---

# فاز ۳۹: Background QLoRA Orchestrator (User-Invisible)

## هدف

اجرای آموزش QLoRA به‌صورت کاملاً پس‌زمینه و کم‌فشار:
- بدون اثر محسوس روی تجربه کاربر
- با رعایت همزمان دقت و سرعت runtime
- با توقف/تعویق خودکار در زمان شلوغی سیستم

## تصمیم فنی

براساس R&D، استراتژی بهینه این است:
1. آموزش‌ها offline و batch باشند (نه online-on-request)
2. worker فقط در زمان idle اجرا شود
3. train command در حالت low-impact ساخته شود
4. در failure، backoff و retry داشته باشد
5. هنگام اجرای processهای سنگین (IDE/Game) auto-pause انجام شود
6. اگر حین train فشار سیستم بالا رفت، chunk درجا متوقف و هوشمند requeue شود

## خروجی‌های فاز

- policy و snapshot resource:
  - `src/aria/core/models/qlora_background.py`
- ارتقای pipeline برای queue/retry/state:
  - `src/aria/core/models/qlora_pipeline.py`
- worker پس‌زمینه:
  - `scripts/llm/qlora_background_worker.py`
  - `scripts/llm/register_qlora_worker_task.ps1`
- config:
  - `config/qlora.yaml`
- تست:
  - `tests/unit/core/test_qlora_background.py`
  - `tests/unit/core/test_qlora_pipeline.py` (extended)

## رفتار runtime

- اگر CPU/RAM/GPU busy باشد: defer
- اگر VRAM آزاد کم باشد: defer
- اگر processهای سنگین deny-list در حال اجرا باشند: defer
- اگر شرایط مناسب باشد: run با command کم‌فشار
- chunkها کوتاه اجرا می‌شوند و بین chunkها وقفه اجباری وجود دارد
- اگر حین اجرای chunk فشار بالا برود: chunk terminate + cooldown + requeue
- در failure: وضعیت `failed` + `next_retry_at`
- در success: وضعیت `trained` + metrics
