# Performance Budgets (Phase 9)

## Core Web Vitals Targets
- LCP <= 2.5s
- INP <= 200ms
- CLS <= 0.1

## Build/CI Budgets
- JS transfer total <= 350 KB
- Initial critical path <= 220 KB
- Image transfer on landing <= 300 KB
- Lighthouse performance score >= 80

## Operational Rule
- Any budget regression fails `check_phase9_perf_budgets.py`.
- Baseline snapshot is versioned at `observability/perf/baseline_perf_snapshot.json`.

## Optimization Principles
- Render essential run summary first.
- Lazy-load heavy detail panels.
- Cache list/details with stale-while-revalidate.
- Avoid long tasks on initial load.
