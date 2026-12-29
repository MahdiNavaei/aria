param(
    [string]$TaskName = "ARIA-QLoRA-Background-Worker",
    [int]$EveryMinutes = 45,
    [switch]$Unregister
)

$ErrorActionPreference = "Stop"

if ($Unregister) {
    try {
        schtasks /Delete /TN $TaskName /F | Out-Null
        Write-Host "Removed task: $TaskName" -ForegroundColor Yellow
    }
    catch {
        Write-Host "Task not found or could not be removed: $TaskName" -ForegroundColor DarkYellow
    }
    exit 0
}

$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$python = Join-Path $root ".venv\Scripts\python.exe"
$worker = Join-Path $root "scripts\llm\qlora_background_worker.py"

if (-not (Test-Path $python)) {
    throw "Python venv not found: $python"
}
if (-not (Test-Path $worker)) {
    throw "Worker script not found: $worker"
}

$escapedPy = '"' + $python.Replace('"', '""') + '"'
$escapedWorker = '"' + $worker.Replace('"', '""') + '"'
# Keep command minimal for schtasks parser compatibility.
$taskRunCmd = ('{0} {1} --once' -f $escapedPy, $escapedWorker)

$result = schtasks /Create `
    /TN $TaskName `
    /SC MINUTE `
    /MO $EveryMinutes `
    /TR $taskRunCmd `
    /RL LIMITED `
    /F 2>&1

if ($LASTEXITCODE -ne 0) {
    throw "Failed to register task: $result"
}

Write-Host "Registered task: $TaskName (every $EveryMinutes minutes)" -ForegroundColor Green
Write-Host "Command: $taskRunCmd"
