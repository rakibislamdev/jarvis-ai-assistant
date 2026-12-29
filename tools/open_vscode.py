"""Tool: Open an existing local project folder in Visual Studio Code."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from tools.base import BaseTool, ToolContext


class OpenVSCodeTool(BaseTool):
    name = "open_in_vscode"
    description = "Open an existing local project folder in Visual Studio Code."
    parameters = {
        "type": "object",
        "properties": {
            "folder_path": {
                "type": "string",
                "description": "Absolute path to the project folder to open in VS Code.",
            }
        },
        "required": ["folder_path"],
    }

    @staticmethod
    def _find_vscode_executable() -> str | None:
        for candidate in ("code.cmd", "code"):
            found = shutil.which(candidate)
            if found:
                return found
        local_app = os.environ.get("LOCALAPPDATA", "")
        if local_app:
            fallback = Path(local_app) / "Programs" / "Microsoft VS Code" / "Code.exe"
            if fallback.exists():
                return str(fallback)
        return None

    def run(self, context: ToolContext, folder_path: str, **_kwargs: Any) -> str:
        target = Path(folder_path.strip()).expanduser()
        if not target.exists() or not target.is_dir():
            return f"Error: Folder '{folder_path}' does not exist or is not a directory."

        exe = self._find_vscode_executable()
        if not exe:
            return "Error: Could not find VS Code ('code' / 'Code.exe') on this PC."

        subprocess.Popen([exe, str(target.resolve())], shell=False)
        return f"Opened '{target.resolve()}' in VS Code."
