"""Tool: Close a running allowlisted application (requires user confirmation)."""

from __future__ import annotations

from typing import Any

import psutil

from tools.base import BaseTool, ToolContext


class CloseAppTool(BaseTool):
    name = "close_app"
    description = (
        "Close a running Windows application from the allowlist. Always asks user confirmation first."
    )
    requires_confirmation = True
    parameters = {
        "type": "object",
        "properties": {
            "app_name": {
                "type": "string",
                "description": "Logical name of the allowlisted app to close (e.g. 'notepad', 'chrome').",
            }
        },
        "required": ["app_name"],
    }

    def confirmation_prompt(self, context: ToolContext, app_name: str = "", **_kwargs: Any) -> str | None:
        key = app_name.strip().lower()
        allowlist = context.load_allowlist()
        if key not in allowlist:
            # Let run() reject unlisted apps immediately without prompting
            return None
        return f"Close all running instances of '{key}'?"

    def run(self, context: ToolContext, app_name: str, **_kwargs: Any) -> str:
        key = app_name.strip().lower()
        allowlist = context.load_allowlist()
        if key not in allowlist:
            allowed = ", ".join(sorted(allowlist.keys()))
            return f"Blocked: '{app_name}' is not in the allowlist. Allowed apps: {allowed}"

        targets = {p.lower() for p in allowlist[key].get("process_names", [])}
        closed = 0
        for proc in psutil.process_iter(["name"]):
            try:
                pname = (proc.info.get("name") or "").lower()
                if pname in targets:
                    proc.terminate()
                    closed += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        if closed == 0:
            return f"No running instances of '{key}' were found."
        return f"Sent close signal to {closed} process(es) of '{key}'."
