from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict


class ToolError(Exception):
    pass


class BaseTool(ABC):
    name: str = ""
    description: str = ""
    input_schema: Dict[str, Any] = {"type": "object", "properties": {}, "required": []}

    def schema(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }

    def validate(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(payload, dict):
            raise ToolError("Tool input must be a JSON object.")
        required = self.input_schema.get("required", [])
        for key in required:
            if key not in payload:
                raise ToolError(f"Missing required field: {key}")
        return payload

    @abstractmethod
    def run(self, payload: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        raise NotImplementedError

