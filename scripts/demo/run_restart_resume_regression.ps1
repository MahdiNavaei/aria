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

if (-not $RepoRoot) {
    $scriptRoot = $PSScriptRoot
    if (-not $scriptRoot) {
        $scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
    }
    $RepoRoot = (Resolve-Path (Join-Path $scriptRoot "..\..")).Path
}

$ControlledGoal = "Navigate to https://www.python.org/downloads/ and extract the page title, main downloads header, current visible Python version or release text, primary download text, release date if visible, standalone installer text, alternate OS links text, testing release links text, and release notes label. Do not click anything. Do not submit anything. Do not log in. Do not apply to jobs. Do not interact with irreversible external systems."
$TargetUrl = "https://www.python.org/downloads/"
$RunStamp = Get-Date -Format "yyyyMMdd_HHmmss"
$RunRoot = Join-Path $RepoRoot "output\phase72\restart_resume_regression_$RunStamp"
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
    $PythonExe = "python"
}

New-Item -ItemType Directory -Path $RunRoot -Force | Out-Null
$CommandLog = Join-Path $RunRoot "commands_run.txt"
$TimelinePath = Join-Path $RunRoot "timeline.json"
$SummaryPath = Join-Path $RunRoot "summary.json"

function Add-CommandRecord {
    param([string]$Command)
    Add-Content -Path $CommandLog -Value $Command
}

function Add-TimelineEvent {
    param(
        [System.Collections.Generic.List[object]]$Timeline,
        [string]$Event,
        [hashtable]$Data = @{}
    )
    $Timeline.Add([ordered]@{
        timestamp = (Get-Date).ToUniversalTime().ToString("o")
        event = $Event
        data = $Data
    }) | Out-Null
}

function Save-Json {
    param(
        [object]$Value,
        [string]$Path
    )
    $Value | ConvertTo-Json -Depth 30 | Set-Content -Path $Path -Encoding UTF8
}

function Invoke-AriaApi {
    param(
        [ValidateSet("GET", "POST")]
        [string]$Method,
        [string]$Path,
        [object]$Body = $null
    )
    $uri = "$BackendUrl$Path"
    if ($null -eq $Body) {
        Add-CommandRecord "Invoke-RestMethod -Method $Method -Uri $uri"
        return Invoke-RestMethod -Method $Method -Uri $uri -TimeoutSec 60
    }
    $json = $Body | ConvertTo-Json -Depth 30
    Add-CommandRecord "Invoke-RestMethod -Method $Method -Uri $uri -ContentType application/json -Body <redacted-json>"
    return Invoke-RestMethod -Method $Method -Uri $uri -ContentType "application/json" -Body $json -TimeoutSec 60
}

function Wait-ForBackend {
    param([int]$TimeoutSeconds = 90)
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    do {
        try {
            $health = Invoke-AriaApi -Method GET -Path "/health/"
            if ($health.status -eq "ok") {
                return $true
            }
        }
        catch {
            Start-Sleep -Seconds 2
        }
    } while ((Get-Date) -lt $deadline)
    throw "Backend did not become healthy within $TimeoutSeconds seconds."
}

function Wait-ForPendingHitl {
    param(
        [string]$TaskId,
        [int]$TimeoutSeconds,
        [string]$PhaseLabel
    )
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    do {
        $payload = Invoke-AriaApi -Method GET -Path "/api/hitl/latest_pending"
        if ($payload.pending -and $payload.pending.task_id -eq $TaskId) {
            $out = Join-Path $RunRoot "hitl_pending_$PhaseLabel.json"
            Save-Json -Value $payload.pending -Path $out
            return $payload.pending
        }
        Start-Sleep -Seconds 2
    } while ((Get-Date) -lt $deadline)
    throw "Timed out waiting for $PhaseLabel HITL request for task $TaskId."
}

function Wait-ForTerminalTask {
    param(
        [string]$TaskId,
        [int]$TimeoutSeconds
    )
    $terminal = @("completed", "failed", "stopped", "cancelled")
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    do {
        $state = Invoke-AriaApi -Method GET -Path "/api/tasks/$TaskId"
        $status = [string]$state.status
        if ($terminal -contains $status) {
            return $state
        }
        Start-Sleep -Seconds 3
    } while ((Get-Date) -lt $deadline)
    throw "Timed out waiting for terminal task state for $TaskId."
}

function Get-BackendPort {
    $uri = [Uri]$BackendUrl
    if ($uri.Port -gt 0) {
        return $uri.Port
    }
    if ($uri.Scheme -eq "https") {
        return 443
    }
    return 80
}

