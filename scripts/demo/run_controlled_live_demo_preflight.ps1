[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$python = Join-Path $repoRoot ".venv\Scripts\python.exe"
$repoSrc = Join-Path $repoRoot "src"
$manifest = Join-Path $repoRoot "data\artifacts\evidence\2026-06-04\b8cb9b68\step_2\evb_159983e8eb081627\manifest.json"
$requiredPythonMajor = 3
$requiredPythonMinor = 11
$targetUrl = "https://www.python.org/downloads/"
$controlledGoal = "Navigate to $targetUrl and extract the page title, main downloads header, current visible Python version or release text, primary download text, release date if visible, standalone installer text, alternate OS links text, testing release links text, and release notes label. Do not click anything. Do not submit anything. Do not log in. Do not apply to jobs. Do not interact with irreversible external systems."
$requiredServices = @("redis", "qdrant", "redpanda")
$results = [System.Collections.Generic.List[object]]::new()

function Add-CheckResult {
    param(
        [Parameter(Mandatory = $true)]
        [ValidateSet("PASS", "WARN", "FAIL")]
        [string]$Status,
        [Parameter(Mandatory = $true)]
        [string]$Check,
        [Parameter(Mandatory = $true)]
        [string]$Detail
    )

    $results.Add([pscustomobject]@{
        Status = $Status
        Check = $Check
        Detail = $Detail
    })
    Write-Host ("[{0}] {1}: {2}" -f $Status, $Check, $Detail)
}

function Test-HttpEndpoint {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Name,
        [Parameter(Mandatory = $true)]
        [string]$Uri
    )

    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri $Uri -TimeoutSec 3
        Add-CheckResult -Status "PASS" -Check $Name -Detail ("reachable ({0})" -f [int]$response.StatusCode)
    }
    catch {
        Add-CheckResult -Status "WARN" -Check $Name -Detail "not reachable; start it manually before the demo"
    }
}

Write-Host "ARIA controlled live demo preflight"
Write-Host "Repository: $repoRoot"
Write-Host "Mode: read-only checks only; this script does not start services, open a browser, approve HITL, or submit a task."
Write-Host ""

if (Test-Path -LiteralPath $python) {
    $versionOutput = & $python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')" 2>&1
    if ($LASTEXITCODE -eq 0) {
        $versionText = ($versionOutput | Select-Object -Last 1).ToString().Trim()
        $parts = $versionText.Split(".")
        $major = [int]$parts[0]
        $minor = [int]$parts[1]
        if ($major -gt $requiredPythonMajor -or ($major -eq $requiredPythonMajor -and $minor -ge $requiredPythonMinor)) {
            Add-CheckResult -Status "PASS" -Check "Python version" -Detail $versionText
        }
        else {
            Add-CheckResult -Status "FAIL" -Check "Python version" -Detail ("{0}; requires >= {1}.{2}" -f $versionText, $requiredPythonMajor, $requiredPythonMinor)
        }
    }
    else {
        Add-CheckResult -Status "FAIL" -Check "Python version" -Detail (($versionOutput | Out-String).Trim())
    }

    $pythonPathEntries = @()
    if (-not [string]::IsNullOrWhiteSpace($env:PYTHONPATH)) {
        $pythonPathEntries = $env:PYTHONPATH.Split([System.IO.Path]::PathSeparator, [System.StringSplitOptions]::RemoveEmptyEntries)
    }
    $hasRepoSrc = $false
    foreach ($entry in $pythonPathEntries) {
        try {
            $resolvedEntry = (Resolve-Path -LiteralPath $entry -ErrorAction Stop).Path
            if ($resolvedEntry.Equals($repoSrc, [System.StringComparison]::OrdinalIgnoreCase)) {
                $hasRepoSrc = $true
                break
            }
        }
        catch {
            continue
        }
    }
    if ($hasRepoSrc) {
        Add-CheckResult -Status "PASS" -Check "PYTHONPATH" -Detail $repoSrc
    }
    else {
        Add-CheckResult -Status "FAIL" -Check "PYTHONPATH" -Detail ("must include repository src path: {0}" -f $repoSrc)
    }

    $importOutput = & $python -c "import pathlib, aria; print(pathlib.Path(aria.__file__).resolve())" 2>&1
    if ($LASTEXITCODE -eq 0) {
        $resolvedImport = ($importOutput | Select-Object -Last 1).ToString().Trim()
        if ($resolvedImport.StartsWith($repoRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
            Add-CheckResult -Status "PASS" -Check "Editable import" -Detail $resolvedImport
        }
        else {
            Add-CheckResult -Status "FAIL" -Check "Editable import" -Detail "aria resolves outside this repository: $resolvedImport"
        }
    }
    else {
        Add-CheckResult -Status "FAIL" -Check "Editable import" -Detail (($importOutput | Out-String).Trim())
    }
}
else {
    Add-CheckResult -Status "FAIL" -Check "Repository Python" -Detail "missing .venv\Scripts\python.exe"
}

$dockerCommand = Get-Command docker -ErrorAction SilentlyContinue
if ($null -eq $dockerCommand) {
    Add-CheckResult -Status "FAIL" -Check "Docker" -Detail "docker command not found"
}
else {
    $dockerInfo = & docker info --format "{{.ServerVersion}}" 2>&1
    if ($LASTEXITCODE -ne 0) {
        Add-CheckResult -Status "FAIL" -Check "Docker" -Detail "Docker engine is not reachable"
    }
    else {
        Add-CheckResult -Status "PASS" -Check "Docker" -Detail ("engine reachable ({0})" -f (($dockerInfo | Select-Object -Last 1).ToString().Trim()))
        foreach ($service in $requiredServices) {
            $containerId = & docker compose --project-directory $repoRoot ps -q $service 2>$null
            if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace(($containerId | Out-String))) {
                Add-CheckResult -Status "FAIL" -Check "Docker service $service" -Detail "container is not running"
                continue
            }

            $containerIdText = ($containerId | Select-Object -First 1).ToString().Trim()
            $serviceState = & docker inspect --format "{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}" $containerIdText 2>$null
            $serviceStateText = ($serviceState | Select-Object -Last 1).ToString().Trim()
            if ($LASTEXITCODE -eq 0 -and $serviceStateText -in @("healthy", "running")) {
                Add-CheckResult -Status "PASS" -Check "Docker service $service" -Detail $serviceStateText
            }
            else {
                Add-CheckResult -Status "FAIL" -Check "Docker service $service" -Detail ("state is {0}" -f $serviceStateText)
            }
        }
    }
}

