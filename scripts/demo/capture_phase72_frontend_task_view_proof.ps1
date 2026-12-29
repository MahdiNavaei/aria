[CmdletBinding()]
param(
    [string]$BackendUrl = "http://127.0.0.1:8000",
    [string]$FrontendUrl = "http://127.0.0.1:5173",
    [string]$RepoRoot = "",
    [string]$LockedTaskId = "eb9cd3c8-ab49-4dfb-acbd-4172664196a5",
    [string]$LockedRunRoot = "output\phase72\restart_resume_regression_14050316_041020",
    [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Add-Type -AssemblyName System.Net.Http

function Invoke-NoProxyGetStatus {
    param([Parameter(Mandatory = $true)][string]$Url)

    $handler = [System.Net.Http.HttpClientHandler]::new()
    $handler.UseProxy = $false
    $client = [System.Net.Http.HttpClient]::new($handler)
    $client.Timeout = [TimeSpan]::FromSeconds(5)
    try {
        $response = $client.GetAsync($Url).GetAwaiter().GetResult()
        return [pscustomobject]@{
            Ok = $response.IsSuccessStatusCode
            StatusCode = [int]$response.StatusCode
            Reason = $response.ReasonPhrase
            Error = $null
        }
    }
    catch {
        return [pscustomobject]@{
            Ok = $false
            StatusCode = $null
            Reason = $null
            Error = $_.Exception.Message
        }
    }
    finally {
        $client.Dispose()
        $handler.Dispose()
    }
}

function Invoke-NoProxyJsonGet {
    param([Parameter(Mandatory = $true)][string]$Url)

    $handler = [System.Net.Http.HttpClientHandler]::new()
    $handler.UseProxy = $false
    $client = [System.Net.Http.HttpClient]::new($handler)
    $client.Timeout = [TimeSpan]::FromSeconds(10)
    try {
        $response = $client.GetAsync($Url).GetAwaiter().GetResult()
        $body = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult()
        if (-not $response.IsSuccessStatusCode) {
            throw "GET $Url returned HTTP $([int]$response.StatusCode) $($response.ReasonPhrase): $body"
        }
        return $body | ConvertFrom-Json
    }
    finally {
        $client.Dispose()
        $handler.Dispose()
    }
}

function Get-FrontendLaunchCommand {
    param(
        [Parameter(Mandatory = $true)][string]$Root,
        [Parameter(Mandatory = $true)][string]$ApiUrl,
        [Parameter(Mandatory = $true)][string]$UiUrl
    )

    $frontendDir = Join-Path $Root "frontend"
    $packagePath = Join-Path $frontendDir "package.json"
    $uri = [Uri]$UiUrl
    $port = $uri.Port
    if (-not (Test-Path -LiteralPath $packagePath)) {
        return "No launchable frontend package was found. Expected: $packagePath"
    }
    return "Set-Location `"$frontendDir`"; `$env:NEXT_PUBLIC_API_URL='$ApiUrl'; `$env:NEXT_PUBLIC_WS_URL='ws://127.0.0.1:8000/ws'; npm run dev -- --hostname 127.0.0.1 --port $port"
}

if (-not $RepoRoot) {
    $scriptRoot = $PSScriptRoot
    if (-not $scriptRoot) {
        $scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
    }
    $RepoRoot = (Resolve-Path (Join-Path $scriptRoot "..\..")).Path
}

$TaskViewUrl = "$FrontendUrl/tasks/$LockedTaskId"
$OutputRoot = Join-Path $RepoRoot "output\phase72"
$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$ProofDir = Join-Path $OutputRoot "frontend_task_view_proof_$Timestamp"
$FrontendLaunchCommand = Get-FrontendLaunchCommand -Root $RepoRoot -ApiUrl $BackendUrl -UiUrl $FrontendUrl
$LockedRunRootPath = if ([System.IO.Path]::IsPathRooted($LockedRunRoot)) {
    $LockedRunRoot
}
else {
    Join-Path $RepoRoot $LockedRunRoot
}

$contract = @"
ARIA Phase 72.8 frontend-only proof capture

Locked task:
  $LockedTaskId

Task View URL:
  $TaskViewUrl

Allowed:
  GET-only backend task/metrics reads.
  GET-only frontend reachability check.
  Manual screenshots by a human operator.

Forbidden:
  Do not create a task.
  Do not call /resume.
  Do not call /hitl.
  Do not approve HITL.
  Do not run the restart-resume harness.
  Do not click, fill, submit, login, apply, use QLoRA, or self-improve.
"@

Write-Host $contract

if ($DryRun) {
    Write-Host "Dry run only. No proof directory was created and no HTTP requests were made."
    Write-Host "Expected proof directory pattern: output\phase72\frontend_task_view_proof_<timestamp>"
    Write-Host "Task View URL: $TaskViewUrl"
    Write-Host "If frontend is not running, use:"
    Write-Host $FrontendLaunchCommand
    exit 0
}

if (-not (Test-Path -LiteralPath $LockedRunRootPath)) {
    throw "Locked run root not found: $LockedRunRootPath"
}

$TaskEndpoint = "$BackendUrl/api/tasks/$LockedTaskId"
$MetricsEndpoint = "$BackendUrl/api/metrics/"

$taskState = Invoke-NoProxyJsonGet -Url $TaskEndpoint
if (($taskState.status | ForEach-Object { "$_".ToLowerInvariant() }) -ne "completed") {
    throw "Locked task is not completed according to backend: $($taskState.status)"
}

$metrics = Invoke-NoProxyJsonGet -Url $MetricsEndpoint
$frontendStatus = Invoke-NoProxyGetStatus -Url $FrontendUrl
if (-not $frontendStatus.Ok) {
    $diagnostic = @"
Frontend was not reachable without proxy.
URL: $FrontendUrl
Status: $($frontendStatus.StatusCode)
Error: $($frontendStatus.Error)

Run this exact frontend launch command in a new terminal, then rerun this wrapper:
$FrontendLaunchCommand

Optional diagnostic:
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\demo\diagnose_phase72_frontend_launch.ps1 -DryRun
"@
    throw $diagnostic
}

$taskViewStatus = Invoke-NoProxyGetStatus -Url $TaskViewUrl
if (-not $taskViewStatus.Ok) {
    $diagnostic = @"
Frontend Task View route was not reachable without proxy.
URL: $TaskViewUrl
Status: $($taskViewStatus.StatusCode)
Error: $($taskViewStatus.Error)

The Phase 72.10 source patch adds the missing route. Restart the frontend with this exact command, then rerun this wrapper:
$FrontendLaunchCommand

Optional diagnostic:
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\demo\diagnose_phase72_frontend_launch.ps1 -DryRun
"@
    throw $diagnostic
}

New-Item -ItemType Directory -Force -Path $ProofDir | Out-Null

$metadata = [ordered]@{
    proof_schema_version = "phase72.frontend_task_view_proof.v1"
    proof_type = "frontend_task_view_manual_screenshot_pack"
    created_at = (Get-Date).ToUniversalTime().ToString("o")
    locked_task_id = $LockedTaskId
    locked_run_root = $LockedRunRootPath
    backend_url = $BackendUrl
    frontend_url = $FrontendUrl
    task_view_url = $TaskViewUrl
    task_view_http_status = $taskViewStatus.StatusCode
    backend_task_endpoint = $TaskEndpoint
    backend_metrics_endpoint = $MetricsEndpoint
    backend_task_status = $taskState.status
    claims_new_task_execution = $false
    claims_hitl_approval = $false
    claims_restart_resume_execution = $false
    screenshot_mode = "manual"
    required_manual_screenshots = @(
        "task_view_after_reload.png",
        "dashboard_metrics.png"
    )
}

$manifest = [ordered]@{
    proof_schema_version = "phase72.frontend_task_view_proof.manifest.v1"
    locked_task_id = $LockedTaskId
    locked_run_root = $LockedRunRootPath
    task_view_url = $TaskViewUrl
    files = @(
        "proof_metadata.json",
        "task_state_snapshot.json",
        "dashboard_metrics_snapshot.json",
        "manual_screenshot_checklist.md",
        "artifact_manifest.json"
    )
    optional_manual_screenshots = @(
        "task_view_after_reload.png",
        "dashboard_metrics.png"
    )
    forbidden_claims = @(
        "new_task_execution",
        "hitl_approval",
        "restart_resume_execution"
    )
}

$checklist = @"
# Phase 72.8 Manual Screenshot Checklist

Proof directory:

`$ProofDir`

Task View URL:

`$TaskViewUrl`

Dashboard URL:

`$FrontendUrl`

## Required Manual Steps

1. Open the Task View URL in a browser.
2. Reload the browser page.
3. Confirm the locked task id is visible: `$LockedTaskId`.
4. Confirm status is completed.
5. Confirm structured fields from the locked task are visible, including page title and Python version.
6. Save a screenshot as `task_view_after_reload.png` in this proof directory.
7. Open the dashboard or metrics UI at `$FrontendUrl`.
8. Confirm task/history metrics are visible.
9. Save a screenshot as `dashboard_metrics.png` in this proof directory.

## Forbidden

- Do not create a task.
- Do not approve HITL.
- Do not call resume.
- Do not click external target-site controls.
- Do not fill or submit forms.
- Do not log in.
- Do not apply to jobs.
- Do not run QLoRA or self-improvement.

## Verification

After screenshots are added, run:

````powershell
`$env:PYTHONPATH='$RepoRoot\src;$RepoRoot'
$RepoRoot\.venv\Scripts\python.exe scripts\demo\verify_phase72_frontend_task_view_proof.py "$ProofDir"
````
"@

$metadata | ConvertTo-Json -Depth 8 | Set-Content -Path (Join-Path $ProofDir "proof_metadata.json") -Encoding utf8
$taskState | ConvertTo-Json -Depth 12 | Set-Content -Path (Join-Path $ProofDir "task_state_snapshot.json") -Encoding utf8
$metrics | ConvertTo-Json -Depth 8 | Set-Content -Path (Join-Path $ProofDir "dashboard_metrics_snapshot.json") -Encoding utf8
$manifest | ConvertTo-Json -Depth 8 | Set-Content -Path (Join-Path $ProofDir "artifact_manifest.json") -Encoding utf8
$checklist | Set-Content -Path (Join-Path $ProofDir "manual_screenshot_checklist.md") -Encoding utf8

Write-Host "Frontend proof pack initialized: $ProofDir"
Write-Host "Task View URL: $TaskViewUrl"
Write-Host "Add manual screenshots, then run the offline verifier."
