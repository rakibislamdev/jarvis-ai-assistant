"""Base interface for single-file auto-discovered Jarvis tools."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.config import AppConfig
from core.database import Database
from llm.base import ToolSchema


@dataclass
class ToolContext:
    """Shared runtime dependencies injected into every tool execution."""

    config: AppConfig
    db: Database

    def load_allowlist(self) -> dict[str, dict[str, list[str]]]:
        path = Path(self.config.allowlist_path)
        if not path.exists():
            return {}
        data = json.loads(path.read_text(encoding="utf-8"))
        return dict(data.get("apps", {}))


class BaseTool(ABC):
    """Drop a single file with a BaseTool subclass in tools/ to register a new tool."""

    name: str = ""
    description: str = ""
    parameters: dict[str, Any] = {"type": "object", "properties": {}, "required": []}
    requires_confirmation: bool = False

    def schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=self.parameters,
        )

    def confirmation_prompt(self, context: ToolContext, **kwargs: Any) -> str | None:
        """Return a confirmation message if this call requires user approval, else None."""
        if self.requires_confirmation:
            return f"Allow Jarvis to run '{self.name}' with arguments: {kwargs}?"
        return None

    @abstractmethod
    def run(self, context: ToolContext, **kwargs: Any) -> str:
        """Execute the tool safely and return a concise string result for the LLM."""
