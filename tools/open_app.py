"""Tool: Open an application from the configured allowlist."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any

from tools.base import BaseTool, ToolContext


class OpenAppTool(BaseTool):
    name = "open_app"
    description = (
        "Open an allowed Windows application by name (e.g., notepad, calculator, chrome, edge, "
        "vscode, explorer, paint, spotify, vlc, terminal). Only apps in the allowlist can be opened."
    )
    parameters = {
        "type": "object",
        "properties": {
            "app_name": {
                "type": "string",
                "description": "Logical name of the allowlisted app to open (e.g. 'notepad', 'chrome').",
            }
        },
        "required": ["app_name"],
    }

    def run(self, context: ToolContext, app_name: str, **_kwargs: Any) -> str:
        key = app_name.strip().lower()
        allowlist = context.load_allowlist()
        if key not in allowlist:
            allowed = ", ".join(sorted(allowlist.keys()))
            return f"Blocked: '{app_name}' is not in the allowlist. Allowed apps: {allowed}"

        launch_cmd = list(allowlist[key].get("launch", []))
        if not launch_cmd:
            return f"Error: Allowlist entry '{key}' has no launch command configured."

        exe = launch_cmd[0]
        resolved = exe if Path(exe).exists() else shutil.which(exe)
        if not resolved:
            return f"Could not find executable '{exe}' on this PC for '{key}'."

        subprocess.Popen([resolved, *launch_cmd[1:]], shell=False)
        return f"Opened '{key}'."
