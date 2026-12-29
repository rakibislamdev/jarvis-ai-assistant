"""Tool: Safe Windows power control (shutdown, restart, sleep) — always requires confirmation."""

from __future__ import annotations

import subprocess
from typing import Any

from tools.base import BaseTool, ToolContext


class PowerControlTool(BaseTool):
    name = "power_control"
    description = (
        "Shut down, restart, or put the Windows PC to sleep. "
        "ALWAYS requires explicit user confirmation before executing."
    )
    requires_confirmation = True
    parameters = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["shutdown", "restart", "sleep"],
                "description": "Power action to perform.",
            }
        },
        "required": ["action"],
    }

    def confirmation_prompt(self, context: ToolContext, action: str = "", **_kwargs: Any) -> str | None:
        act = action.strip().lower()
        return f"Are you sure you want to {act or 'change power state of'} this Windows PC now?"

    def run(self, context: ToolContext, action: str, **_kwargs: Any) -> str:
        act = action.strip().lower()
        if act == "shutdown":
            subprocess.Popen(["shutdown", "/s", "/t", "5"], shell=False)
            return "Windows shutdown initiated (5-second delay)."
        if act == "restart":
            subprocess.Popen(["shutdown", "/r", "/t", "5"], shell=False)
            return "Windows restart initiated (5-second delay)."
        if act == "sleep":
            subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"], shell=False)
            return "Putting Windows PC to sleep."
        return f"Error: Unsupported power action '{action}'."
