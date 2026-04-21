#!/bin/bash
# ================================================================
# Universal Zero-VRAM AI - Linux Installer
# Downloads server, creates scripts, registers systemd service
# ================================================================

INSTALL_DIR="$HOME/AI/universal"
SERVER_URL="https://github.com/mozilla-ai/llamafile/releases/download/0.10.0/llamafile-server"

echo "==============================================================="
echo "Universal Zero-VRAM AI Installer (Linux)"
echo "==============================================================="
echo ""

# Check if running as root for systemd service
SUDO=""
if [ "$EUID" -ne 0 ]; then
    echo "Note: Not running as root. Systemd service will be created for current user."
    echo "To install system-wide service, run with sudo."
    echo ""
fi

# Create directory
echo "[1/5] Creating directory: $INSTALL_DIR"
mkdir -p "$INSTALL_DIR"
cd "$INSTALL_DIR"

# Download server
echo "[2/5] Downloading llamafile server..."
if [ ! -f "llamafile-server" ]; then
    curl -L -o llamafile-server "$SERVER_URL"
    chmod +x llamafile-server
    echo "Downloaded llamafile-server"
else
    echo "llamafile-server already exists, skipping download"
fi

# Create start.sh
echo "[3/5] Creating start.sh..."
cat > start.sh << 'EOF'
#!/bin/bash
echo "==============================================================="
echo "Universal Zero-VRAM AI Server"
echo "Any model, any size, CPU-only, full API + Web UI"
echo "==============================================================="
echo ""

MODEL="model.gguf"

if [ ! -f "$MODEL" ]; then
    echo ""
    echo "❌ No model.gguf found!"
    echo ""
    echo "Download any GGUF model and rename it to model.gguf"
    echo "Examples:"
    echo "- Small/fast:   Qwen2.5-7B-Instruct-Q4_K_M.gguf"
    echo "- Medium:       Llama-3.3-70B-Instruct-Q3_K_M.gguf"
    echo "- Large:        Qwen2.5-72B-Instruct-Q4_K_M.gguf (needs 40GB+ RAM)"
    echo "- Huge:         405B models with heavy quant (IQ2_XXS etc.)"
    echo ""
    echo "Download from: https://huggingface.co/models?search=gguf"
    read -p "Press Enter to exit..."
    exit 1
fi

./llamafile-server \
  -m "$MODEL" \
  --port 8080 \
  --host 127.0.0.1 \
  --n-gpu-layers 0 \
  --mmap \
  --cache-type-k q4_0 \
  --cache-type-v q4_0 \
  --threads 0 \
  --parallel 4 \
  --ctx-size 32768 \
  --spec-type ngram-map-k \
  --spec-ngram-size-n 12 \
  --spec-ngram-size-m 48 \
  --log-disable
EOF

chmod +x start.sh

# Create run.sh (auto-restart)
echo "[4/5] Creating run.sh..."
cat > run.sh << 'EOF'
#!/bin/bash
MODEL="model.gguf"

while true; do
    echo "🚀 Starting Universal Zero-VRAM Server..."
    echo "Model: $MODEL | CPU-only | mmap streaming"
    echo ""
    
    ./llamafile-server \
      -m "$MODEL" \
      --port 8080 \
      --host 127.0.0.1 \
      --n-gpu-layers 0 \
      --mmap \
      --cache-type-k q4_0 \
      --cache-type-v q4_0 \
      --threads 0 \
      --parallel 4 \
      --ctx-size 32768 \
      --spec-type ngram-map-k \
      --spec-ngram-size-n 12 \
      --spec-ngram-size-m 48 \
      --log-disable
    
    echo "⚠️ Server stopped. Restarting in 3 seconds..."
    sleep 3
done
EOF

chmod +x run.sh

# Create ai_client.py
echo "[4.5/5] Creating ai_client.py..."
cat > ai_client.py << 'EOF'
import requests

class UniversalAI:
    def __init__(self, base_url="http://127.0.0.1:8080/v1"):
        self.url = f"{base_url}/chat/completions"
        self.headers = {"Content-Type": "application/json"}
    
    def ask(self, prompt: str, max_tokens=1024, temp=0.7, model="local"):
        data = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "temperature": temp,
            "stream": False
        }
        r = requests.post(self.url, headers=self.headers, json=data, timeout=180)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]

# Usage
if __name__ == "__main__":
    ai = UniversalAI()
    print(ai.ask("Explain quantum computing in simple terms."))
EOF

# Create systemd service
echo "[5/5] Creating systemd service..."
SERVICE_NAME="universal-zerovram-ai"

if [ "$EUID" -eq 0 ]; then
    # System-wide service
    SERVICE_PATH="/etc/systemd/system/$SERVICE_NAME.service"
    cat > "$SERVICE_PATH" << EOF
[Unit]
Description=Universal Zero-VRAM AI Server
After=network.target

[Service]
Type=simple
User=$SUDO_USER
WorkingDirectory=$INSTALL_DIR
ExecStart=$INSTALL_DIR/run.sh
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
    systemctl daemon-reload
    systemctl enable "$SERVICE_NAME"
    echo "System-wide systemd service registered and enabled"
    echo "Start with: sudo systemctl start $SERVICE_NAME"
else
    # User service
    SERVICE_DIR="$HOME/.config/systemd/user"
    mkdir -p "$SERVICE_DIR"
    SERVICE_PATH="$SERVICE_DIR/$SERVICE_NAME.service"
    cat > "$SERVICE_PATH" << EOF
[Unit]
Description=Universal Zero-VRAM AI Server
After=network.target

[Service]
Type=simple
WorkingDirectory=$INSTALL_DIR
ExecStart=$INSTALL_DIR/run.sh
Restart=always
RestartSec=3

[Install]
WantedBy=default.target
EOF
    systemctl --user daemon-reload
    systemctl --user enable "$SERVICE_NAME" 2>/dev/null
    if [ $? -eq 0 ]; then
        echo "User systemd service registered and enabled"
        echo "Start with: systemctl --user start $SERVICE_NAME"
        echo "Note: Ensure lingering is enabled for auto-start on boot:"
        echo "  loginctl enable-linger $USER"
    else
        echo "WARNING: Failed to enable user service (may need: systemctl --user enable $SERVICE_NAME)"
    fi
fi

echo ""
echo "==============================================================="
echo "✅ Installation Complete!"
echo "==============================================================="
echo ""
echo "Directory: $INSTALL_DIR"
echo ""
echo "NEXT STEPS:"
echo "1. Download any GGUF model from Hugging Face"
echo "   https://huggingface.co/models?search=gguf"
echo "2. Save it as $INSTALL_DIR/model.gguf"
echo "3. Run: ./start.sh"
echo "   OR run: ./run.sh (auto-restart)"
echo "   OR start service: systemctl start $SERVICE_NAME"
echo ""
echo "ACCESS:"
echo "  Web UI:  http://127.0.0.1:8080"
echo "  API:     http://127.0.0.1:8080/v1/chat/completions"
echo ""
echo "Python client example: ai_client.py"
echo ""
echo "The service will auto-start on boot (if systemd succeeded)"
echo ""
