"""Tool: Open a validated website URL in the default browser."""

from __future__ import annotations

import webbrowser
from typing import Any
from urllib.parse import urlparse

from tools.base import BaseTool, ToolContext


class OpenWebsiteTool(BaseTool):
    name = "open_website"
    description = "Open a website URL (http or https) in the default web browser."
    parameters = {
        "type": "object",
        "properties": {
            "url": {
                "type": "string",
                "description": "The website URL to open (e.g. 'https://youtube.com' or 'github.com').",
            }
        },
        "required": ["url"],
    }

    def run(self, context: ToolContext, url: str, **_kwargs: Any) -> str:
        raw = url.strip()
        if not raw:
            return "Error: URL cannot be empty."
        if "://" not in raw:
            raw = f"https://{raw}"

        parsed = urlparse(raw)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            return f"Blocked: Invalid or unsupported URL '{url}'. Only http/https URLs are allowed."

        webbrowser.open(raw)
        return f"Opened {raw} in your default browser."
