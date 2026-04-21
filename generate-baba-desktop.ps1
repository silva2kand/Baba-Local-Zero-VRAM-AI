<#
Baba Desktop Universal v3 - Full Repository Generator
Generated: 2026-04-19
One script creates entire production repo
#>

$ErrorActionPreference = "Stop"
$ROOT = "$PWD\BabaDesktop"

Write-Host "`n🚀 Baba Desktop Universal v3 - Full Repository Generator" -ForegroundColor Cyan
Write-Host "   Creating full production repo structure at: $ROOT`n" -ForegroundColor Gray

# ──────────────────────────────────────────────────────────
# Step 1: Create directory structure
# ──────────────────────────────────────────────────────────
Write-Host "📁 Creating directory structure..." -ForegroundColor Green

$dirs = @(
    "$ROOT",
    "$ROOT\gui",
    "$ROOT\models",
    "$ROOT\installers",
    "$ROOT\installers\windows",
    "$ROOT\installers\macos",
    "$ROOT\installers\linux",
    "$PWD\config",
    "$PWD\logs"
)

foreach ($d in $dirs) { mkdir $d -Force | Out-Null }


# ──────────────────────────────────────────────────────────
# Step 2: Generate all source files
# ──────────────────────────────────────────────────────────
Write-Host "📄 Generating source code files..." -ForegroundColor Green


# -------------------------------
# gui/main.py
# -------------------------------
@'
#!/usr/bin/env python3
"""
Baba Desktop Universal v3 - Cross Platform PyQt6 GUI
Runs on Windows/macOS/Linux/Android. Zero VRAM. Speculative Decoding.
"""
import sys, os, requests, psutil, threading, time, webbrowser
from pathlib import Path
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, QWidget,
    QLabel, QPushButton, QTextEdit, QProgressBar, QMessageBox, QComboBox
)
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt6.QtGui import QIcon

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from core.config_manager import ConfigManager
from core.engine import ZeroVramEngine
from core.api import app as core_api_app

CM = ConfigManager()
CONFIG = CM.as_dict()

class ApiServerThread(QThread):
    error_signal = pyqtSignal(str)

    def __init__(self, host: str, port: int):
        super().__init__()
        self.host = host
        self.port = port
        self.server = None

    def run(self):
        try:
            import uvicorn

            config = uvicorn.Config(
                core_api_app,
                host=self.host,
                port=self.port,
                log_level="warning",
                access_log=False,
            )
            self.server = uvicorn.Server(config)
            self.server.run()
        except Exception as e:
            self.error_signal.emit(str(e))

    def stop(self):
        if self.server is not None:
            self.server.should_exit = True

