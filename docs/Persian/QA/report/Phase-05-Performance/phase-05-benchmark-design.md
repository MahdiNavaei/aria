# Phase 05 Benchmark Design

## اصول طراحی
- Workload کنترل‌شده: 80% respond-only + 20% hitl_resume
- Seed ثابت: `5050`
- Warmup: `5` درخواست
- Collection interval:
  - load tiers: `0.5s`
  - soak: `1.0s`
- Dataset reference: `artifacts/phase-05/datasets/workload_dataset.json`

## Run Matrix
| Tier | Mode | Concurrency | Target Volume / Duration | Command |
|---|---:|---:|---:|---|
| run-10 | load | 10 | 120 requests | `.\.venv\Scripts\python.exe Docs\Persian\QA\report\Phase-05-Performance\scripts\load_generator.py --repo-root . --out-root Docs\Persian\QA\report\Phase-05-Performance\artifacts\phase-05\run-10 --label run-10 --mode load --concurrency 10 --total-requests 120 --respond-ratio 0.8 --warmup 5 --seed 5050 --metrics-interval 0.5 --llm-timeout-rate 0 --llm-spike-rate 0.02` |
| run-50 | load | 50 | 250 requests | `.\.venv\Scripts\python.exe Docs\Persian\QA\report\Phase-05-Performance\scripts\load_generator.py --repo-root . --out-root Docs\Persian\QA\report\Phase-05-Performance\artifacts\phase-05\run-50 --label run-50 --mode load --concurrency 50 --total-requests 250 --respond-ratio 0.8 --warmup 5 --seed 5050 --metrics-interval 0.5 --llm-timeout-rate 0 --llm-spike-rate 0.03` |
| soak-20min | soak | 10 | 1200 seconds | `.\.venv\Scripts\python.exe Docs\Persian\QA\report\Phase-05-Performance\scripts\load_generator.py --repo-root . --out-root Docs\Persian\QA\report\Phase-05-Performance\artifacts\phase-05\soak-20min --label soak-20min --mode soak --concurrency 10 --duration-seconds 1200 --respond-ratio 0.8 --warmup 5 --seed 5050 --metrics-interval 1.0 --llm-timeout-rate 0 --llm-spike-rate 0.02` |
| backlog | simulated | - | 240 sec timeline | `.\.venv\Scripts\python.exe Docs\Persian\QA\report\Phase-05-Performance\scripts\kafka_backlog_probe.py --out-root Docs\Persian\QA\report\Phase-05-Performance\artifacts\phase-05\backlog --seed 5050 --duration-seconds 240 --step-seconds 0.2 --pause-start-seconds 40 --pause-duration-seconds 45 --producer-rate-eps 150 --consumer-rate-eps 130 --drain-rate-eps 240` |

## Artifact Layout
- `artifacts/phase-05/run-10/`
- `artifacts/phase-05/run-50/`
- `artifacts/phase-05/soak-20min/`
- `artifacts/phase-05/backlog/`
- Rollups:
  - `artifacts/phase-05/diffs/envelope_table.json`
  - `artifacts/phase-05/diffs/breakpoint_analysis.json`
  - `artifacts/phase-05/diffs/ws_latency_rollup.json`
  - `artifacts/phase-05/diffs/llm_variance_rollup.json`

## پیشنهاد
- در فاز بعدی ladder کامل (1/5/10/20/35/50) اضافه شود تا breakpoint با granularity بهتر استخراج شود.
