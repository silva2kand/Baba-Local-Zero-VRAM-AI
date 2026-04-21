@echo off
REM ================================================================
REM Universal Zero-VRAM AI - All-in-One Installer
REM Downloads server, creates scripts, registers Windows service
REM ================================================================

set INSTALL_DIR=C:\AI\universal
set SERVER_URL=https://github.com/mozilla-ai/llamafile/releases/download/0.10.0/llamafile-server.exe

echo ================================================================
echo Universal Zero-VRAM AI Installer
echo ================================================================
echo.

REM Create directory
if not exist "%INSTALL_DIR%" (
    echo [1/5] Creating directory: %INSTALL_DIR%
    mkdir "%INSTALL_DIR%"
) else (
    echo [1/5] Directory exists: %INSTALL_DIR%
)

cd /d "%INSTALL_DIR%"

REM Download server
echo [2/5] Downloading llamafile server...
if not exist "server.exe" (
    powershell -Command "Invoke-WebRequest -Uri '%SERVER_URL%' -OutFile 'server.exe'"
    if errorlevel 1 (
        echo ERROR: Failed to download server.exe
        pause
        exit /b 1
    )
    echo Downloaded server.exe
) else (
    echo server.exe already exists, skipping download
)

REM Create start.bat
echo [3/5] Creating start.bat...
(
echo @echo off
echo echo ================================================
echo echo Universal Zero-VRAM AI Server
echo echo Any model, any size, CPU-only, full API + Web UI
echo echo ================================================
echo.
echo set MODEL=model.gguf
echo.
echo if not exist "%%MODEL%%" ^(
echo     echo.
echo     echo ❌ No model.gguf found^!
echo     echo.
echo     echo Download any GGUF model and rename it to model.gguf
echo     echo Examples:
echo     echo - Small/fast:   Qwen2.5-7B-Instruct-Q4_K_M.gguf
echo     echo - Medium:       Llama-3.3-70B-Instruct-Q3_K_M.gguf
echo     echo - Large:        Qwen2.5-72B-Instruct-Q4_K_M.gguf ^(needs 40GB+ RAM^)
echo     echo - Huge:         405B models with heavy quant ^(IQ2_XXS etc.^)
echo     echo.
echo     echo Download from: https://huggingface.co/models?search=gguf
echo     pause
echo     exit
echo ^)
echo.
echo server.exe ^
echo   -m %%MODEL%% ^
echo   --port 8080 ^
echo   --host 127.0.0.1 ^
echo   --n-gpu-layers 0 ^
echo   --mmap ^
echo   --cache-type-k q4_0 ^
echo   --cache-type-v q4_0 ^
echo   --threads 0 ^
echo   --parallel 4 ^
echo   --ctx-size 32768 ^
echo   --spec-type ngram-map-k ^
echo   --spec-ngram-size-n 12 ^
echo   --spec-ngram-size-m 48 ^
echo   --log-disable
echo.
echo pause
) > start.bat

REM Create run.ps1
echo [4/5] Creating run.ps1...
(
echo $ErrorActionPreference = "Continue"
echo $MODEL = "model.gguf"
echo.
echo while ($true^) {
echo     Write-Host "🚀 Starting Universal Zero-VRAM Server..." -ForegroundColor Green
echo     Write-Host "Model: $MODEL ^| CPU-only ^| mmap streaming" -ForegroundColor Cyan
echo.
echo     .\server.exe -m $MODEL --port 8080 --host 127.0.0.1 --n-gpu-layers 0 --mmap --cache-type-k q4_0 --cache-type-v q4_0 --threads 0 --parallel 4 --ctx-size 32768 --spec-type ngram-map-k --spec-ngram-size-n 12 --spec-ngram-size-m 48 --log-disable
echo.
echo     Write-Host "⚠️ Server stopped. Restarting in 3 seconds..." -ForegroundColor Yellow
echo     Start-Sleep -Seconds 3
echo }
) > run.ps1

REM Create ai_client.py
echo [4.5/5] Creating ai_client.py...
(
echo import requests
echo.
echo class UniversalAI:
echo     def __init__(self, base_url="http://127.0.0.1:8080/v1"^):
echo         self.url = f"{base_url}/chat/completions"
echo         self.headers = {"Content-Type": "application/json"}
echo.
echo     def ask(self, prompt: str, max_tokens=1024, temp=0.7, model="local"^):
echo         data = {
echo             "model": model,
echo             "messages": [{"role": "user", "content": prompt}],
echo             "max_tokens": max_tokens,
echo             "temperature": temp,
echo             "stream": False
echo         }
echo         r = requests.post(self.url, headers=self.headers, json=data, timeout=180^)
echo         r.raise_for_status(^)
echo         return r.json(^)["choices"][0]["message"]["content"]
echo.
echo # Usage
echo if __name__ == "__main__":
echo     ai = UniversalAI(^)
echo     print(ai.ask("Explain quantum computing in simple terms."^)^)
) > ai_client.py

REM Register Windows service
echo [5/5] Registering Windows service...
powershell -Command "$action = New-ScheduledTaskAction -Execute 'pwsh.exe' -Argument '-NoProfile -ExecutionPolicy Bypass -File %INSTALL_DIR%\run.ps1'; $trigger = New-ScheduledTaskTrigger -AtStartup; $principal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest; Register-ScheduledTask -TaskName 'UniversalZeroVRAM-AI' -Action $action -Trigger $trigger -Principal $principal -Force"

if errorlevel 1 (
    echo WARNING: Failed to register Windows service (may require admin)
    echo Run this script as Administrator to auto-register the service
) else (
    echo Windows service registered successfully
)

echo.
echo ================================================================
echo ✅ Installation Complete!
echo ================================================================
echo.
echo Directory: %INSTALL_DIR%
echo.
echo NEXT STEPS:
echo 1. Download any GGUF model from Hugging Face
echo    https://huggingface.co/models?search=gguf
echo 2. Save it as %INSTALL_DIR%\model.gguf
echo 3. Double-click start.bat to run the server
echo    OR run: powershell -ExecutionPolicy Bypass -File run.ps1
echo.
echo ACCESS:
echo   Web UI:  http://127.0.0.1:8080
echo   API:     http://127.0.0.1:8080/v1/chat/completions
echo.
echo Python client example: ai_client.py
echo.
echo The service will auto-start on boot (if registration succeeded^)
echo.
pause
