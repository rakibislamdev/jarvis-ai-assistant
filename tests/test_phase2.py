"""Phase 2 test suite: tool auto-discovery, allowlist, confirmation gate, tools, and agent tool loop."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

import pytest

from core.agent import JarvisAgent
from core.config import AppConfig
from core.database import Database
from core.tool_executor import ToolExecutor
from core.tool_registry import ToolRegistry
from llm.base import ChatMessage, LLMProvider, LLMResponse, ToolCall, ToolSchema


class ToolCallingDummyProvider(LLMProvider):
    """Simulates a 2-turn tool-calling LLM: calls get_system_stats, then summarizes."""

    provider_name = "dummy-tools"

    def __init__(self) -> None:
        super().__init__(model_name="dummy-tools-1")
        self.calls = 0

    def chat(
        self,
        messages: list[ChatMessage],
        system_prompt: str,
        tools: list[ToolSchema] | None = None,
        on_token: Callable[[str], None] | None = None,
    ) -> LLMResponse:
        self.calls += 1
        if self.calls == 1:
            return LLMResponse(
                text="",
                tool_calls=[ToolCall(id="tc-1", name="get_system_stats", arguments={})],
            )
        tool_msg = [m for m in messages if m.role == "tool"][-1]
        reply = f"System check complete: {tool_msg.content}"
        if on_token:
            on_token(reply)
        return LLMResponse(text=reply)

    def test_connection(self) -> tuple[bool, str]:
        return True, "OK"


def test_tool_registry_auto_discovers_all_tools() -> None:
    reg = ToolRegistry()
    count = reg.discover()
    names = {t.name for t in reg.list_tools()}
    expected = {
        "open_app",
        "close_app",
        "open_website",
        "web_search",
        "find_files",
        "volume_control",
        "take_screenshot",
        "get_system_stats",
        "manage_reminders",
        "open_in_vscode",
        "manage_notes",
        "power_control",
    }
    assert count >= len(expected)
    assert expected.issubset(names)


def test_unregistered_tool_and_unlisted_app_are_blocked(tmp_path: Path) -> None:
    db = Database(tmp_path / "t.db")
    try:
        cfg = AppConfig(db_path=str(tmp_path / "t.db"))
        executor = ToolExecutor(config=cfg, db=db)

        res_unknown = executor.execute("run_shell_command", {"cmd": "whoami"})
        assert "not registered" in res_unknown.lower()

        res_app = executor.execute("open_app", {"app_name": "powershell_evil"})
        assert "not in the allowlist" in res_app.lower()
    finally:
        db.close()


def test_confirmation_gate_blocks_when_denied_and_allows_when_approved(tmp_path: Path) -> None:
    db = Database(tmp_path / "t.db")
    try:
        cfg = AppConfig(db_path=str(tmp_path / "t.db"))
        prompts_seen: list[str] = []

        def deny(_name: str, prompt: str, _args: dict[str, Any]) -> bool:
            prompts_seen.append(prompt)
            return False

        def approve(_name: str, prompt: str, _args: dict[str, Any]) -> bool:
            prompts_seen.append(prompt)
            return True

        executor = ToolExecutor(config=cfg, db=db, confirm_callback=deny)

        # Shutdown must ask confirmation and be cancelled when denied
        out = executor.execute("power_control", {"action": "shutdown"})
        assert "cancelled by user" in out.lower()
        assert len(prompts_seen) == 1

        # First note save needs no confirmation
        out1 = executor.execute("manage_notes", {"action": "save", "title": "Todo", "content": "v1"})
        assert "saved note" in out1.lower()

        # Overwriting existing note triggers confirmation -> denied
        out2 = executor.execute("manage_notes", {"action": "save", "title": "Todo", "content": "v2"})
        assert "cancelled by user" in out2.lower()
        assert db.get_note("Todo")["content"] == "v1"  # type: ignore[index]

        # Deleting existing note -> approved
        executor.confirm_callback = approve
        out3 = executor.execute("manage_notes", {"action": "delete", "title": "Todo"})
        assert "deleted note" in out3.lower()
        assert db.get_note("Todo") is None
    finally:
        db.close()


def test_find_files_and_reminders_and_system_stats(tmp_path: Path) -> None:
    sample = tmp_path / "jarvis_secret_blueprint.txt"
    sample.write_text("arc reactor", encoding="utf-8")

    db = Database(tmp_path / "t.db")
    try:
        cfg = AppConfig(db_path=str(tmp_path / "t.db"), search_roots=[str(tmp_path)])
        executor = ToolExecutor(config=cfg, db=db)

        found = executor.execute("find_files", {"query": "blueprint"})
        assert "jarvis_secret_blueprint.txt" in found

        stats = executor.execute("get_system_stats", {})
        assert "CPU:" in stats and "RAM:" in stats

        rem = executor.execute(
            "manage_reminders",
            {"action": "add", "message": "Test reminder", "minutes_from_now": 10},
        )
        assert "Reminder #" in rem
        listed = executor.execute("manage_reminders", {"action": "list"})
        assert "Test reminder" in listed
    finally:
        db.close()


def test_agent_executes_multi_turn_tool_loop(tmp_path: Path) -> None:
    db = Database(tmp_path / "agent_tools.db")
    try:
        cfg = AppConfig(db_path=str(tmp_path / "agent_tools.db"))
        executor = ToolExecutor(config=cfg, db=db)
        agent = JarvisAgent(
            config=cfg,
            db=db,
            provider=ToolCallingDummyProvider(),
            tool_executor=executor,
        )
        cid = db.create_conversation("Tool Test")
        statuses: list[str] = []
        reply = agent.respond(cid, "Show CPU and RAM", on_tool_status=statuses.append)

        assert "CPU:" in reply
        assert any("get_system_stats" in s for s in statuses)
    finally:
        db.close()
