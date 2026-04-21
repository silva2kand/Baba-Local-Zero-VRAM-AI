Set-Location -LiteralPath $PSScriptRoot

function Test-HttpOk([string]$url) {
    try {
        return (Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 -Uri $url).StatusCode -eq 200
    } catch {
        return $false
    }
}

$repo = $PSScriptRoot
$engineExe = Join-Path $repo "engine\llama-server.exe"
$python = Join-Path $repo ".venv\Scripts\python.exe"
$model = "BabaDesktop\models\model.gguf"

Write-Host "Starting Baba stack..." -ForegroundColor Cyan

if (Test-Path -LiteralPath $engineExe) {
    if (!(Test-HttpOk "http://127.0.0.1:8080/health")) {
        Start-Process -FilePath $engineExe -WorkingDirectory $repo -ArgumentList "-m `"$model`" --host 127.0.0.1 --port 8080 -c 8192 -ngl 0 --threads 0"
    }
} else {
    Write-Host "Missing: $engineExe" -ForegroundColor Red
}

if (Test-Path -LiteralPath $python) {
    if (!(Test-HttpOk "http://127.0.0.1:8081/health")) {
        Start-Process -FilePath $python -WorkingDirectory $repo -ArgumentList "-m uvicorn core.api:app --host 127.0.0.1 --port 8081 --log-level warning"
    }
    if (!(Test-HttpOk "http://127.0.0.1:8000/ui/index.html")) {
        Start-Process -FilePath $python -WorkingDirectory $repo -ArgumentList "baba-os\orchestrator\main.py"
    }
} else {
    Write-Host "Missing: $python" -ForegroundColor Red
}

Write-Host "Engine: http://127.0.0.1:8080" -ForegroundColor Gray
Write-Host "API: http://127.0.0.1:8081/docs" -ForegroundColor Gray
Write-Host "Orchestrator: http://127.0.0.1:8000/ui" -ForegroundColor Gray