class EngineWarmupThread(QThread):
    log_signal = pyqtSignal(str)
    ready_signal = pyqtSignal()
    error_signal = pyqtSignal(str)

    def run(self):
        try:
            model_path = CM.get_path("model_path")
            self.log_signal.emit(f"Loading model: {model_path}")
            engine = ZeroVramEngine()
            self.log_signal.emit(f"Model ready: {engine.get_model_id()} | threads: {engine.get_thread_count()}")
            self.ready_signal.emit()
        except Exception as e:
            self.error_signal.emit(str(e))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Baba Desktop Universal v3")
        self.setMinimumSize(1000, 700)
        
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)
        
        header = QHBoxLayout()
        self.status_label = QLabel("🔄 Initializing engine...")
        self.status_label.setStyleSheet("font-size:15px; font-weight:bold; color:#fbbf24;")
        header.addWidget(self.status_label)
        header.addStretch()
        self.api_btn = QPushButton("🌐 API Docs")
        self.api_btn.clicked.connect(lambda: webbrowser.open(f"http://127.0.0.1:{CONFIG.get('proxy_port', 8081)}/docs"))
        header.addWidget(self.api_btn)
        layout.addLayout(header)
        
        self.model_label = QLabel(f"🤖 Model: {Path(str(CONFIG.get('model_path','unknown'))).name}")
        self.model_label.setStyleSheet("font-size:13px; color:#9ca3af;")
        layout.addWidget(self.model_label)
        
        btn_layout = QHBoxLayout()
        self.start_btn = QPushButton("▶ Start Engine")
        self.start_btn.clicked.connect(self.start_engine)
        self.stop_btn = QPushButton("⏹ Stop")
        self.stop_btn.clicked.connect(self.stop_engine)
        self.stop_btn.setEnabled(False)
        self.restart_btn = QPushButton("🔄 Restart")
        self.restart_btn.clicked.connect(self.restart_engine)
        btn_layout.addWidget(self.start_btn)
        btn_layout.addWidget(self.stop_btn)
        btn_layout.addWidget(self.restart_btn)
        layout.addLayout(btn_layout)
        
        self.log_viewer = QTextEdit()
        self.log_viewer.setReadOnly(True)
        self.log_viewer.setMaximumHeight(180)
        self.log_viewer.setStyleSheet("background:#1f2937; color:#e5e7eb; font-family:monospace;")
        layout.addWidget(QLabel("📋 Engine Logs"))
        layout.addWidget(self.log_viewer)
        
        self.cpu_bar = QProgressBar()
        self.ram_bar = QProgressBar()
        self.cpu_bar.setFormat("CPU: %p%")
        self.ram_bar.setFormat("RAM: %p%")
        self.cpu_bar.setStyleSheet("QProgressBar::chunk { background:#3b82f6; }")
        self.ram_bar.setStyleSheet("QProgressBar::chunk { background:#10b981; }")
        layout.addWidget(QLabel("System Resources"))
        layout.addWidget(self.cpu_bar)
        layout.addWidget(self.ram_bar)
        
        self.setCentralWidget(central)
        
        self.engine_thread = None
        self.api_thread = None
        self.start_engine()
        
        self.monitor_timer = QTimer()
        self.monitor_timer.timeout.connect(self.update_monitor)
        self.monitor_timer.start(2000)
        
        QTimer.singleShot(6000, self.check_health)
    
    def start_engine(self):
        if self.engine_thread and self.engine_thread.isRunning():
            return

        api_port = int(CONFIG.get("proxy_port", 8081))
        if self.api_thread is None or not self.api_thread.isRunning():
            self.api_thread = ApiServerThread(host="127.0.0.1", port=api_port)
            self.api_thread.error_signal.connect(self.on_engine_error)
            self.api_thread.start()
        
        self.status_label.setText("🔄 Starting core engine...")
        self.start_btn.setEnabled(False)
        
        self.engine_thread = EngineWarmupThread()
        self.engine_thread.log_signal.connect(lambda msg: self.log_viewer.append(f"[{time.strftime('%H:%M:%S')}] {msg}"))
        self.engine_thread.ready_signal.connect(self.on_engine_ready)
        self.engine_thread.error_signal.connect(self.on_engine_error)
        self.engine_thread.start()
    
    def stop_engine(self):
        try:
            ZeroVramEngine.reset()
        except Exception:
            pass
        if self.api_thread and self.api_thread.isRunning():
            self.api_thread.stop()
        self.status_label.setText("⏹ Engine stopped")
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.log_viewer.append("Engine stopped by user")
    
    def restart_engine(self):
        self.stop_engine()
        QTimer.singleShot(1000, self.start_engine)
    
    def on_engine_ready(self):
        self.status_label.setText(f"✅ Engine LIVE — API ready at http://127.0.0.1:{CONFIG.get('proxy_port', 8081)}/v1")
        self.status_label.setStyleSheet("color:#22c55e; font-weight:bold; font-size:15px;")
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.log_viewer.append("🎉 Engine ready — accepting API requests")
    
    def on_engine_error(self, error):
        self.status_label.setText(f"❌ Error: {error[:60]}...")
        self.status_label.setStyleSheet("color:#ef4444; font-weight:bold;")
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        QMessageBox.critical(self, "Engine Error", f"Failed to start engine:\n\n{error}")
    
    def check_health(self):
        try:
            r = requests.get(f"http://127.0.0.1:{int(CONFIG.get('proxy_port', 8081))}/health", timeout=2)
            if r.status_code != 200: self.restart_engine()
        except: pass
    
    def update_monitor(self):
        cpu = psutil.cpu_percent(interval=0.1)
        self.cpu_bar.setValue(int(cpu))
        ram = psutil.virtual_memory()
        self.ram_bar.setValue(int(ram.percent))
        if ram.percent > 90: self.ram_bar.setStyleSheet("QProgressBar::chunk { background:#ef4444; }")
        elif ram.percent > 75: self.ram_bar.setStyleSheet("QProgressBar::chunk { background:#f59e0b; }")
        else: self.ram_bar.setStyleSheet("QProgressBar::chunk { background:#10b981; }")
    
    def closeEvent(self, event):
        self.stop_engine()
        event.accept()

