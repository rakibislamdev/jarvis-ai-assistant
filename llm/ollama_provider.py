"""Ollama local LLM provider using the official ollama Python SDK."""

from __future__ import annotations

import uuid
from typing import Any, Callable

import ollama

from llm.base import ChatMessage, LLMProvider, LLMResponse, ToolCall, ToolSchema


class OllamaProvider(LLMProvider):
    """Local Ollama backend with tool calling and streaming."""

    provider_name = "ollama"

    def __init__(
        self,
        host: str = "http://localhost:11434",
        model_name: str = "qwen2.5",
    ) -> None:
        super().__init__(model_name=model_name)
        self.host = host.rstrip("/")
        self._client = ollama.Client(host=self.host)

    @staticmethod
    def _build_tools(tools: list[ToolSchema] | None) -> list[dict[str, Any]] | None:
        if not tools:
            return None
        return [
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.parameters,
                },
            }
            for t in tools
        ]

    @staticmethod
    def _build_messages(messages: list[ChatMessage], system_prompt: str) -> list[dict[str, Any]]:
        payload: list[dict[str, Any]] = [{"role": "system", "content": system_prompt}]
        for msg in messages:
            if msg.role == "user":
                payload.append({"role": "user", "content": msg.content})
            elif msg.role == "assistant":
                entry: dict[str, Any] = {"role": "assistant", "content": msg.content}
                if msg.tool_calls:
                    entry["tool_calls"] = [
                        {
                            "function": {
                                "name": tc.name,
                                "arguments": tc.arguments,
                            }
                        }
                        for tc in msg.tool_calls
                    ]
                payload.append(entry)
            elif msg.role == "tool":
                payload.append(
                    {
                        "role": "tool",
                        "tool_name": msg.tool_name or "tool",
                        "content": msg.content,
                    }
                )
        return payload

    def chat(
        self,
        messages: list[ChatMessage],
        system_prompt: str,
        tools: list[ToolSchema] | None = None,
        on_token: Callable[[str], None] | None = None,
    ) -> LLMResponse:
        ollama_msgs = self._build_messages(messages, system_prompt)
        ollama_tools = self._build_tools(tools)

        kwargs: dict[str, Any] = {
            "model": self.model_name,
            "messages": ollama_msgs,
        }
        if ollama_tools:
            kwargs["tools"] = ollama_tools

        if on_token is not None:
            chunks_text: list[str] = []
            tool_calls: list[ToolCall] = []
            for chunk in self._client.chat(**kwargs, stream=True):
                msg = chunk.message
                if msg and msg.content:
                    chunks_text.append(msg.content)
                    on_token(msg.content)
                if msg and msg.tool_calls:
                    for tc in msg.tool_calls:
                        tool_calls.append(
                            ToolCall(
                                id=str(uuid.uuid4()),
                                name=tc.function.name,
                                arguments=dict(tc.function.arguments or {}),
                            )
                        )
            return LLMResponse(text="".join(chunks_text), tool_calls=tool_calls)

        response = self._client.chat(**kwargs)
        msg = response.message
        tool_calls = []
        if msg and msg.tool_calls:
            for tc in msg.tool_calls:
                tool_calls.append(
                    ToolCall(
                        id=str(uuid.uuid4()),
                        name=tc.function.name,
                        arguments=dict(tc.function.arguments or {}),
                    )
                )
        return LLMResponse(text=(msg.content if msg else "") or "", tool_calls=tool_calls, raw=response)

    def test_connection(self) -> tuple[bool, str]:
        try:
            listing = self._client.list()
            names = [m.model for m in listing.models]
            if self.model_name in names or any(n.startswith(f"{self.model_name}:") for n in names):
                return True, f"Connected to Ollama at {self.host}. Model '{self.model_name}' is ready."
            available = ", ".join(names[:5]) if names else "none"
            return (
                True,
                f"Connected to Ollama at {self.host}, but '{self.model_name}' was not found locally (installed: {available}).",
            )
        except Exception as exc:  # noqa: BLE001
            return False, f"Ollama connection failed ({self.host}): {exc}"
