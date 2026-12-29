param(
    [switch]$NoDocker,
    [string[]]$Services = @("redis", "redpanda", "qdrant"),
    [int]$ApiPortOffsetMax = 50,
    [int]$UiPortOffsetMax = 50,
    [int]$DependencyWaitSeconds = 40
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "../..")).Path

function Test-PortBusy([int]$Port) {
    $pattern = "^\s*TCP\s+\S+:$Port\s+\S+\s+LISTENING\s+\d+\s*$"
    @(netstat -ano -p TCP | Select-String -Pattern $pattern).Count -gt 0
}

function Resolve-Port([int]$Preferred, [int]$MaxOffset) {
    for ($i = 0; $i -le $MaxOffset; $i++) {
        $candidate = $Preferred + $i
        if (-not (Test-PortBusy $candidate)) {
            return $candidate
        }
    }
    throw "No free port found in range $Preferred..$($Preferred + $MaxOffset)"
}

function Wait-TcpPort([string]$HostName, [int]$Port, [int]$TimeoutSeconds) {
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $client = New-Object System.Net.Sockets.TcpClient
            $async = $client.BeginConnect($HostName, $Port, $null, $null)
            $connected = $async.AsyncWaitHandle.WaitOne(500)
            if ($connected -and $client.Connected) {
                $client.EndConnect($async)
                $client.Close()
                return $true
            }
            $client.Close()
        }
        catch {
        }
        Start-Sleep -Milliseconds 400
    }
    return $false
}

function Should-AutoDocker {
    if ($NoDocker) {
        return $false
    }
    $raw = $env:ARIA_AUTO_DOCKER
    if ([string]::IsNullOrWhiteSpace($raw)) {
        return $true
    }
    $normalized = $raw.Trim().ToLowerInvariant()
    return -not @("0", "false", "no", "off").Contains($normalized)
}

function Should-AutoStartQLoRAWorker {
    $raw = $env:ARIA_QLORA_WORKER_AUTOSTART
    if ([string]::IsNullOrWhiteSpace($raw)) {
        return $true
    }
    $normalized = $raw.Trim().ToLowerInvariant()
    return -not @("0", "false", "no", "off").Contains($normalized)
}

function Test-QLoRAWorkerRunning {
    try {
        $matches = Get-CimInstance Win32_Process -ErrorAction Stop | Where-Object {
            $_.CommandLine -and $_.CommandLine.ToLowerInvariant().Contains("qlora_background_worker.py")
        }
        return @($matches).Count -gt 0
    }
    catch {
        return $false
    }
}

function Start-InfraIfNeeded {
    if (-not (Should-AutoDocker)) {
        Write-Host "Docker auto-start skipped (ARIA_AUTO_DOCKER disabled)."
        return
    }

    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        Write-Host "Docker CLI not found; continuing without auto infra startup."
        return
    }

    $resolvedServices = @()
    foreach ($svc in $Services) {
        if ($svc -eq "kafka") {
            $resolvedServices += "redpanda"
        }
        else {
            $resolvedServices += $svc
        }
    }
    $resolvedServices = $resolvedServices | Select-Object -Unique

    Push-Location $root
    try {
        $null = docker info 2>$null
    }
    catch {
        Write-Host "Docker daemon is not running; continuing without auto infra startup."
        return
    }

    try {
        $null = docker compose version 2>$null
    }
    catch {
        Write-Host "docker compose unavailable; continuing without auto infra startup."
        return
    }

    try {
        if ($Services -contains "kafka" -and -not ($Services -contains "redpanda")) {
            Write-Host "Service alias applied: kafka -> redpanda"
        }
        Write-Host "Starting infrastructure: $($resolvedServices -join ', ') ..."
        docker compose up -d @resolvedServices | Out-Host

        if ($resolvedServices -contains "redis") {
            if (Wait-TcpPort -HostName "127.0.0.1" -Port 6379 -TimeoutSeconds $DependencyWaitSeconds) {
                Write-Host "Redis is reachable on localhost:6379"
            }
            else {
                Write-Host "Redis did not become reachable in time; backend will use fallback mode."
            }
        }

        if ($resolvedServices -contains "redpanda") {
            if (Wait-TcpPort -HostName "127.0.0.1" -Port 9092 -TimeoutSeconds $DependencyWaitSeconds) {
                Write-Host "Kafka-compatible broker is reachable on localhost:9092"
            }
            else {
                Write-Host "Broker did not become reachable in time; Kafka checks may fail."
            }
        }
    }
    catch {
        Write-Host "Auto infra startup failed: $($_.Exception.Message)"
    }
    finally {
        Pop-Location
    }
}

