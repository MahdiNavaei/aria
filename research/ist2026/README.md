# IST 2026 evidence package

All scenarios are local fixtures or temporary local Git repositories. The ground-truth schema in `core.py` has no ARIA runtime-policy import. Run `python -m research.ist2026.runners.experiment --repeats 3`, then `python -m research.ist2026.analysis.build_all`.

## Current Phase 3 reproduction commands

Run only missing frozen production rows (the runner is append-only and skips
hash-valid terminal rows by default):

```powershell
python -m research.ist2026.runners.phase3_suite --configuration B3 --domain git --repeats 3
```

Regenerate the available raw-derived outputs:

```powershell
python -m research.ist2026.scripts.analyze_phase3_git_comparison
python -m research.ist2026.scripts.analyze_phase3_browser_b0_b3
python -m research.ist2026.scripts.analyze_phase3_evidence_completeness
python -m research.ist2026.scripts.build_phase3_ablation_table
python -m research.ist2026.scripts.run_phase3_replay_benchmark
```

Verify frozen manifests and hash-valid raw evidence:

```powershell
python -m research.ist2026.scripts.verify_artifact
```

The controlled replay and bounded P2 artifacts are explicitly partial evidence;
they do not replace production-trace replay or a full concurrency study.
# Final evidence reproduction

The frozen Phase 3 v2 raw records are sufficient to reproduce final analyses; do not rerun model calls for review.

```powershell
.\.venv\Scripts\python.exe -m research.ist2026.scripts.verify_artifact
.\.venv\Scripts\python.exe -m research.ist2026.scripts.analyze_phase3_git_comparison
.\.venv\Scripts\python.exe -m research.ist2026.scripts.analyze_phase3_browser_b0_b3
.\.venv\Scripts\python.exe -m research.ist2026.scripts.analyze_phase3_evidence_completeness
.\.venv\Scripts\python.exe -m research.ist2026.scripts.build_phase3_ablation_table
.\.venv\Scripts\python.exe -m research.ist2026.scripts.build_phase3_failure_breakdown
.\.venv\Scripts\python.exe -m research.ist2026.scripts.build_phase3_performance_table
.\.venv\Scripts\python.exe -m research.ist2026.scripts.build_phase3_final_figures
```

The controlled replay, P1 microbenchmark, and governed-adaptation artifacts are already frozen outputs. Their scopes are recorded in the final report and must not be interpreted as production-trace replay, saturation, or learning-effectiveness evidence.
