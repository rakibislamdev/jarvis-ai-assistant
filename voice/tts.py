"""Non-blocking Text-to-Speech engine using pyttsx3 on a dedicated worker thread."""

from __future__ import annotations

import queue
import re
import threading
from typing import Any

from PySide6.QtCore import QObject, Signal


def clean_text_for_speech(text: str) -> str:
    """Strip markdown formatting so spoken responses sound natural."""
    cleaned = re.sub(r"```[\s\S]*?```", " code snippet omitted. ", text)
    cleaned = re.sub(r"`([^`]+)`", r"\1", cleaned)
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
    cleaned = re.sub(r"[*_#>~]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


class TTSEngine(QObject):
    """Dedicated-thread pyttsx3 speech engine with queue & interrupt support."""

    speaking_started = Signal()
    speaking_finished = Signal()
    error_occurred = Signal(str)

    def __init__(self, rate: int = 180, voice_id: str = "", parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._rate = rate
        self._voice_id = voice_id
        self._queue: queue.Queue[str | None] = queue.Queue()
        self._stop_event = threading.Event()
        self._engine: Any = None
        self._is_speaking = False
        self._thread = threading.Thread(target=self._worker_loop, name="JarvisTTS", daemon=True)
        self._thread.start()

    @property
    def is_speaking(self) -> bool:
        return self._is_speaking

    def set_rate(self, rate: int) -> None:
        self._rate = int(rate)

    def set_voice(self, voice_id: str) -> None:
        self._voice_id = voice_id

    def speak(self, text: str) -> None:
        cleaned = clean_text_for_speech(text)
        if cleaned:
            self._queue.put(cleaned)

    def stop(self) -> None:
        # Clear pending utterances and interrupt active speech
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
        if self._engine is not None:
            try:
                self._engine.stop()
            except Exception:  # noqa: BLE001
                pass

    def shutdown(self) -> None:
        self._stop_event.set()
        self.stop()
        self._queue.put(None)

    def _worker_loop(self) -> None:
        try:
            import comtypes

            comtypes.CoInitialize()
        except Exception:  # noqa: BLE001
            pass

        while not self._stop_event.is_set():
            text = self._queue.get()
            if text is None or self._stop_event.is_set():
                break
            try:
                import pyttsx3

                if self._engine is None:
                    self._engine = pyttsx3.init()
                self._engine.setProperty("rate", self._rate)
                if self._voice_id:
                    self._engine.setProperty("voice", self._voice_id)

                self._is_speaking = True
                self.speaking_started.emit()
                self._engine.say(text)
                self._engine.runAndWait()
            except Exception as exc:  # noqa: BLE001
                self.error_occurred.emit(f"TTS error: {exc}")
                self._engine = None
            finally:
                self._is_speaking = False
                self.speaking_finished.emit()
