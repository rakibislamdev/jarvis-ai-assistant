"""Microphone capture via sounddevice with real-time RMS level signal and optional silence auto-stop."""

from __future__ import annotations

import threading
import time
from typing import Any

import numpy as np
from PySide6.QtCore import QObject, Signal


class AudioRecorder(QObject):
    """Non-blocking 16 kHz mono microphone recorder for Push-to-Talk and wake-word capture."""

    audio_level = Signal(float)
    auto_stopped = Signal(object)  # emits np.ndarray when auto-silence triggers
    error_occurred = Signal(str)

    SAMPLE_RATE = 16000
    CHANNELS = 1

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._lock = threading.Lock()
        self._frames: list[np.ndarray] = []
        self._stream: Any = None
        self._recording = False

        # Auto-stop on silence (used after wake word)
        self._auto_stop = False
        self._speech_detected = False
        self._last_voice_time = 0.0
        self._start_time = 0.0
        self._silence_timeout = 1.6
        self._max_duration = 15.0
        self._silence_threshold = 0.015

    @property
    def is_recording(self) -> bool:
        return self._recording

    def start(self, auto_stop: bool = False) -> bool:
        """Start capturing microphone audio. Returns True if started successfully."""
        if self._recording:
            return True
        try:
            import sounddevice as sd
        except Exception as exc:  # noqa: BLE001
            self.error_occurred.emit(f"sounddevice unavailable: {exc}")
            return False

        with self._lock:
            self._frames = []
            self._auto_stop = auto_stop
            self._speech_detected = False
            now = time.monotonic()
            self._start_time = now
            self._last_voice_time = now

        try:
            self._stream = sd.InputStream(
                samplerate=self.SAMPLE_RATE,
                channels=self.CHANNELS,
                dtype="float32",
                blocksize=1024,
                callback=self._audio_callback,
            )
            self._stream.start()
            self._recording = True
            return True
        except Exception as exc:  # noqa: BLE001
            self._stream = None
            self._recording = False
            self.error_occurred.emit(f"Microphone error: {exc}")
            return False

    def stop(self) -> np.ndarray:
        """Stop recording and return concatenated 16 kHz float32 mono audio."""
        if not self._recording:
            return np.zeros(0, dtype=np.float32)

        self._recording = False
        stream = self._stream
        self._stream = None
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:  # noqa: BLE001
                pass

        self.audio_level.emit(0.0)
        with self._lock:
            if not self._frames:
                return np.zeros(0, dtype=np.float32)
            audio = np.concatenate(self._frames, axis=0).reshape(-1).astype(np.float32)
            self._frames = []
            return audio

    def _audio_callback(self, indata: np.ndarray, _frames: int, _time_info: Any, _status: Any) -> None:
        if not self._recording:
            return
        chunk = indata.copy()
        rms = float(np.sqrt(np.mean(np.square(chunk))))
        norm_level = min(1.0, rms * 10.0)
        self.audio_level.emit(norm_level)

        should_finish = False
        with self._lock:
            self._frames.append(chunk)
            if self._auto_stop:
                now = time.monotonic()
                if rms >= self._silence_threshold:
                    self._speech_detected = True
                    self._last_voice_time = now
                elapsed = now - self._start_time
                silent_for = now - self._last_voice_time
                if elapsed >= self._max_duration:
                    should_finish = True
                elif self._speech_detected and silent_for >= self._silence_timeout:
                    should_finish = True
                elif not self._speech_detected and elapsed >= 5.0:
                    should_finish = True

        if should_finish:
            threading.Thread(target=self._finish_auto_stop, daemon=True).start()

    def _finish_auto_stop(self) -> None:
        audio = self.stop()
        self.auto_stopped.emit(audio)
