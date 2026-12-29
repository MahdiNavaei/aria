[CmdletBinding()]
param(
    [string]$BackendUrl = "http://127.0.0.1:8000",
    [string]$FrontendUrl = "http://127.0.0.1:5173",
    [string]$RepoRoot = "",
    [switch]$SkipBackendRestart,
    [switch]$SkipRedisRestart,
    [switch]$NonInteractive,
    [switch]$DryRun,
    [int]$PendingTimeoutSeconds = 240,
    [int]$CompletionTimeoutSeconds = 420
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ($NonInteractive) {
    throw "Phase 72.4 operator wrapper refuses -NonInteractive. A human operator must approve the post-resume HITL prompt."
}

if (-not $RepoRoot) {
    $scriptRoot = $PSScriptRoot
    if (-not $scriptRoot) {
        $scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
    }
    $RepoRoot = (Resolve-Path (Join-Path $scriptRoot "..\..")).Path
}

$contract = @"
ARIA restart-resume human-operator run

Target URL:
  https://www.python.org/downloads/

Domain:
  Generic

Allowed:
  Read-only navigation/extraction only.
  Manual post-resume HITL approval only.

Forbidden:
  No clicks, fills, submits, login, job apply, QLoRA, self-improvement, or bypass.
  Do not approve any request except the post-resume web.navigate request for the target URL.

Approval:
  When prompted, type exactly: APPROVE <request_id>
  Abort if the request is not for web.navigate to https://www.python.org/downloads/.
"@

Write-Host $contract

if ($DryRun) {
    Write-Host "Dry run only. The live harness was not started."
    exit 0
}

Push-Location $RepoRoot
try {
    Remove-Item Env:NODE_TLS_REJECT_UNAUTHORIZED -ErrorAction SilentlyContinue
    $env:PYTHONPATH = Join-Path $RepoRoot "src"

    Write-Host "Running controlled live demo preflight..."
    & (Join-Path $RepoRoot "scripts\demo\run_controlled_live_demo_preflight.ps1")
    if ($LASTEXITCODE -ne 0) {
        throw "Preflight failed with exit code $LASTEXITCODE."
    }

    $harnessArgs = @{
        BackendUrl = $BackendUrl
        FrontendUrl = $FrontendUrl
        RepoRoot = $RepoRoot
        PendingTimeoutSeconds = $PendingTimeoutSeconds
        CompletionTimeoutSeconds = $CompletionTimeoutSeconds
    }

    if ($SkipBackendRestart) {
        $harnessArgs["SkipBackendRestart"] = $true
    }
    if ($SkipRedisRestart) {
        $harnessArgs["SkipRedisRestart"] = $true
    }

    Write-Host "Starting restart-resume harness. Keep this terminal interactive."
    & (Join-Path $RepoRoot "scripts\demo\run_restart_resume_regression.ps1") @harnessArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Restart-resume harness failed with exit code $LASTEXITCODE."
    }

    Write-Host "Harness completed. Preserve the output/phase72/restart_resume_regression_* directory printed above."
}
finally {
    Pop-Location
}
