"""Safe tool execution layer with registry validation and user confirmation gate."""

from __future__ import annotations

from typing import Any, Callable

from core.config import AppConfig
from core.database import Database
from core.tool_registry import ToolRegistry
from llm.base import ToolSchema
from tools.base import ToolContext

ConfirmCallback = Callable[[str, str, dict[str, Any]], bool]


class ToolExecutor:
    """Executes only registered tools, enforcing confirmation on sensitive operations."""

    def __init__(
        self,
        config: AppConfig,
        db: Database,
        registry: ToolRegistry | None = None,
        confirm_callback: ConfirmCallback | None = None,
    ) -> None:
        self.context = ToolContext(config=config, db=db)
        self.registry = registry or ToolRegistry()
        if registry is None:
            self.registry.discover()
        self.confirm_callback = confirm_callback

    def get_schemas(self) -> list[ToolSchema]:
        return self.registry.get_schemas()

    def execute(self, tool_name: str, arguments: dict[str, Any] | None = None) -> str:
        args = dict(arguments or {})
        tool = self.registry.get(tool_name)
        if tool is None:
            return f"Error: Tool '{tool_name}' is not registered and cannot be executed."

        prompt = tool.confirmation_prompt(self.context, **args)
        if prompt is not None:
            if self.confirm_callback is None:
                return (
                    f"Action blocked: '{tool_name}' requires explicit user confirmation, "
                    "but no confirmation handler is active."
                )
            approved = self.confirm_callback(tool_name, prompt, args)
            if not approved:
                return f"Cancelled by user: '{tool_name}' was not executed."

        try:
            return tool.run(self.context, **args)
        except TypeError as exc:
            return f"Error calling '{tool_name}' (invalid arguments): {exc}"
        except Exception as exc:  # noqa: BLE001
            return f"Error executing '{tool_name}': {exc}"
