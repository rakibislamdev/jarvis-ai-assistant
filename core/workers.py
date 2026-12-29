"""Background QThread workers so LLM, tool, and audio tasks never freeze the UI."""

from __future__ import annotations

import traceback
from typing import Any, Callable

from PySide6.QtCore import QThread, Signal


class ChatWorker(QThread):
    """Runs an LLM chat turn off the UI thread and streams tokens back via Qt signals."""

    token_received = Signal(str)
    tool_status = Signal(str)
    finished_reply = Signal(str)
    error_occurred = Signal(str)

    def __init__(
        self,
        task_fn: Callable[[Callable[[str], None], Callable[[str], None]], str],
        parent: Any = None,
    ) -> None:
        super().__init__(parent)
        self._task_fn = task_fn

    def run(self) -> None:
        try:
            reply = self._task_fn(self.token_received.emit, self.tool_status.emit)
            self.finished_reply.emit(reply)
        except Exception as exc:  # noqa: BLE001
            tb = traceback.format_exc(limit=3)
            self.error_occurred.emit(f"{exc}\n\n{tb}")


class FunctionWorker(QThread):
    """Generic one-shot background worker (e.g. testing LLM provider connections)."""

    result_ready = Signal(object)
    error_occurred = Signal(str)

    def __init__(self, fn: Callable[[], Any], parent: Any = None) -> None:
        super().__init__(parent)
        self._fn = fn

    def run(self) -> None:
        try:
            res = self._fn()
            self.result_ready.emit(res)
        except Exception as exc:  # noqa: BLE001
            self.error_occurred.emit(str(exc))
