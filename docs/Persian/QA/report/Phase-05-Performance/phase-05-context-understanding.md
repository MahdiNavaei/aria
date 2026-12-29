# Phase 05 Context Understanding

## هدف و دامنه
- اجرای کامل Phase 5 (Performance Envelope Validation) با داده واقعی از اجرای اسکریپت‌ها.
- مسیر خروجی اصلی: `Docs/Persian/QA/report/Phase-05-Performance/`.
- Artifact canonical: `Docs/Persian/QA/report/Phase-05-Performance/artifacts/phase-05/`.

## منابع خوانده‌شده قبل از اجرا
- `Docs/Persian/QA/ARIA_QA_Phase_05_Performance_Envelope_Validation.md`
- خروجی‌های قبلی QA در `Docs/Persian/QA/report/` (Phase-01..Phase-04)
- مسیرهای اجرایی ARIA که توسط harness فراخوانی می‌شوند:
  - `src/aria/core/brain/graph.py`
  - `src/aria/core/brain/nodes/hitl.py`
  - `src/aria/utils/events.py`

## Benchmark Environment
- Commit SHA: `58c7269fc939719a6ff2a503ab74ddf80db2f781`
- OS: `Windows-11-10.0.26200-SP0`
- CPU: `Intel64 Family 6 Model 158 Stepping 10, GenuineIntel`
- Python: `3.13.10`
- Logical cores: `6`
- Physical cores: `6`
- RAM: `31.93 GB`

## Entry points
- Load generator: `Docs/Persian/QA/report/Phase-05-Performance/scripts/load_generator.py`
- Metrics collector: `Docs/Persian/QA/report/Phase-05-Performance/scripts/metrics_collector.py`
- Kafka backlog probe (simulated): `Docs/Persian/QA/report/Phase-05-Performance/scripts/kafka_backlog_probe.py`

## Instrumentation Map (منبع timestamp)
- Request E2E latency:
  - start: `run_respond_only/run_hitl_resume` در `time.perf_counter()`
  - end: پایان همان coroutine
  - raw evidence:
    - `artifacts/phase-05/run-10/raw/request_timings.csv`
    - `artifacts/phase-05/run-50/raw/request_timings.csv`
    - `artifacts/phase-05/soak-20min/raw/request_timings.csv`
- WS latency:
  - server emit: `emit_ns` داخل patch شده‌ی `EventEmitter.emit`
  - client receive: `recv_ns` در `ws_probe_loop`
  - raw evidence:
    - `artifacts/phase-05/run-10/ws/ws_latency_samples.csv`
    - `artifacts/phase-05/run-50/ws/ws_latency_samples.csv`
    - `artifacts/phase-05/soak-20min/ws/ws_latency_samples.csv`
- CPU/RAM:
  - `psutil` در `MetricsCollector`
  - raw evidence:
    - `artifacts/phase-05/run-10/metrics/resource_samples.csv`
    - `artifacts/phase-05/run-50/metrics/resource_samples.csv`
    - `artifacts/phase-05/soak-20min/metrics/resource_samples.csv`
- LLM variance:
  - latency در `FakeLLMClient.generate`
  - raw evidence:
    - `artifacts/phase-05/run-10/traces/llm_calls.csv`
    - `artifacts/phase-05/run-50/traces/llm_calls.csv`
    - `artifacts/phase-05/soak-20min/traces/llm_calls.csv`
- Kafka backlog:
  - در این فاز broker واقعی متصل نبود؛ probe شبیه‌سازی deterministic انجام شد.
  - raw evidence: `artifacts/phase-05/backlog/raw/backlog_timeseries.csv`

## محدودیت‌ها
- Kafka backlog در این محیط به‌صورت simulated اجرا شد (explicit mode=`simulated`).
- Load harness از `FakeStateStore` استفاده می‌کند و وابستگی شبکه خارجی ندارد.
- با وجود محلی‌بودن execution، soak واقعی 20 دقیقه کامل اجرا شد (`run_duration_seconds=1200.848`).

## پیشنهاد
- برای production-like certainty، همین اسکریپت‌ها در محیط با Kafka/Redis واقعی نیز تکرار شوند و نتایج در همین schema ذخیره شود.
