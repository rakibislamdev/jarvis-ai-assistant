"""Background reminder poller that emits Qt signals when local SQLite reminders are due."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QObject, QTimer, Signal

from core.database import Database


class ReminderService(QObject):
    """Periodically checks SQLite for due reminders and notifies the UI/tray."""

    reminder_due = Signal(dict)

    def __init__(self, db: Database, interval_ms: int = 10_000, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.db = db
        self._timer = QTimer(self)
        self._timer.setInterval(interval_ms)
        self._timer.timeout.connect(self.check_now)

    def start(self) -> None:
        self._timer.start()
        self.check_now()

    def stop(self) -> None:
        self._timer.stop()

    def check_now(self) -> None:
        now_iso = datetime.now().isoformat(timespec="seconds")
        due_items = self.db.get_due_reminders(now_iso)
        for item in due_items:
            self.db.mark_reminder_notified(item["id"])
            self.reminder_due.emit(item)
