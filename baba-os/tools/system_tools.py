from __future__ import annotations

import psutil
import time
from pathlib import Path
from typing import Dict, Any

from core.engine import ZeroVramEngine

from .base_tool import BaseTool


class SystemHealthTool(BaseTool):
    name = "system.health"
    description = "Return current CPU, RAM, and engine status."
    input_schema = {"type": "object", "properties": {}, "required": []}

    def run(self, payload: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        return {
            "ok": True,
            "timestamp": int(time.time()),
            "cpu_percent": psutil.cpu_percent(interval=0),
            "ram_percent": psutil.virtual_memory().percent,
            "engine_loaded": ZeroVramEngine.is_loaded(),
        }


class EngineResetTool(BaseTool):
    name = "engine.reset"
    description = "Reset in-memory llama engine so it reloads on next request."
    input_schema = {"type": "object", "properties": {}, "required": []}

    def run(self, payload: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        ZeroVramEngine.reset()
        return {"ok": True, "message": "Engine reset requested."}

