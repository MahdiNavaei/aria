# Ollama runtime optimization (Windows)
# Run before launching ARIA services.

Write-Host "Applying Ollama runtime optimizations..." -ForegroundColor Cyan

$env:OLLAMA_FLASH_ATTENTION = "1"
$env:OLLAMA_KEEP_ALIVE = "-1"
$env:OLLAMA_MAX_LOADED_MODELS = "1"
$env:OLLAMA_NUM_PARALLEL = "1"
$env:OLLAMA_CONTEXT_LENGTH = "4096"
$env:OLLAMA_MODELS = "E:\Programs\.ollama\models"
$env:CUDA_VISIBLE_DEVICES = "0"

Write-Host "Restarting Ollama..." -ForegroundColor Cyan
taskkill /IM ollama.exe /F 2>$null
Start-Sleep -Seconds 2
Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Hidden

Write-Host "Done. Suggested warmup commands:" -ForegroundColor Green
Write-Host '  ollama run aria-brain "ok"' -ForegroundColor Yellow
Write-Host '  ollama run aria-persian-chat "ok"' -ForegroundColor Yellow
Write-Host '  ollama run aria-eye "ok"' -ForegroundColor Yellow
Write-Host '  ollama run gemma3:4b "ok"' -ForegroundColor Yellow
