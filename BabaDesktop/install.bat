@echo off
echo 🚀 Baba Desktop Universal v3 Installer
echo ======================================

if not exist venv (
    echo 🐍 Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate.bat

echo 📦 Installing dependencies...
pip install -q -r ..\requirements.txt

echo ✅ Installation complete!
echo.
echo 🚀 To start: run start.bat
echo 🔌 Baba OS: set llm_endpoint: http://127.0.0.1:8081/v1
pause