Test-HttpEndpoint -Name "Backend health" -Uri "http://127.0.0.1:8000/health"
Test-HttpEndpoint -Name "Frontend" -Uri "http://127.0.0.1:3000/"

$scanRoots = @("src", "config", "scripts", "frontend", "docker-compose.yml", "pyproject.toml") |
    ForEach-Object { Join-Path $repoRoot $_ } |
    Where-Object { Test-Path -LiteralPath $_ }
$legacyPatterns = @(
    ("D:\Projects\" + "WorkFinder"),
    ("D:/Projects/" + "WorkFinder")
)
$activeMatches = [System.Collections.Generic.List[string]]::new()
$rgCommand = Get-Command rg -ErrorAction SilentlyContinue
if ($null -eq $rgCommand) {
    Add-CheckResult -Status "WARN" -Check "Active WorkFinder path scan" -Detail "rg command not found; scan not performed"
}
else {
    foreach ($pattern in $legacyPatterns) {
        $scanOutput = & rg --line-number --fixed-strings --glob "!*.md" --glob "!node_modules/**" --glob "!.next/**" --glob "!scripts/demo/run_controlled_live_demo_preflight.ps1" -- $pattern $scanRoots 2>$null
        if ($LASTEXITCODE -eq 0) {
            foreach ($line in $scanOutput) {
                $activeMatches.Add($line.ToString())
            }
        }
        elseif ($LASTEXITCODE -ne 1) {
            Add-CheckResult -Status "WARN" -Check "Active WorkFinder path scan" -Detail "rg returned an unexpected error"
        }
    }

    if ($activeMatches.Count -eq 0) {
        Add-CheckResult -Status "PASS" -Check "Active WorkFinder path scan" -Detail "no active legacy path references found"
    }
    else {
        Add-CheckResult -Status "FAIL" -Check "Active WorkFinder path scan" -Detail ("found {0} active references" -f $activeMatches.Count)
        $activeMatches | ForEach-Object { Write-Host "    $_" }
    }
}

if ($env:NODE_TLS_REJECT_UNAUTHORIZED -eq "0") {
    Add-CheckResult -Status "FAIL" -Check "NODE_TLS_REJECT_UNAUTHORIZED" -Detail "set to 0 in the current process; unset it before frontend, Playwright, or demo execution"
}
else {
    Add-CheckResult -Status "PASS" -Check "NODE_TLS_REJECT_UNAUTHORIZED" -Detail "not set to 0 in the current process"
}

if (-not (Test-Path -LiteralPath $manifest)) {
    Add-CheckResult -Status "FAIL" -Check "Authoritative evidence" -Detail "checkpoint [69] final manifest is missing"
}
elseif (-not (Test-Path -LiteralPath $python)) {
    Add-CheckResult -Status "FAIL" -Check "Authoritative evidence" -Detail "cannot verify without repository Python"
}
else {
    $verifyCode = "import json, sys; from aria.core.artifacts.evidence_bundle import verify_evidence_bundle; print(json.dumps(verify_evidence_bundle(sys.argv[1]), sort_keys=True))"
    $verifyOutput = & $python -c $verifyCode $manifest 2>&1
    if ($LASTEXITCODE -eq 0 -and ($verifyOutput | Out-String) -match '"ok": true') {
        Add-CheckResult -Status "PASS" -Check "Authoritative evidence" -Detail (($verifyOutput | Select-Object -Last 1).ToString().Trim())
    }
    else {
        Add-CheckResult -Status "FAIL" -Check "Authoritative evidence" -Detail (($verifyOutput | Out-String).Trim())
    }
}

$passCount = @($results | Where-Object Status -eq "PASS").Count
$warnCount = @($results | Where-Object Status -eq "WARN").Count
$failCount = @($results | Where-Object Status -eq "FAIL").Count

Write-Host ""
Write-Host ("Summary: {0} PASS, {1} WARN, {2} FAIL" -f $passCount, $warnCount, $failCount)
Write-Host ""
Write-Host "Exact controlled goal:"
Write-Host $controlledGoal
Write-Host ""
Write-Host "Operator instructions:"
Write-Host "1. Resolve every FAIL and review every WARN."
Write-Host "2. Start services manually using Docs/demo/controlled-live-demo/RUNBOOK.md."
Write-Host "3. Select Generic and submit only the exact goal above."
Write-Host "4. Inspect and manually approve only web.navigate to $targetUrl."
Write-Host "5. Require structured fields, exact URL, completed status, backend task history, dashboard visibility, and a verified evidence manifest."

if ($failCount -gt 0) {
    exit 1
}

exit 0
