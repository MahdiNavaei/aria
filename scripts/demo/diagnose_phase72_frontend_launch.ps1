[CmdletBinding()]
param(
    [string]$BackendUrl = "http://127.0.0.1:8000",
    [string]$FrontendUrl = "http://127.0.0.1:5173",
    [string]$RepoRoot = "",
    [int]$FrontendPort = 5173,
    [switch]$DryRun,
    [switch]$StartFrontend
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Add-Type -AssemblyName System.Net.Http

if (-not $RepoRoot) {
    $scriptRoot = $PSScriptRoot
    if (-not $scriptRoot) {
        $scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
    }
    $RepoRoot = (Resolve-Path (Join-Path $scriptRoot "..\..")).Path
}

function Invoke-NoProxyGetStatus {
    param([Parameter(Mandatory = $true)][string]$Url)

    $handler = [System.Net.Http.HttpClientHandler]::new()
    $handler.UseProxy = $false
    $client = [System.Net.Http.HttpClient]::new($handler)
    $client.Timeout = [TimeSpan]::FromSeconds(5)
    try {
        $response = $client.GetAsync($Url).GetAwaiter().GetResult()
        return [pscustomobject]@{
            Url = $Url
            Ok = $response.IsSuccessStatusCode
            StatusCode = [int]$response.StatusCode
            Reason = $response.ReasonPhrase
            Error = $null
        }
    }
    catch {
        return [pscustomobject]@{
            Url = $Url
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

function Get-PortListener {
    param([Parameter(Mandatory = $true)][int]$Port)

    $connections = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
    foreach ($connection in $connections) {
        $process = Get-Process -Id $connection.OwningProcess -ErrorAction SilentlyContinue
        [pscustomobject]@{
            LocalAddress = $connection.LocalAddress
            LocalPort = $connection.LocalPort
            OwningProcess = $connection.OwningProcess
            ProcessName = if ($process) { $process.ProcessName } else { $null }
        }
    }
}

function Get-PackageScripts {
    param([Parameter(Mandatory = $true)][string]$PackageJsonPath)

    $package = Get-Content -LiteralPath $PackageJsonPath -Raw | ConvertFrom-Json
    $scripts = @()
    if ($package.PSObject.Properties.Name -contains "scripts") {
        foreach ($property in $package.scripts.PSObject.Properties) {
            $scripts += [pscustomobject]@{
                Name = $property.Name
                Command = [string]$property.Value
            }
        }
    }
    return $scripts
}

$frontendDir = Join-Path $RepoRoot "frontend"
$frontendPackage = Join-Path $frontendDir "package.json"
$rootPackage = Join-Path $RepoRoot "package.json"
$taskViewUrl = "$FrontendUrl/tasks/eb9cd3c8-ab49-4dfb-acbd-4172664196a5"
$launchCommand = "Set-Location `"$frontendDir`"; `$env:NEXT_PUBLIC_API_URL='$BackendUrl'; `$env:NEXT_PUBLIC_WS_URL='ws://127.0.0.1:8000/ws'; npm run dev -- --hostname 127.0.0.1 --port $FrontendPort"

Write-Host "ARIA Phase 72.9 frontend launch diagnostic"
Write-Host ""
Write-Host "Safety: read-only by default. Does not create tasks, call /resume, call /hitl, approve HITL, or run the restart-resume harness."
Write-Host ""
Write-Host "Repository root: $RepoRoot"
Write-Host "Frontend candidate: $frontendDir"
Write-Host "Frontend task view: $taskViewUrl"
Write-Host ""

if (Test-Path -LiteralPath $rootPackage) {
    Write-Host "Root package.json scripts:"
    $rootScripts = @(Get-PackageScripts -PackageJsonPath $rootPackage)
    if ($rootScripts.Count -eq 0) {
        Write-Host "  (none)"
    }
    else {
        $rootScripts | ForEach-Object { Write-Host "  $($_.Name): $($_.Command)" }
    }
}
else {
    Write-Host "Root package.json: missing"
}

if (Test-Path -LiteralPath $frontendPackage) {
    Write-Host ""
    Write-Host "Frontend package.json scripts:"
    $frontendScripts = @(Get-PackageScripts -PackageJsonPath $frontendPackage)
    if ($frontendScripts.Count -eq 0) {
        Write-Host "  (none)"
    }
    else {
        $frontendScripts | ForEach-Object { Write-Host "  $($_.Name): $($_.Command)" }
    }
}
else {
    Write-Host ""
    Write-Host "Frontend package.json: missing"
}

Write-Host ""
Write-Host "Port listeners:"
foreach ($port in @($FrontendPort, 3000, 8000 | Select-Object -Unique)) {
    $listeners = @(Get-PortListener -Port $port)
    if ($listeners.Count -eq 0) {
        Write-Host "  ${port}: no TCP listener"
    }
    else {
        foreach ($listener in $listeners) {
            Write-Host "  ${port}: pid=$($listener.OwningProcess) process=$($listener.ProcessName) address=$($listener.LocalAddress)"
        }
    }
}

Write-Host ""
Write-Host "No-proxy HTTP checks:"
foreach ($url in @("$BackendUrl/health/", $FrontendUrl, $taskViewUrl)) {
    $status = Invoke-NoProxyGetStatus -Url $url
    if ($status.Ok) {
        Write-Host "  $($status.Url): HTTP $($status.StatusCode) $($status.Reason)"
    }
    else {
        Write-Host "  $($status.Url): unavailable status=$($status.StatusCode) error=$($status.Error)"
    }
}

Write-Host ""
Write-Host "Discovered frontend serving model:"
if (Test-Path -LiteralPath $frontendPackage) {
    Write-Host "  Separate Next.js frontend project under frontend/."
    Write-Host "  Recommended Phase 72 proof launch command:"
    Write-Host "  $launchCommand"
}
else {
    Write-Host "  No launchable frontend package was found."
}

if ($DryRun) {
    Write-Host ""
    Write-Host "Dry run complete. No frontend process was started."
    exit 0
}

if ($StartFrontend) {
    if (-not (Test-Path -LiteralPath $frontendPackage)) {
        throw "Cannot start frontend because frontend\package.json was not found."
    }
    $existing = @(Get-PortListener -Port $FrontendPort)
    if ($existing.Count -gt 0) {
        throw "Refusing to start frontend because port $FrontendPort already has a listener."
    }

    $env:NEXT_PUBLIC_API_URL = $BackendUrl
    $env:NEXT_PUBLIC_WS_URL = "ws://127.0.0.1:8000/ws"
    $process = Start-Process `
        -FilePath "npm.cmd" `
        -ArgumentList @("run", "dev", "--", "--hostname", "127.0.0.1", "--port", "$FrontendPort") `
        -WorkingDirectory $frontendDir `
        -WindowStyle Hidden `
        -PassThru

    Write-Host "Started frontend dev server pid=$($process.Id)."
    Write-Host "Task View URL: $taskViewUrl"
}
