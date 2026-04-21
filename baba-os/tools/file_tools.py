from __future__ import annotations

from pathlib import Path
from typing import Dict, Any

from .base_tool import BaseTool, ToolError


class _SafeWorkspaceMixin:
    def __init__(self, base_dir: Path | None = None):
        self.base_dir = (base_dir or Path.cwd()).resolve()
        self.default_workspace = (self.base_dir / "BabaDesktop").resolve()

    def _resolve_safe_path(self, raw_path: str) -> Path:
        path = Path(raw_path)
        full = path.resolve() if path.is_absolute() else (self.base_dir / path).resolve()
        allowed_roots = [self.default_workspace, self.base_dir]
        if not any(root in full.parents or full == root for root in allowed_roots):
            raise ToolError(f"Path outside allowed workspace: {full}")
        return full


class FileReadTool(_SafeWorkspaceMixin, BaseTool):
    name = "file.read"
    description = "Read UTF-8 text content from an allowed local file."
    input_schema = {
        "type": "object",
        "properties": {"path": {"type": "string"}, "max_chars": {"type": "integer"}},
        "required": ["path"],
    }

    def __init__(self, base_dir: Path | None = None):
        _SafeWorkspaceMixin.__init__(self, base_dir=base_dir)

    def run(self, payload: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        target = self._resolve_safe_path(payload["path"])
        if not target.exists() or not target.is_file():
            raise ToolError(f"File not found: {target}")
        max_chars = int(payload.get("max_chars", 6000))
        text = target.read_text(encoding="utf-8", errors="ignore")
        return {"ok": True, "path": str(target), "content": text[:max_chars]}


class FileWriteTool(_SafeWorkspaceMixin, BaseTool):
    name = "file.write"
    description = "Write UTF-8 text content to an allowed local file."
    input_schema = {
        "type": "object",
        "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
        "required": ["path", "content"],
    }

    def __init__(self, base_dir: Path | None = None):
        _SafeWorkspaceMixin.__init__(self, base_dir=base_dir)

    def run(self, payload: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        target = self._resolve_safe_path(payload["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(payload["content"], encoding="utf-8")
        return {"ok": True, "path": str(target), "bytes_written": len(payload["content"])}

