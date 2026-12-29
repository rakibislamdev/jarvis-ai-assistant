"""Abstract LLM provider interface and normalized message/tool types."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class ToolSchema:
    """Provider-agnostic tool definition using JSON Schema."""

    name: str
    description: str
    parameters: dict[str, Any]


@dataclass
class ToolCall:
    """Normalized tool call returned by an LLM provider."""

    id: str
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass
class ChatMessage:
    """Normalized conversation turn."""

    role: str  # "user" | "assistant" | "tool"
    content: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    tool_name: str | None = None
    tool_call_id: str | None = None
    raw_parts: Any = None


@dataclass
class LLMResponse:
    """Normalized LLM completion result."""

    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    raw: Any = None
    raw_parts: Any = None


class LLMProvider(ABC):
    """Abstract base class for all LLM backends."""

    provider_name: str = "base"

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name

    @abstractmethod
    def chat(
        self,
        messages: list[ChatMessage],
        system_prompt: str,
        tools: list[ToolSchema] | None = None,
        on_token: Callable[[str], None] | None = None,
    ) -> LLMResponse:
        """Send conversation history and optional tools, returning text and/or tool calls."""

    @abstractmethod
    def test_connection(self) -> tuple[bool, str]:
        """Verify credentials/connectivity and return (ok, human_message)."""