function Stop-AriaBackendListener {
    param([int]$Port)
    $listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if (-not $listener) {
        return $null
    }
    $processId = [int]$listener.OwningProcess
    $processInfo = Get-CimInstance Win32_Process -Filter "ProcessId=$processId" -ErrorAction SilentlyContinue
    $commandLine = ""
    if ($processInfo) {
        $commandLine = [string]$processInfo.CommandLine
    }
    if ($commandLine -notmatch "uvicorn|aria\.api\.main") {
        throw "Refusing to stop process $processId on port $Port because it is not an ARIA uvicorn listener."
    }
    Stop-Process -Id $processId -Force
    return $processId
}

function Start-AriaBackend {
    param([int]$Port)
    $stdout = Join-Path $RunRoot "backend_stdout.log"
    $stderr = Join-Path $RunRoot "backend_stderr.log"
    $env:PYTHONPATH = Join-Path $RepoRoot "src"
    $args = @(
        "-m", "uvicorn",
        "aria.api.main:app",
        "--host", "127.0.0.1",
        "--port", [string]$Port
    )
    Add-CommandRecord "$PythonExe $($args -join ' ')"
    return Start-Process `
        -FilePath $PythonExe `
        -ArgumentList $args `
        -WorkingDirectory $RepoRoot `
        -RedirectStandardOutput $stdout `
        -RedirectStandardError $stderr `
        -WindowStyle Hidden `
        -PassThru
}

function Restart-Redis {
    Push-Location $RepoRoot
    try {
        Add-CommandRecord "docker compose restart redis"
        docker compose restart redis | Tee-Object -FilePath (Join-Path $RunRoot "redis_restart.log")
        Add-CommandRecord "docker compose exec -T redis redis-cli ping"
        docker compose exec -T redis redis-cli ping |
            Tee-Object -FilePath (Join-Path $RunRoot "redis_ping_after_restart.log")
    }
    finally {
        Pop-Location
    }
}

function Invoke-PythonValidation {
    param(
        [string]$FinalStatePath,
        [string]$ValidationPath
    )
    $script = @'
import json
import sys
from pathlib import Path

from aria.api.restart_resume_regression import (
    evidence_manifest_path_from_ref,
    scan_forbidden_phase72_signatures,
    validate_phase72_structured_result,
    validate_restart_resume_event_sequence,
    verify_phase72_evidence_manifest,
)

final_state_path = Path(sys.argv[1])
run_root = Path(sys.argv[2])
state = json.loads(final_state_path.read_text(encoding="utf-8"))
result = state.get("result") if isinstance(state.get("result"), dict) else {}
result_validation = validate_phase72_structured_result(result)
evidence_ref = state.get("evidence_bundle_ref")
if not isinstance(evidence_ref, dict) and isinstance(result, dict):
    evidence_ref = result.get("evidence_bundle_ref")
manifest_path = evidence_manifest_path_from_ref(evidence_ref)
evidence_validation = verify_phase72_evidence_manifest(manifest_path)

event_payload = json.loads((run_root / "timeline.json").read_text(encoding="utf-8"))
events = [str(item.get("event")) for item in event_payload]
order_validation = validate_restart_resume_event_sequence(events)

scan_text = ""
for path in run_root.rglob("*"):
    if path.is_file() and path.suffix.lower() in {".json", ".log", ".txt"}:
        scan_text += "\n" + path.read_text(encoding="utf-8", errors="ignore")
if manifest_path and Path(manifest_path).exists():
    for path in Path(manifest_path).parent.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".json", ".log", ".txt", ".md"}:
            scan_text += "\n" + path.read_text(encoding="utf-8", errors="ignore")
safety_findings = scan_forbidden_phase72_signatures(scan_text)

payload = {
    "result_validation": {
        "ok": result_validation.ok,
        "missing": list(result_validation.missing),
        "warnings": list(result_validation.warnings),
    },
    "evidence_manifest_path": str(manifest_path) if manifest_path else None,
    "evidence_validation": evidence_validation,
    "order_validation": {
        "ok": order_validation.ok,
        "missing": list(order_validation.missing),
        "warnings": list(order_validation.warnings),
    },
    "safety_scan": {
        "ok": not safety_findings,
        "findings": list(safety_findings),
    },
}
print(json.dumps(payload, indent=2, sort_keys=True))
'@
    $env:PYTHONPATH = Join-Path $RepoRoot "src"
    $output = $script | & $PythonExe - $FinalStatePath $RunRoot
    $output | Set-Content -Path $ValidationPath -Encoding UTF8
    return $output | ConvertFrom-Json
}

$Timeline = [System.Collections.Generic.List[object]]::new()
Add-TimelineEvent -Timeline $Timeline -Event "preflight_started" -Data @{ backend_url = $BackendUrl; frontend_url = $FrontendUrl }

Push-Location $RepoRoot
try {
    $env:PYTHONPATH = Join-Path $RepoRoot "src"
    Add-CommandRecord "`$env:PYTHONPATH='$env:PYTHONPATH'"
    Add-CommandRecord "$PythonExe -c `"from aria.api.restart_resume_regression import PHASE72_CONTROLLED_GOAL; print(PHASE72_CONTROLLED_GOAL)`""
    & $PythonExe -c "from aria.api.restart_resume_regression import PHASE72_CONTROLLED_GOAL; print(PHASE72_CONTROLLED_GOAL)" |
        Set-Content -Path (Join-Path $RunRoot "controlled_goal.txt") -Encoding UTF8

    if ($DryRun) {
        Add-TimelineEvent -Timeline $Timeline -Event "dry_run_completed" -Data @{
            target_url = $TargetUrl
            manual_hitl_required = $true
        }
        Save-Json -Value $Timeline -Path $TimelinePath
        Save-Json -Value ([ordered]@{
            verdict = "DRY_RUN_ONLY"
            run_root = $RunRoot
            target_url = $TargetUrl
            controlled_goal = $ControlledGoal
            manual_hitl_required = $true
        }) -Path $SummaryPath
        Write-Host "Dry run complete. Artifacts: $RunRoot"
        exit 0
    }

    Wait-ForBackend -TimeoutSeconds 90 | Out-Null
    Add-TimelineEvent -Timeline $Timeline -Event "backend_healthy"

    $createBody = @{
        goal = $ControlledGoal
        domain = "Generic"
        auto_execute = $true
        user_id = "phase72-regression"
    }
    $created = Invoke-AriaApi -Method POST -Path "/api/tasks/" -Body $createBody
    $TaskId = [string]$created.task_id
    if (-not $TaskId) {
        throw "Task creation response did not include task_id."
    }
    Save-Json -Value $created -Path (Join-Path $RunRoot "task_created.json")
    Add-TimelineEvent -Timeline $Timeline -Event "task_submitted" -Data @{ task_id = $TaskId }

    $preRestartPending = Wait-ForPendingHitl -TaskId $TaskId -TimeoutSeconds $PendingTimeoutSeconds -PhaseLabel "before_restart"
    Add-TimelineEvent -Timeline $Timeline -Event "pending_hitl_before_restart" -Data @{
        task_id = $TaskId
        request_id = [string]$preRestartPending.request_id
    }

    if (-not $SkipRedisRestart) {
        Restart-Redis
    }

    $backendPort = Get-BackendPort
    $startedProcess = $null
    if (-not $SkipBackendRestart) {
        $stoppedProcessId = Stop-AriaBackendListener -Port $backendPort
        Add-TimelineEvent -Timeline $Timeline -Event "backend_listener_stopped" -Data @{
            port = $backendPort
            stopped_pid = $stoppedProcessId
        }
        Start-Sleep -Seconds 2
        $startedProcess = Start-AriaBackend -Port $backendPort
        Add-TimelineEvent -Timeline $Timeline -Event "backend_listener_started" -Data @{
            port = $backendPort
            pid = $startedProcess.Id
        }
        Wait-ForBackend -TimeoutSeconds 120 | Out-Null
    }
    Add-TimelineEvent -Timeline $Timeline -Event "backend_redis_restarted" -Data @{
        redis_restarted = (-not $SkipRedisRestart)
        backend_restarted = (-not $SkipBackendRestart)
    }

    $resume = Invoke-AriaApi -Method POST -Path "/api/tasks/$TaskId/resume" -Body @{}
    Save-Json -Value $resume -Path (Join-Path $RunRoot "resume_response.json")
    if ([string]$resume.status -ne "resume_started") {
        throw "Expected resume_started after restart, got '$($resume.status)'."
    }
    Add-TimelineEvent -Timeline $Timeline -Event "resume_started" -Data @{ task_id = $TaskId }

    $postResumePending = Wait-ForPendingHitl -TaskId $TaskId -TimeoutSeconds $PendingTimeoutSeconds -PhaseLabel "after_resume"
    $requestId = [string]$postResumePending.request_id
    Add-TimelineEvent -Timeline $Timeline -Event "pending_hitl_after_resume" -Data @{
        task_id = $TaskId
        request_id = $requestId
    }

    if ($NonInteractive) {
        throw "Manual post-resume HITL approval required for request $requestId; NonInteractive was set."
    }

    Write-Host ""
    Write-Host "Manual HITL approval required for Phase 72."
    Write-Host "Task: $TaskId"
    Write-Host "Request: $requestId"
    Write-Host "Type exactly: APPROVE $requestId"
    $approvalText = Read-Host "Approval"
    if ($approvalText -ne "APPROVE $requestId") {
        throw "Manual HITL approval failed closed."
    }

    $approval = Invoke-AriaApi -Method POST -Path "/api/tasks/$TaskId/hitl" -Body @{
        action = "approve"
        request_id = $requestId
        reason = "phase72_restart_resume_regression_manual_post_resume_approval"
        data = @{
            phase = "72"
            manual = $true
            post_resume = $true
        }
    }
    Save-Json -Value $approval -Path (Join-Path $RunRoot "hitl_approval_after_resume.json")
    if ([string]$approval.status -ne "accepted") {
        throw "Post-resume HITL approval was not accepted. Status: $($approval.status)"
    }
    Add-TimelineEvent -Timeline $Timeline -Event "hitl_approved_after_resume" -Data @{
        task_id = $TaskId
        request_id = $requestId
    }

    $finalState = Wait-ForTerminalTask -TaskId $TaskId -TimeoutSeconds $CompletionTimeoutSeconds
    Save-Json -Value $finalState -Path (Join-Path $RunRoot "task_final_state.json")
    if ([string]$finalState.status -ne "completed") {
        throw "Task did not complete. Final status: $($finalState.status)"
    }
    Add-TimelineEvent -Timeline $Timeline -Event "terminal_completed" -Data @{ task_id = $TaskId }

    $history = Invoke-AriaApi -Method GET -Path "/api/tasks/"
    Save-Json -Value $history -Path (Join-Path $RunRoot "task_history.json")
    $metrics = Invoke-AriaApi -Method GET -Path "/api/metrics/"
    Save-Json -Value $metrics -Path (Join-Path $RunRoot "dashboard_metrics.json")

    Add-TimelineEvent -Timeline $Timeline -Event "structured_result_verified" -Data @{ task_id = $TaskId }
    Save-Json -Value $Timeline -Path $TimelinePath

    $validation = Invoke-PythonValidation `
        -FinalStatePath (Join-Path $RunRoot "task_final_state.json") `
        -ValidationPath (Join-Path $RunRoot "phase72_validation.json")

    if (-not [bool]$validation.result_validation.ok) {
        throw "Structured result validation failed. See phase72_validation.json."
    }
    if (-not [bool]$validation.evidence_validation.ok) {
        throw "Evidence manifest validation failed. See phase72_validation.json."
    }
    Add-TimelineEvent -Timeline $Timeline -Event "evidence_verified" -Data @{
        manifest = [string]$validation.evidence_manifest_path
    }
    Save-Json -Value $Timeline -Path $TimelinePath

    $validation = Invoke-PythonValidation `
        -FinalStatePath (Join-Path $RunRoot "task_final_state.json") `
        -ValidationPath (Join-Path $RunRoot "phase72_validation.json")
    if (-not [bool]$validation.order_validation.ok) {
        throw "Restart-resume event ordering validation failed. See phase72_validation.json."
    }
    if (-not [bool]$validation.safety_scan.ok) {
        throw "Forbidden signature scan failed. See phase72_validation.json."
    }

    Save-Json -Value ([ordered]@{
        verdict = "RESTART_RESUME_REGRESSION_PASSED"
        task_id = $TaskId
        target_url = $TargetUrl
        evidence_manifest_path = [string]$validation.evidence_manifest_path
        run_root = $RunRoot
        backend_restarted = (-not $SkipBackendRestart)
        redis_restarted = (-not $SkipRedisRestart)
        manual_hitl_request_id = $requestId
        frontend_task_view = "$FrontendUrl/tasks/$TaskId"
    }) -Path $SummaryPath

    Write-Host "Phase 72 restart-resume regression passed."
    Write-Host "Run root: $RunRoot"
    Write-Host "Task ID: $TaskId"
    Write-Host "Evidence manifest: $($validation.evidence_manifest_path)"
}
finally {
    Pop-Location
}
