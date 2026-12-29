"""Tool: Capture a screenshot and save it locally (asks confirmation before overwriting)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import mss
from PIL import Image

from tools.base import BaseTool, ToolContext


class ScreenshotTool(BaseTool):
    name = "take_screenshot"
    description = "Take a screenshot of the current screen and save it as a PNG in the screenshots folder."
    parameters = {
        "type": "object",
        "properties": {
            "filename": {
                "type": "string",
                "description": "Optional PNG filename (without path). Defaults to a timestamped name.",
            }
        },
        "required": [],
    }

    @staticmethod
    def _resolve_target(context: ToolContext, filename: str | None) -> Path:
        out_dir = Path(context.config.screenshots_dir)
        if filename:
            safe_name = Path(filename.strip()).name
            if not safe_name.lower().endswith(".png"):
                safe_name += ".png"
        else:
            safe_name = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        return out_dir / safe_name

    def confirmation_prompt(
        self, context: ToolContext, filename: str | None = None, **_kwargs: Any
    ) -> str | None:
        target = self._resolve_target(context, filename)
        if target.exists():
            return f"Screenshot file '{target.name}' already exists. Overwrite it?"
        return None

    def run(self, context: ToolContext, filename: str | None = None, **_kwargs: Any) -> str:
        target = self._resolve_target(context, filename)
        target.parent.mkdir(parents=True, exist_ok=True)
        with mss.mss() as sct:
            monitor = sct.monitors[1] if len(sct.monitors) > 1 else sct.monitors[0]
            raw = sct.grab(monitor)
            img = Image.frombytes("RGB", raw.size, raw.rgb)
            img.save(target, "PNG")
        return f"Screenshot saved to {target}"
