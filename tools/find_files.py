"""Tool: Safely search for files within configured user directories."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from tools.base import BaseTool, ToolContext


class FindFilesTool(BaseTool):
    name = "find_files"
    description = (
        "Find files by name or substring inside configured safe user folders "
        "(Desktop, Documents, Downloads, and workspace folders)."
    )
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Filename or partial filename to search for (case-insensitive).",
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum number of file matches to return (1 to 25, default 10).",
            },
        },
        "required": ["query"],
    }

    _SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache"}

    def run(self, context: ToolContext, query: str, max_results: int = 10, **_kwargs: Any) -> str:
        needle = query.strip().lower()
        if not needle:
            return "Error: File search query cannot be empty."
        limit = max(1, min(25, int(max_results)))

        matches: list[str] = []
        for root_str in context.config.search_roots:
            root_path = Path(root_str)
            if not root_path.exists():
                continue
            for dirpath, dirnames, filenames in os.walk(root_path):
                dirnames[:] = [d for d in dirnames if d not in self._SKIP_DIRS]
                # Cap traversal depth to keep searches snappy
                rel_depth = len(Path(dirpath).relative_to(root_path).parts)
                if rel_depth >= 5:
                    dirnames.clear()
                for fname in filenames:
                    if needle in fname.lower():
                        matches.append(str(Path(dirpath) / fname))
                        if len(matches) >= limit:
                            break
                if len(matches) >= limit:
                    break
            if len(matches) >= limit:
                break

        if not matches:
            return f"No files matching '{query}' found in configured folders."
        return "Found files:\n" + "\n".join(f"- {m}" for m in matches)
