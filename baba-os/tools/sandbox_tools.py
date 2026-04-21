from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Dict, Any

from .base_tool import BaseTool, ToolError


class PythonExecTool(BaseTool):
    name = "python.exec"
    description = "Run trusted Python code in a constrained subprocess with timeout."
    input_schema = {
        "type": "object",
        "properties": {
            "code": {"type": "string"},
            "timeout_sec": {"type": "integer"},
        },
        "required": ["code"],
    }

    def __init__(self, base_dir: Path | None = None):
        self.base_dir = (base_dir or Path.cwd()).resolve()

    def run(self, payload: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        code = str(payload["code"])
        timeout = max(1, min(int(payload.get("timeout_sec", 10)), 30))
        if len(code) > 12000:
            raise ToolError("Code payload is too large.")
        try:
            completed = subprocess.run(
                [sys.executable, "-c", code],
                cwd=str(self.base_dir),
                capture_output=True,
                text=True,
                timeout=timeout,
                shell=False,
            )
        except subprocess.TimeoutExpired:
            raise ToolError(f"Python execution timed out after {timeout}s.")
        return {
            "ok": completed.returncode == 0,
            "returncode": completed.returncode,
            "stdout": completed.stdout[-4000:],
            "stderr": completed.stderr[-4000:],
        }

