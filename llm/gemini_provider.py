"""Google Gemini LLM provider using the official google-genai SDK."""

from __future__ import annotations

import uuid
from typing import Any, Callable

from google import genai
from google.genai import types

from llm.base import ChatMessage, LLMProvider, LLMResponse, ToolCall, ToolSchema


class GeminiProvider(LLMProvider):
    """Gemini API backend with manual tool calling and streaming."""

    provider_name = "gemini"

    def __init__(self, api_key: str, model_name: str = "gemini-3.5-flash-lite") -> None:
        super().__init__(model_name=model_name)
        self._api_key = api_key.strip()
        self._client: genai.Client | None = None

    def _get_client(self) -> genai.Client:
        if not self._api_key or self._api_key == "your_gemini_api_key_here":
            raise RuntimeError(
                "GEMINI_API_KEY is not configured. Add your API key to .env or switch to Ollama in Settings."
            )
        if self._client is None:
            self._client = genai.Client(api_key=self._api_key)
        return self._client

    @staticmethod
    def _build_tools(tools: list[ToolSchema] | None) -> list[types.Tool] | None:
        if not tools:
            return None
        declarations = [
            types.FunctionDeclaration(
                name=t.name,
                description=t.description,
                parameters_json_schema=t.parameters,
            )
            for t in tools
        ]
        return [types.Tool(function_declarations=declarations)]

    @staticmethod
    def _build_contents(messages: list[ChatMessage]) -> list[types.Content]:
        contents: list[types.Content] = []
        for msg in messages:
            if msg.role == "user":
                contents.append(
                    types.Content(role="user", parts=[types.Part.from_text(text=msg.content)])
                )
            elif msg.role == "assistant":
                if msg.raw_parts:
                    contents.append(types.Content(role="model", parts=list(msg.raw_parts)))
                else:
                    parts: list[types.Part] = []
                    if msg.content:
                        parts.append(types.Part.from_text(text=msg.content))
                    for tc in msg.tool_calls:
                        parts.append(
                            types.Part.from_function_call(name=tc.name, args=tc.arguments)
                        )
                    if parts:
                        contents.append(types.Content(role="model", parts=parts))
            elif msg.role == "tool":
                part = types.Part.from_function_response(
                    name=msg.tool_name or "tool",
                    response={"result": msg.content},
                )
                # Group consecutive tool responses into a single user Content block
                if (
                    contents
                    and contents[-1].role == "user"
                    and contents[-1].parts
                    and getattr(contents[-1].parts[0], "function_response", None) is not None
                ):
                    contents[-1].parts.append(part)
                else:
                    contents.append(types.Content(role="user", parts=[part]))
        return contents

    def chat(
        self,
        messages: list[ChatMessage],
        system_prompt: str,
        tools: list[ToolSchema] | None = None,
        on_token: Callable[[str], None] | None = None,
    ) -> LLMResponse:
        client = self._get_client()
        contents = self._build_contents(messages)

        config_kwargs: dict[str, Any] = {
            "system_instruction": system_prompt,
            "automatic_function_calling": types.AutomaticFunctionCallingConfig(disable=True),
        }
        gemini_tools = self._build_tools(tools)
        if gemini_tools:
            config_kwargs["tools"] = gemini_tools

        config = types.GenerateContentConfig(**config_kwargs)

        if on_token is not None:
            chunks_text: list[str] = []
            tool_calls: list[ToolCall] = []
            raw_parts: list[Any] = []
            for chunk in client.models.generate_content_stream(
                model=self.model_name,
                contents=contents,
                config=config,
            ):
                candidates = getattr(chunk, "candidates", None) or []
                if candidates and getattr(candidates[0], "content", None):
                    c_parts = getattr(candidates[0].content, "parts", None) or []
                    for part in c_parts:
                        raw_parts.append(part)
                        if getattr(part, "text", None) and not getattr(part, "thought", False):
                            chunks_text.append(part.text)
                            on_token(part.text)
                        fc = getattr(part, "function_call", None)
                        if fc is not None:
                            tool_calls.append(
                                ToolCall(
                                    id=getattr(fc, "id", None) or str(uuid.uuid4()),
                                    name=fc.name,
                                    arguments=dict(fc.args or {}),
                                )
                            )
            return LLMResponse(text="".join(chunks_text), tool_calls=tool_calls, raw_parts=raw_parts)

        response = client.models.generate_content(
            model=self.model_name,
            contents=contents,
            config=config,
        )
        tool_calls = []
        raw_parts = []
        text_parts: list[str] = []
        candidates = getattr(response, "candidates", None) or []
        if candidates and getattr(candidates[0], "content", None):
            c_parts = getattr(candidates[0].content, "parts", None) or []
            for part in c_parts:
                raw_parts.append(part)
                if getattr(part, "text", None) and not getattr(part, "thought", False):
                    text_parts.append(part.text)
                fc = getattr(part, "function_call", None)
                if fc is not None:
                    tool_calls.append(
                        ToolCall(
                            id=getattr(fc, "id", None) or str(uuid.uuid4()),
                            name=fc.name,
                            arguments=dict(fc.args or {}),
                        )
                    )
        return LLMResponse(
            text="".join(text_parts),
            tool_calls=tool_calls,
            raw=response,
            raw_parts=raw_parts,
        )

    def test_connection(self) -> tuple[bool, str]:
        try:
            client = self._get_client()
            models = list(client.models.list())
            return True, f"Connected to Gemini API ({len(models)} models available, active: {self.model_name})."
        except Exception as exc:  # noqa: BLE001
            return False, f"Gemini connection failed: {exc}"
