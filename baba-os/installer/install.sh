#!/bin/bash
set -e
echo "🚀 Baba OS v1 FINAL Installer"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/../.."

mkdir -p engine models logs

# Venv + deps
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# llamafile
ARCH=$(uname -m)
if [ "$ARCH" = "x86_64" ]; then
  curl -L -o engine/llamafile https://github.com/mozilla-ai/llamafile/releases/download/v0.10.0/llamafile-0.10.0
else
  curl -L -o engine/llamafile https://github.com/mozilla-ai/llamafile/releases/download/v0.10.0/llamafile-0.10.0-arm64
fi
chmod +x engine/llamafile

# Model
curl -L -o models/default.gguf https://huggingface.co/microsoft/Phi-3-mini-4k-instruct-gguf/resolve/main/Phi-3-mini-4k-instruct-q4.gguf

# Generate start.sh (fixed)
cat > start.sh << 'EOL'
#!/bin/bash
cd "$(dirname "$0")"
source venv/bin/activate

# Engine
./engine/llamafile -m models/default.gguf --port 8080 --host 0.0.0.0 -ngl 99 &   
ENGINE_PID=$!
echo "Waiting for LLM engine..."
while ! curl -s http://127.0.0.1:8080/health >/dev/null; do sleep 2; done

python orchestrator/main.py &  
ORCH_PID=$!
python telegram/bot.py &  
TELE_PID=$!
python services/watchdog.py &  
WATCH_PID=$!

echo "✅ Baba OS v1 FULLY RUNNING"
trap "kill $ENGINE_PID $ORCH_PID $TELE_PID $WATCH_PID 2>/dev/null" EXIT  
wait
EOL
chmod +x start.sh

echo "✅ DONE. Edit config/config.yaml (or set env vars) then run ./start.sh"
