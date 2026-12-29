"""Tool: Search the web using DuckDuckGo (ddgs) and return top results."""

from __future__ import annotations

from typing import Any

from ddgs import DDGS

from tools.base import BaseTool, ToolContext


class WebSearchTool(BaseTool):
    name = "web_search"
    description = "Search the web for current information, answers, news, or documentation."
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Search query string.",
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum number of results to return (1 to 8, default 5).",
            },
        },
        "required": ["query"],
    }

    def run(self, context: ToolContext, query: str, max_results: int = 5, **_kwargs: Any) -> str:
        q = query.strip()
        if not q:
            return "Error: Search query cannot be empty."
        limit = max(1, min(8, int(max_results)))

        results = list(DDGS().text(q, max_results=limit))
        if not results:
            return f"No web results found for '{q}'."

        lines = [f"Web search results for '{q}':"]
        for i, r in enumerate(results, start=1):
            title = r.get("title", "Untitled")
            href = r.get("href", "")
            body = r.get("body", "").strip()
            lines.append(f"{i}. {title}\n   URL: {href}\n   {body}")
        return "\n".join(lines)
