"""Automatic single-file tool discovery for tools/."""

from __future__ import annotations

import importlib
import inspect
import pkgutil
from pathlib import Path

from llm.base import ToolSchema
from tools.base import BaseTool


class ToolRegistry:
    """Discovers and stores all BaseTool subclasses from the tools/ package."""

    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        if not tool.name:
            raise ValueError(f"Tool class {type(tool).__name__} must define a non-empty 'name'.")
        self._tools[tool.name] = tool

    def get(self, name: str) -> BaseTool | None:
        return self._tools.get(name)

    def list_tools(self) -> list[BaseTool]:
        return list(self._tools.values())

    def get_schemas(self) -> list[ToolSchema]:
        return [t.schema() for t in self._tools.values()]

    def discover(self, package_name: str = "tools", package_dir: Path | None = None) -> int:
        """Import every module in tools/ and register every concrete BaseTool subclass."""
        if package_dir is None:
            pkg = importlib.import_module(package_name)
            package_dir = Path(pkg.__file__).resolve().parent  # type: ignore[arg-type]

        count = 0
        for module_info in pkgutil.iter_modules([str(package_dir)]):
            if module_info.name.startswith("_") or module_info.name == "base":
                continue
            full_name = f"{package_name}.{module_info.name}"
            module = importlib.import_module(full_name)
            for _attr_name, obj in inspect.getmembers(module, inspect.isclass):
                if (
                    issubclass(obj, BaseTool)
                    and obj is not BaseTool
                    and not inspect.isabstract(obj)
                    and obj.__module__ == module.__name__
                ):
                    instance = obj()
                    self.register(instance)
                    count += 1
        return count
