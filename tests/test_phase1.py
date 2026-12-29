"""Phase 1 test suite: config, SQLite DB, LLM providers, agent, and PySide6 UI smoke tests."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Callable

import pytest

from core.agent import JarvisAgent
from core.config import AppConfig
from core.database import Database
from llm.base import ChatMessage, LLMProvider, LLMResponse, ToolSchema
from llm.factory import create_provider
from llm.gemini_provider import GeminiProvider
from llm.ollama_provider import OllamaProvider
from llm.prompts import build_system_prompt


class DummyProvider(LLMProvider):
    provider_name = "dummy"

    def __init__(self, reply: str = "Assalamu Alaikum Rakib! Ami Jarvis.") -> None:
        super().__init__(model_name="dummy-1")
        self.reply = reply
        self.seen_messages: list[ChatMessage] = []

    def chat(
        self,
        messages: list[ChatMessage],
        system_prompt: str,
        tools: list[ToolSchema] | None = None,
        on_token: Callable[[str], None] | None = None,
    ) -> LLMResponse:
        self.seen_messages = list(messages)
        if on_token:
            for word in self.reply.split(" "):
                on_token(word + " ")
        return LLMResponse(text=self.reply)

    def test_connection(self) -> tuple[bool, str]:
        return True, "Dummy OK"


def test_config_loads_and_does_not_persist_secret(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "LLM_PROVIDER=gemini\nGEMINI_API_KEY=super_secret_123\nGEMINI_MODEL=gemini-flash-latest\n",
        encoding="utf-8",
    )
    settings_file = tmp_path / "settings.json"
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("LLM_PROVIDER", raising=False)

    cfg = AppConfig.load(env_path=env_file, settings_path=settings_file)
    assert cfg.llm_provider == "gemini"
    assert cfg.gemini_api_key == "super_secret_123"
    assert cfg.has_valid_gemini_key()

    cfg.user_name = "Rakibul"
    cfg.save(settings_path=settings_file)
    saved_text = settings_file.read_text(encoding="utf-8")
    assert "super_secret_123" not in saved_text
    assert "Rakibul" in saved_text


def test_database_crud_conversations_notes_reminders(tmp_path: Path) -> None:
    db = Database(tmp_path / "jarvis.db")
    try:
        cid = db.create_conversation("Test Chat")
        db.add_message(cid, "user", "Hello Jarvis")
        db.add_message(cid, "assistant", "Hello Rakib!")

        msgs = db.get_messages(cid)
        assert len(msgs) == 2
        assert msgs[0]["role"] == "user"
        assert msgs[1]["content"] == "Hello Rakib!"

        note = db.upsert_note("Ideas", "Build Jarvis in Python", tags="ai,python")
        assert note["title"] == "Ideas"
        assert len(db.list_notes("Python")) == 1
        assert db.delete_note("Ideas") is True

        rid = db.add_reminder("Drink water", "2026-12-30T10:00:00")
        due = db.get_due_reminders("2026-12-30T10:05:00")
        assert len(due) == 1 and due[0]["id"] == rid
        db.mark_reminder_notified(rid)
        assert db.get_due_reminders("2026-12-30T10:10:00") == []
    finally:
        db.close()


def test_provider_factory_and_prompt() -> None:
    cfg = AppConfig(llm_provider="gemini", gemini_api_key="abc", gemini_model="gemini-flash-latest")
    p1 = create_provider(cfg)
    assert isinstance(p1, GeminiProvider)

    cfg.llm_provider = "ollama"
    cfg.ollama_model = "qwen2.5"
    p2 = create_provider(cfg)
    assert isinstance(p2, OllamaProvider)

    prompt = build_system_prompt(user_name="Rakib", language_mode="auto")
    assert "Banglish" in prompt
    assert "Rakib" in prompt


def test_agent_persists_chat_and_streams_tokens(tmp_path: Path) -> None:
    db = Database(tmp_path / "jarvis.db")
    try:
        cfg = AppConfig(db_path=str(tmp_path / "jarvis.db"))
        dummy = DummyProvider(reply="Bhalo achi bro!")
        agent = JarvisAgent(config=cfg, db=db, provider=dummy)

        cid = db.create_conversation("New Session")
        tokens: list[str] = []
        reply = agent.respond(cid, "Kemon acho Jarvis?", on_token=tokens.append)

        assert reply == "Bhalo achi bro!"
        assert "".join(tokens).strip() == "Bhalo achi bro!"

        msgs = db.get_messages(cid)
        assert len(msgs) == 2
        assert msgs[0]["content"] == "Kemon acho Jarvis?"
        assert msgs[1]["content"] == "Bhalo achi bro!"

        convs = db.list_conversations()
        assert convs[0]["title"] == "Kemon acho Jarvis?"
    finally:
        db.close()


def test_ui_smoke_offscreen(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    from ui.main_window import MainWindow
    from ui.orb_widget import OrbState
    from ui.theme import STYLESHEET

    app = QApplication.instance() or QApplication([])
    app.setStyleSheet(STYLESHEET)

    db = Database(tmp_path / "ui_test.db")
    try:
        cfg = AppConfig(
            db_path=str(tmp_path / "ui_test.db"),
            wake_word_enabled=False,
            tts_enabled=False,
        )
        agent = JarvisAgent(config=cfg, db=db, provider=DummyProvider())
        win = MainWindow(config=cfg, db=db, agent=agent)

        assert win.pages.currentIndex() == 0  # Dashboard is primary
        assert win.orb.state == OrbState.IDLE
        win.orb.set_state(OrbState.LISTENING)
        assert win.orb.state == OrbState.LISTENING
        win.orb.set_state(OrbState.THINKING)
        assert win.orb.state == OrbState.THINKING
        win.orb.set_state(OrbState.SPEAKING)
        assert win.orb.state == OrbState.SPEAKING

        win.stats_widget.refresh()
        win.quit_application()
    finally:
        db.close()
