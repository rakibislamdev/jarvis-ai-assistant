"""Speech-to-Text engine powered by faster-whisper (supports English, Bangla, and Banglish)."""

from __future__ import annotations

import threading
from typing import Any

import numpy as np
from PySide6.QtCore import QThread, Signal


class WhisperSTT:
    """Lazy-loading faster-whisper wrapper."""

    def __init__(self, model_size: str = "small", device: str = "cpu", compute_type: str = "int8") -> None:
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self._model: Any = None
        self._lock = threading.Lock()

    def set_model_size(self, model_size: str) -> None:
        if model_size != self.model_size:
            with self._lock:
                self.model_size = model_size
                self._model = None

    def _ensure_model(self) -> Any:
        with self._lock:
            if self._model is None:
                from faster_whisper import WhisperModel

                self._model = WhisperModel(
                    self.model_size,
                    device=self.device,
                    compute_type=self.compute_type,
                )
            return self._model

    def transcribe(self, audio: np.ndarray, language: str | None = None) -> str:
        """Transcribe a 16 kHz mono float32 audio array to text."""
        if audio.size < 1600:  # < 0.1s
            return ""
        model = self._ensure_model()
        # Only pass explicit language for 'en' or 'bn'; 'auto' / 'banglish' uses auto-detect
        lang_arg = language if language in ("en", "bn") else None
        segments, _info = model.transcribe(
            audio,
            language=lang_arg,
            vad_filter=True,
            beam_size=3,
        )
        return " ".join(seg.text.strip() for seg in segments if seg.text.strip()).strip()


class STTWorker(QThread):
    """Runs faster-whisper transcription off the UI thread."""

    transcription_ready = Signal(str)
    error_occurred = Signal(str)

    def __init__(
        self,
        stt: WhisperSTT,
        audio: np.ndarray,
        language: str | None = None,
        parent: Any = None,
    ) -> None:
        super().__init__(parent)
        self._stt = stt
        self._audio = audio
        self._language = language

    def run(self) -> None:
        try:
            text = self._stt.transcribe(self._audio, language=self._language)
            self.transcription_ready.emit(text)
        except Exception as exc:  # noqa: BLE001
            self.error_occurred.emit(str(exc))
