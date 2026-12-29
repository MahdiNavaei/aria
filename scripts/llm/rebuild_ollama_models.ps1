param(
    [switch]$SkipPull,
    [switch]$SkipVisionPull
)

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$modelfiles = Join-Path $root "config\ollama"

Write-Host ("=" * 70) -ForegroundColor Cyan
Write-Host "Rebuilding ARIA Ollama Runtime Models" -ForegroundColor Cyan
Write-Host ("=" * 70) -ForegroundColor Cyan

if (-not $SkipPull) {
    Write-Host "`nPulling base text model (qwen2.5:7b)..." -ForegroundColor Yellow
    ollama pull qwen2.5:7b
    Write-Host "`nPulling base coder model (qwen2.5-coder:7b)..." -ForegroundColor Yellow
    ollama pull qwen2.5-coder:7b
    Write-Host "`nPulling reasoning model (deepseek-r1:7b)..." -ForegroundColor Yellow
    ollama pull deepseek-r1:7b
}

if (-not $SkipVisionPull) {
    Write-Host "`nPulling base vision model (gemma3:4b)..." -ForegroundColor Yellow
    ollama pull gemma3:4b
    Write-Host "`nPulling advanced vision model (qwen3-vl:4b)..." -ForegroundColor Yellow
    ollama pull qwen3-vl:4b
}

$buildOrder = @(
    @{ Name = "aria-brain"; File = "Modelfile.brain" },
    @{ Name = "aria-coder"; File = "Modelfile.coder" },
    @{ Name = "aria-eye"; File = "Modelfile.eye" },
    @{ Name = "aria-persian-chat"; File = "Modelfile.persian" },
    @{ Name = "aria-brain-persian"; File = "Modelfile.brain-persian" },
    @{ Name = "aria-reasoning"; File = "Modelfile.reasoning" }
)

foreach ($entry in $buildOrder) {
    $name = $entry.Name
    $file = Join-Path $modelfiles $entry.File
    if (-not (Test-Path $file)) {
        Write-Host "Skipping $name (missing $file)" -ForegroundColor DarkYellow
        continue
    }

    Write-Host "`nCreating $name from $($entry.File)..." -ForegroundColor Yellow
    ollama create $name -f $file
}

Write-Host "`nSmoke test models..." -ForegroundColor Yellow
$smokeModels = @("aria-brain", "aria-coder", "aria-persian-chat", "aria-eye")
foreach ($model in $smokeModels) {
    try {
        $body = @{
            model = $model
            messages = @(@{ role = "user"; content = "Reply with OK" })
            stream = $false
            options = @{ temperature = 0; num_predict = 8 }
        } | ConvertTo-Json -Depth 6 -Compress
        $null = Invoke-RestMethod -Uri "http://localhost:11434/api/chat" -Method Post -Body $body -ContentType "application/json" -TimeoutSec 120
        Write-Host "OK: $model" -ForegroundColor Green
    }
    catch {
        Write-Host "FAIL: $model => $_" -ForegroundColor Red
    }
}

Write-Host "`nRegistered models:" -ForegroundColor Yellow
ollama list
