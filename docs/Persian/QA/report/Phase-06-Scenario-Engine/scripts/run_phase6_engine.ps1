param(
  [string]$RepoRoot = ".",
  [string]$PhaseDir = "Docs/Persian/QA/report/Phase-06-Scenario-Engine",
  [int]$BaselineAttempts = 3,
  [int]$Seed = 6060
)

$ErrorActionPreference = "Stop"
$env:PYTHONPATH = "."

$runnerOutput = Join-Path $PhaseDir "artifacts/engine/runner_stdout.json"
New-Item -ItemType Directory -Force -Path (Split-Path $runnerOutput -Parent) | Out-Null

.venv\Scripts\python.exe -m scripts.engine.runner `
  --repo-root $RepoRoot `
  --phase-dir $PhaseDir `
  --baseline-attempts $BaselineAttempts `
  --seed $Seed `
  | Tee-Object -FilePath $runnerOutput

.venv\Scripts\python.exe "$PhaseDir/scripts/assemble_phase6_reports.py" --phase-dir $PhaseDir