$apiPreferred = if ($env:ARIA_API_PORT) { [int]$env:ARIA_API_PORT } else { 8000 }
$uiPreferred = if ($env:ARIA_UI_PORT) { [int]$env:ARIA_UI_PORT } else { 3000 }

$apiPort = Resolve-Port $apiPreferred $ApiPortOffsetMax
$uiPort = Resolve-Port $uiPreferred $UiPortOffsetMax

$python = Join-Path $root ".venv\Scripts\python.exe"
$frontendDir = Join-Path $root "frontend"

if (-not (Test-Path $python)) {
    throw ".venv\Scripts\python.exe not found. Create the venv first."
}

if (-not (Test-Path (Join-Path $frontendDir "package.json"))) {
    throw "frontend\package.json not found."
}

Start-InfraIfNeeded

$backend = $null
$frontend = $null
$qloraWorker = $null
$manageQloRaWorker = $false

try {
    $backend = Start-Process `
        -FilePath $python `
        -ArgumentList @("-m", "uvicorn", "aria.api.main:app", "--host", "0.0.0.0", "--port", $apiPort, "--ws", "wsproto") `
        -WorkingDirectory $root `
        -NoNewWindow `
        -PassThru

    $env:NEXT_PUBLIC_API_URL = "http://localhost:$apiPort"
    $env:NEXT_PUBLIC_WS_URL = "ws://localhost:$apiPort/ws"

    $frontend = Start-Process `
        -FilePath "npm.cmd" `
        -ArgumentList @("run", "dev", "--", "--port", $uiPort) `
        -WorkingDirectory $frontendDir `
        -NoNewWindow `
        -PassThru

    if (Should-AutoStartQLoRAWorker) {
        $qloraWorkerScript = Join-Path $root "scripts\llm\qlora_background_worker.py"
        if (Test-Path $qloraWorkerScript) {
            if (Test-QLoRAWorkerRunning) {
                Write-Host "QLoRA background worker already running; skipping auto-start."
            }
            else {
                $qloraWorker = Start-Process `
                    -FilePath $python `
                    -ArgumentList @($qloraWorkerScript) `
                    -WorkingDirectory $root `
                    -NoNewWindow `
                    -PassThru
                $manageQloRaWorker = $true
                Write-Host "QLoRA background worker started (pid=$($qloraWorker.Id))."
            }
        }
        else {
            Write-Host "QLoRA background worker script not found; skipping."
        }
    }
    else {
        Write-Host "QLoRA worker auto-start skipped (ARIA_QLORA_WORKER_AUTOSTART disabled)."
    }

    Write-Host ""
    if ($apiPort -ne $apiPreferred) {
        Write-Host "API preferred port $apiPreferred was busy, switched to $apiPort"
    }
    if ($uiPort -ne $uiPreferred) {
        Write-Host "UI preferred port $uiPreferred was busy, switched to $uiPort"
    }
    Write-Host "ARIA backend:  http://localhost:$apiPort"
    Write-Host "ARIA frontend: http://localhost:$uiPort"
    Write-Host "Press Ctrl+C to stop both services."

    while ($true) {
        Start-Sleep -Seconds 1
        if (($backend -and $backend.HasExited) -or ($frontend -and $frontend.HasExited)) {
            break
        }
    }
}
finally {
    foreach ($p in @($backend, $frontend)) {
        if ($p -and -not $p.HasExited) {
            Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
        }
    }
    if ($manageQloRaWorker -and $qloraWorker -and -not $qloraWorker.HasExited) {
        Stop-Process -Id $qloraWorker.Id -Force -ErrorAction SilentlyContinue
    }
}