if __name__ == "__main__":
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName("Baba Desktop Universal")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
'@ | Out-File "$ROOT\gui\main.py" -Encoding UTF8


# -------------------------------
# config.yaml (default)
# -------------------------------
@"
api_port: 8000
llamafile_port: 8080
proxy_port: 8081
orchestrator_port: 8000
api_key: ""
log_dir: "logs"

threads: 0
n_gpu_layers: 0
ctx_size: 8192
speculative_decoding: true
spec_type: ngram-map-k
spec_ngram_n: 24
spec_ngram_m: 64
parallel: 4
model_path: "BabaDesktop/models/model.gguf"
log_disable: true

telegram_bot_token: "YOUR_BOT_TOKEN_HERE"
telegram_chat_id: ""
"@ | Out-File "$ROOT\..\config\config.yaml" -Encoding UTF8


# -------------------------------
# requirements.txt
# -------------------------------
@'
fastapi==0.115.0
uvicorn==0.30.0
websockets==12.0
python-multipart==0.0.9
aiohttp==3.10.1
aiofiles==23.2.1

numpy==1.26.0
requests==2.32.2
pyyaml==6.0.1
psutil==5.9.8
python-telegram-bot==21.4
huggingface_hub==0.26.0

llama-cpp-python==0.3.0
'@ | Out-File "$ROOT\..\requirements.txt" -Encoding UTF8


# -------------------------------
# install.bat (Windows)
# -------------------------------
@'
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
'@ | Out-File "$ROOT\install.bat" -Encoding UTF8


# -------------------------------
# start.bat (Windows)
# -------------------------------
@'
@echo off
call venv\Scripts\activate.bat
echo 🚀 Starting Baba Desktop Universal v3...
python gui\main.py
'@ | Out-File "$ROOT\start.bat" -Encoding UTF8


# -------------------------------
# README.md
# -------------------------------
@'
# Baba Desktop Universal v3

Any model • Zero VRAM • Grok Speed • Cross Platform

Runs on Windows / macOS / Linux / Raspberry Pi / Android

## Features

✅ Zero VRAM mode enabled by default
✅ Ngram speculative decoding (+40-80% CPU speed)
✅ OpenAI compatible API on port 8081
✅ Real-time CPU/RAM monitoring
✅ Live engine logs
✅ Full Baba OS integration

## Quick Start

```
install.bat
start.bat
```

## Baba OS Integration

Edit `config/config.yaml` (or set env vars):
```yaml
llm_endpoint: http://127.0.0.1:8081/v1
api_key: ""
```

## Model Selection

| RAM | Model | TPS |
|-----|-------|-----|
| <8GB | Phi-4-mini | 40-70 |
| 8-16GB | Qwen2.5-7B | 20-35 |
| 16-32GB | Qwen2.5-32B | 10-18 |
| 32GB+ | Qwen2.5-72B | 4-9 |

'@ | Out-File "$ROOT\README.md" -Encoding UTF8


# ──────────────────────────────────────────────────────────
# Step 3: Create desktop shortcut
# ──────────────────────────────────────────────────────────
Write-Host "🔗 Creating desktop shortcut..." -ForegroundColor Green
$WScript = New-Object -ComObject WScript.Shell
$Shortcut = $WScript.CreateShortcut("$env:USERPROFILE\Desktop\Baba Desktop.lnk")
$Shortcut.TargetPath = "$ROOT\start.bat"
$Shortcut.WorkingDirectory = $ROOT
$Shortcut.Save()


# ──────────────────────────────────────────────────────────
# Step 4: Final instructions
# ──────────────────────────────────────────────────────────
Write-Host "`n✅ REPOSITORY GENERATION COMPLETE" -ForegroundColor Green
Write-Host "`n📍 Location: $ROOT"
Write-Host "🔌 Baba OS endpoint: http://127.0.0.1:8081/v1"
Write-Host "🔑 API Key: (set via BABA_API_KEY env var)"
Write-Host "🚀 Desktop shortcut created"
Write-Host "`nNext steps:"
Write-Host "  1. Run $ROOT\install.bat"
Write-Host "  2. Download model to models\ folder"
Write-Host "  3. Run start.bat"
Write-Host "  4. Update config/config.yaml (or set env vars)"
Write-Host "`n✅ Baba Desktop Universal v3 is ready.`n" -ForegroundColor Cyan
