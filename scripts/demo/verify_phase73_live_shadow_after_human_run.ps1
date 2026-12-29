[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [ValidatePattern("^[A-Za-z0-9_.=-]+$")]
    [string]$TaskId,

    [string]$RepoRoot = "",

    [string]$OfflineTraceDir = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if (-not $RepoRoot) {
    $scriptRoot = $PSScriptRoot
    if (-not $scriptRoot) {
        $scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
    }
    $RepoRoot = (Resolve-Path (Join-Path $scriptRoot "..\..")).Path
}
else {
    $RepoRoot = (Resolve-Path $RepoRoot).Path
}

$disabled = [string]$env:ARIA_PHASE73_SHADOW_LEDGER_DISABLED
if ($disabled.Trim().ToLowerInvariant() -in @("1", "true", "yes")) {
    throw "ARIA_PHASE73_SHADOW_LEDGER_DISABLED is set. This proof requires live shadow ledger emission enabled during the human run."
}

if (-not $OfflineTraceDir) {
    $OfflineTraceDir = Join-Path $RepoRoot "output\phase73\learning_trace_from_phase72_20260606_032046"
}
else {
    $OfflineTraceDir = (Resolve-Path $OfflineTraceDir).Path
}

$TraceDir = Join-Path $RepoRoot (Join-Path "output\tasks" (Join-Path $TaskId "learning_trace"))
$VerifyScript = Join-Path $RepoRoot "scripts\demo\verify_live_shadow_ledger.py"
$CompareScript = Join-Path $RepoRoot "scripts\demo\compare_phase73_offline_vs_live_ledger.py"
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
    $PythonExe = "python"
}

if (-not (Test-Path $TraceDir)) {
    throw "Live shadow ledger directory not found: $TraceDir"
}
if (-not (Test-Path $OfflineTraceDir)) {
    throw "Offline Phase 73.1 baseline not found: $OfflineTraceDir"
}
if (-not (Test-Path $VerifyScript)) {
    throw "Verifier not found: $VerifyScript"
}
if (-not (Test-Path $CompareScript)) {
    throw "Comparator not found: $CompareScript"
}

Push-Location $RepoRoot
try {
    $env:PYTHONPATH = "$(Join-Path $RepoRoot 'src');$RepoRoot"

    Write-Host "Phase 73.3 live shadow verification"
    Write-Host "Task ID: $TaskId"
    Write-Host "Live trace: $TraceDir"
    Write-Host "Offline baseline: $OfflineTraceDir"
    Write-Host ""
    Write-Host "Running live shadow ledger verifier..."

    & $PythonExe $VerifyScript $TraceDir --repo-root $RepoRoot --expected-task-id $TaskId
    if ($LASTEXITCODE -ne 0) {
        throw "Live shadow ledger verifier failed with exit code $LASTEXITCODE."
    }

    Write-Host ""
    Write-Host "Running Phase 73 offline-vs-live parity comparator..."
    & $PythonExe $CompareScript $OfflineTraceDir $TraceDir
    if ($LASTEXITCODE -ne 0) {
        throw "Offline-vs-live parity comparator failed with exit code $LASTEXITCODE."
    }

    Write-Host ""
    Write-Host "PHASE73_LIVE_SHADOW_LEDGER_PROVEN_CHECKS_PASSED"
}
finally {
    Pop-Location
}
