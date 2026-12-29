"""Local SQLite persistence for conversations, messages, notes, and reminders."""

from __future__ import annotations

import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    """Thread-safe SQLite database for Jarvis."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA foreign_keys=ON;")
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    tool_name TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL UNIQUE,
                    content TEXT NOT NULL,
                    tags TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS reminders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message TEXT NOT NULL,
                    remind_at TEXT NOT NULL,
                    completed INTEGER NOT NULL DEFAULT 0,
                    notified INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id, id);
                CREATE INDEX IF NOT EXISTS idx_reminders_due ON reminders(completed, notified, remind_at);
                """
            )
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # ── Conversations ───────────────────────────────────────────

    def create_conversation(self, title: str = "New Session") -> int:
        now = _utc_now()
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO conversations (title, created_at, updated_at) VALUES (?, ?, ?)",
                (title, now, now),
            )
            self._conn.commit()
            return int(cur.lastrowid)

    def list_conversations(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, title, created_at, updated_at FROM conversations "
                "ORDER BY updated_at DESC, id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def update_conversation_title(self, conversation_id: int, title: str) -> None:
        with self._lock:
            self._conn.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                (title, _utc_now(), conversation_id),
            )
            self._conn.commit()

    def delete_conversation(self, conversation_id: int) -> bool:
        with self._lock:
            cur = self._conn.execute(
                "DELETE FROM conversations WHERE id = ?",
                (conversation_id,),
            )
            self._conn.commit()
            return cur.rowcount > 0

    # ── Messages ────────────────────────────────────────────────

    def add_message(
        self,
        conversation_id: int,
        role: str,
        content: str,
        tool_name: str | None = None,
    ) -> int:
        now = _utc_now()
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO messages (conversation_id, role, content, tool_name, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (conversation_id, role, content, tool_name, now),
            )
            self._conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id),
            )
            self._conn.commit()
            return int(cur.lastrowid)

    def get_messages(self, conversation_id: int, limit: int = 100) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, conversation_id, role, content, tool_name, created_at "
                "FROM messages WHERE conversation_id = ? ORDER BY id ASC LIMIT ?",
                (conversation_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    # ── Notes ───────────────────────────────────────────────────

    def get_note(self, title: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT id, title, content, tags, created_at, updated_at FROM notes WHERE LOWER(title) = LOWER(?)",
                (title,),
            ).fetchone()
            return dict(row) if row else None

    def upsert_note(self, title: str, content: str, tags: str = "") -> dict[str, Any]:
        now = _utc_now()
        with self._lock:
            existing = self.get_note(title)
            if existing:
                self._conn.execute(
                    "UPDATE notes SET content = ?, tags = ?, updated_at = ? WHERE id = ?",
                    (content, tags, now, existing["id"]),
                )
            else:
                self._conn.execute(
                    "INSERT INTO notes (title, content, tags, created_at, updated_at) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (title, content, tags, now, now),
                )
            self._conn.commit()
            return self.get_note(title) or {}

    def list_notes(self, query: str = "") -> list[dict[str, Any]]:
        with self._lock:
            if query:
                like = f"%{query}%"
                rows = self._conn.execute(
                    "SELECT id, title, content, tags, created_at, updated_at FROM notes "
                    "WHERE title LIKE ? OR content LIKE ? OR tags LIKE ? ORDER BY updated_at DESC",
                    (like, like, like),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT id, title, content, tags, created_at, updated_at FROM notes ORDER BY updated_at DESC"
                ).fetchall()
            return [dict(r) for r in rows]

    def delete_note(self, title: str) -> bool:
        with self._lock:
            cur = self._conn.execute(
                "DELETE FROM notes WHERE LOWER(title) = LOWER(?)",
                (title,),
            )
            self._conn.commit()
            return cur.rowcount > 0

    # ── Reminders ───────────────────────────────────────────────

    def add_reminder(self, message: str, remind_at: str) -> int:
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO reminders (message, remind_at, completed, notified, created_at) "
                "VALUES (?, ?, 0, 0, ?)",
                (message, remind_at, _utc_now()),
            )
            self._conn.commit()
            return int(cur.lastrowid)

    def list_reminders(self, include_completed: bool = False) -> list[dict[str, Any]]:
        with self._lock:
            if include_completed:
                rows = self._conn.execute(
                    "SELECT id, message, remind_at, completed, notified, created_at "
                    "FROM reminders ORDER BY remind_at ASC"
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT id, message, remind_at, completed, notified, created_at "
                    "FROM reminders WHERE completed = 0 ORDER BY remind_at ASC"
                ).fetchall()
            return [dict(r) for r in rows]

    def get_due_reminders(self, now_iso: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, message, remind_at, completed, notified, created_at "
                "FROM reminders WHERE completed = 0 AND notified = 0 AND remind_at <= ? "
                "ORDER BY remind_at ASC",
                (now_iso,),
            ).fetchall()
            return [dict(r) for r in rows]

    def mark_reminder_notified(self, reminder_id: int) -> None:
        with self._lock:
            self._conn.execute(
                "UPDATE reminders SET notified = 1, completed = 1 WHERE id = ?",
                (reminder_id,),
            )
            self._conn.commit()

    def delete_reminder(self, reminder_id: int) -> bool:
        with self._lock:
            cur = self._conn.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
            self._conn.commit()
            return cur.rowcount > 0
