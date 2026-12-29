# ARIA startup script (Windows)
# - applies Ollama runtime tuning
# - starts Ollama server
# - preloads primary runtime models

Write-Host ("=" * 68) -ForegroundColor Cyan
Write-Host "ARIA Startup (Optimized Local LLM Stack)" -ForegroundColor Cyan
Write-Host ("=" * 68) -ForegroundColor Cyan

$env:OLLAMA_FLASH_ATTENTION = "1"
$env:OLLAMA_KEEP_ALIVE = "-1"
$env:OLLAMA_NUM_PARALLEL = "1"
$env:OLLAMA_MAX_LOADED_MODELS = "2"
$env:OLLAMA_MODELS = "E:\Programs\.ollama\models"
$env:OLLAMA_CONTEXT_LENGTH = "4096"

Write-Host "`nRestarting Ollama..." -ForegroundColor Yellow
taskkill /IM ollama.exe /F 2>$null
Start-Sleep -Seconds 2
Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Hidden
Start-Sleep -Seconds 5

$modelsToPreload = @(
    "aria-brain",
    "aria-persian-chat",
    "aria-eye"
)

foreach ($model in $modelsToPreload) {
    Write-Host "`nPreloading $model ..." -ForegroundColor Yellow
    $start = Get-Date
    try {
        $body = @{
            model = $model
            messages = @(@{ role = "user"; content = "OK" })
            stream = $false
            options = @{ num_predict = 1; temperature = 0 }
            keep_alive = -1
        } | ConvertTo-Json -Depth 6 -Compress

        $null = Invoke-RestMethod `
            -Uri "http://localhost:11434/api/chat" `
            -Method POST `
            -Body $body `
            -ContentType "application/json" `
            -TimeoutSec 180

        $elapsed = ((Get-Date) - $start).TotalSeconds
        Write-Host "Loaded $model in $([math]::Round($elapsed, 1))s" -ForegroundColor Green
    }
    catch {
        Write-Host "Failed to preload $model: $_" -ForegroundColor Red
    }
}

Write-Host "`nGPU Status:" -ForegroundColor Yellow
nvidia-smi --query-gpu=name,memory.used,memory.free,utilization.gpu --format=csv,noheader

Write-Host "`nLoaded Models:" -ForegroundColor Yellow
ollama ps

Write-Host ""
Write-Host ("=" * 68) -ForegroundColor Cyan
Write-Host "ARIA ready. Start API: uvicorn aria.api.main:app --host 0.0.0.0 --port 8000" -ForegroundColor Green
Write-Host "Start UI: cd frontend; npm run dev" -ForegroundColor Green
Write-Host ("=" * 68) -ForegroundColor Cyan
