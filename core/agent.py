"""Jarvis Agent: orchestrates conversation history, LLM calls, and (Phase 2) tool loops."""

from __future__ import annotations

from typing import Any, Callable

from core.config import AppConfig
from core.database import Database
from llm.base import ChatMessage, LLMProvider, ToolSchema
from llm.factory import create_provider
from llm.prompts import build_system_prompt


class JarvisAgent:
    """High-level assistant controller connecting SQLite memory, LLM provider, and tools."""

    MAX_TOOL_ROUNDS = 6

    def __init__(
        self,
        config: AppConfig,
        db: Database,
        provider: LLMProvider | None = None,
        tool_executor: Any = None,
    ) -> None:
        self.config = config
        self.db = db
        self.provider: LLMProvider = provider or create_provider(config)
        self.tool_executor = tool_executor

    def reload_provider(self) -> None:
        self.provider = create_provider(self.config)

    def _load_history(self, conversation_id: int, limit: int = 30) -> list[ChatMessage]:
        rows = self.db.get_messages(conversation_id, limit=limit)
        history: list[ChatMessage] = []
        for row in rows:
            role = row["role"]
            if role in ("user", "assistant"):
                history.append(ChatMessage(role=role, content=row["content"]))
        return history

    def respond(
        self,
        conversation_id: int,
        user_text: str,
        on_token: Callable[[str], None] | None = None,
        on_tool_status: Callable[[str], None] | None = None,
    ) -> str:
        """Persist user message, invoke LLM (with tool loop if enabled), persist & return reply."""
        # Auto-title new conversations from the first user message
        existing = self.db.get_messages(conversation_id, limit=1)
        if not existing:
            clean_title = " ".join(user_text.strip().split())[:42]
            if clean_title:
                self.db.update_conversation_title(conversation_id, clean_title)

        self.db.add_message(conversation_id, "user", user_text)
        messages = self._load_history(conversation_id)
        system_prompt = build_system_prompt(
            user_name=self.config.user_name,
            language_mode=self.config.language_mode,
        )

        tools: list[ToolSchema] | None = None
        if self.tool_executor is not None:
            tools = self.tool_executor.get_schemas()

        final_text = ""
        for _ in range(self.MAX_TOOL_ROUNDS):
            response = self.provider.chat(
                messages=messages,
                system_prompt=system_prompt,
                tools=tools,
                on_token=on_token,
            )

            if response.tool_calls and self.tool_executor is not None:
                messages.append(
                    ChatMessage(
                        role="assistant",
                        content=response.text,
                        tool_calls=response.tool_calls,
                        raw_parts=response.raw_parts,
                    )
                )
                for tc in response.tool_calls:
                    if on_tool_status:
                        on_tool_status(f"Running tool: {tc.name}...")
                    result_str = self.tool_executor.execute(tc.name, tc.arguments)
                    messages.append(
                        ChatMessage(
                            role="tool",
                            content=result_str,
                            tool_name=tc.name,
                            tool_call_id=tc.id,
                        )
                    )
                continue

            final_text = response.text.strip()
            break

        if not final_text:
            final_text = "Done."

        self.db.add_message(conversation_id, "assistant", final_text)
        return final_text
