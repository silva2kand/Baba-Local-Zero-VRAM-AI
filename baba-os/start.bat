
@echo off
call venv\Scripts\activate.bat
echo ✅ Virtual environment activated
echo 🚀 Starting Baba OS v1...

python orchestrator/main.py
pause
