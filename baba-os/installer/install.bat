@echo off
set "ROOT=%~dp0.."
cd /d "%ROOT%"
mkdir engine models orchestrator agents services telegram ui logs memory\short memory\long memory\patterns memory\cases memory\property memory\retail 2>nul
python -m venv venv
call venv\Scripts\activate.bat
pip install -r ..\requirements.txt
echo Downloading llamafile via PowerShell...
powershell -Command "Invoke-WebRequest -Uri 'https://github.com/mozilla-ai/llamafile/releases/download/0.10.0/llamafile-0.10.0.exe' -OutFile 'engine\llamafile.exe'"
echo Downloading model...
powershell -Command "Invoke-WebRequest -Uri 'https://huggingface.co/microsoft/Phi-3-mini-4k-instruct-gguf/resolve/main/Phi-3-mini-4k-instruct-q4.gguf' -OutFile 'models\default.gguf'"
echo Creating start.bat...
(
echo @echo off
echo call venv\Scripts\activate
echo start /B engine\llamafile.exe -m models\default.gguf --port 8080 --host 127.0.0.1 --n-gpu-layers 0 --mmap --cache-type-k q4_0 --cache-type-v q4_0 --threads 0 --spec-type ngram-map-k --spec-ngram-n 12 --spec-ngram-m 48
echo timeout /t 5
echo start /B python orchestrator\main.py
echo start /B python telegram\bot.py
echo start /B python services\watchdog.py
echo echo Baba OS ready
echo pause
) > start.bat
echo ✅ Done. Edit ..\config\config.yaml (or set env vars) then run start.bat
