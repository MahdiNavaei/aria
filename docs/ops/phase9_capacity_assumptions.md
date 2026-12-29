# Phase 9 Capacity Assumptions

## Baseline Assumptions
- API workers: 2-4
- Redis single primary with current lock/CAS hardening
- Kafka local/dev topology with governed topics

## Expected Limits (Initial)
- 50 concurrent runs sustained in staging soak profile
- p95 golden path time-to-value <= 300s under normal dependency health

## Scaling Signals
- Redis p95 latency > 50ms sustained
- Kafka lag increasing for >15m
- Retry tier saturation increasing across tiers
