from __future__ import annotations

from typing import Any, Dict, List

from .base_tool import BaseTool, ToolError


class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        if not tool.name:
            raise ToolError("Tool must declare a non-empty name.")
        self._tools[tool.name] = tool

    def list_schemas(self) -> List[Dict[str, Any]]:
        return [tool.schema() for tool in self._tools.values()]

    def has(self, name: str) -> bool:
        return name in self._tools

    def execute(self, name: str, payload: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        tool = self._tools.get(name)
        if not tool:
            raise ToolError(f"Tool not found: {name}")
        clean_payload = tool.validate(payload or {})
        return tool.run(clean_payload, user_id=user_id)

