# Phase 05 Kafka Backlog

## روش اجرا
- Broker واقعی Kafka در این harness متصل نبود.
- برای پوشش requirement backlog، probe deterministic شبیه‌سازی pause/resume اجرا شد.
- Command log: `artifacts/phase-05/backlog/lag/backlog_command.log`
- Raw timeseries: `artifacts/phase-05/backlog/raw/backlog_timeseries.csv`
- Summary: `artifacts/phase-05/backlog/metrics/backlog_summary.json`

## تنظیمات
- Producer rate: 150.0 eps
- Consumer normal: 130.0 eps
- Consumer recovery: 240.0 eps
- Pause window: 40.0s تا 85.0s

## نتایج
| Metric | Value |
|---|---:|
| Peak lag | 7550 |
| Peak lag time | 84.80s |
| Drain-to-zero time | 168.80s |
| Recovery duration after resume | 83.80s |
| Delay p95 (estimated) | 44230.77 ms |

## نتیجه
- backlog به‌صورت قابل‌پیش‌بینی رشد و سپس drain شد.
- ordering/lag recovery behavior برای این مدل simulated پایدار بود.

## محدودیت و پیشنهاد
- این خروجی جایگزین full Kafka integration benchmark نیست.
- در محیط stage/prod-like باید همین سناریو با lag واقعی consumer group (`kafka-consumer-groups`) تکرار شود.
