Write-Host "`n🚀 Starting Baba Local Zero VRAM AI Ecosystem`n" -ForegroundColor Cyan

# Ensure working directory is correct
Set-Location $PSScriptRoot

# Start Core API Engine
Write-Host "↳ Starting Engine & API Server..." -ForegroundColor Gray
Start-Process powershell -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSScriptRoot\scripts\start_api.ps1`"" -WindowStyle Hidden

# Start GUI
Write-Host "↳ Starting Desktop Interface..." -ForegroundColor Gray
Start-Process python -ArgumentList "interfaces/desktop/main.py"

# Start Telegram Bot
Write-Host "↳ Starting Telegram Bot..." -ForegroundColor Gray
Start-Process powershell -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSScriptRoot\scripts\start_bot.ps1`"" -WindowStyle Hidden

Write-Host "`n✅ All services started successfully" -ForegroundColor Green
Write-Host "`n   API: http://localhost:8000"
Write-Host "   GUI: Running in separate window`n"
