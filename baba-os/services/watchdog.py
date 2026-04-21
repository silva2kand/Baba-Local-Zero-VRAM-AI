import time, requests, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.config_manager import ConfigManager

CM = ConfigManager()
config = CM.as_dict()
API_PORT = int(config.get("proxy_port", 8081))

def check_engine():
    try:
        requests.get(f"http://127.0.0.1:{API_PORT}/health", timeout=2)
        return True
    except:
        return False

while True:
    if not check_engine():
        print("Engine API unavailable")
    time.sleep(10)
