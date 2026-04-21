#!/bin/bash
# ================================================================
# Universal Zero-VRAM AI - macOS Installer
# Downloads server, creates scripts, registers launchd service
# ================================================================

INSTALL_DIR="$HOME/AI/universal"
SERVER_URL="https://github.com/mozilla-ai/llamafile/releases/download/0.10.0/llamafile-server"

echo "==============================================================="
echo "Universal Zero-VRAM AI Installer (macOS)"
echo "==============================================================="
echo ""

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

# Create launchd plist for auto-start
echo "[5/5] Creating launchd service..."
PLIST_PATH="$HOME/Library/LaunchAgents/com.universalzerovram.ai.plist"
cat > "$PLIST_PATH" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.universalzerovram.ai</string>
    <key>ProgramArguments</key>
    <array>
        <string>$INSTALL_DIR/run.sh</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>WorkingDirectory</key>
    <string>$INSTALL_DIR</string>
    <key>StandardOutPath</key>
    <string>$INSTALL_DIR/service.log</string>
    <key>StandardErrorPath</key>
    <string>$INSTALL_DIR/service-error.log</string>
</dict>
</plist>
EOF

# Load the service
if command -v launchctl &> /dev/null; then
    launchctl load "$PLIST_PATH" 2>/dev/null
    if [ $? -eq 0 ]; then
        echo "Launchd service registered successfully"
    else
        echo "WARNING: Failed to load launchd service (may need manual: launchctl load $PLIST_PATH)"
    fi
else
    echo "WARNING: launchctl not found, service not auto-registered"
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
echo ""
echo "ACCESS:"
echo "  Web UI:  http://127.0.0.1:8080"
echo "  API:     http://127.0.0.1:8080/v1/chat/completions"
echo ""
echo "Python client example: ai_client.py"
echo ""
echo "The service will auto-start on login (if launchd succeeded)"
echo ""
