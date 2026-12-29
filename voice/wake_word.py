"""Continuous background 'Hey Jarvis' wake word listener powered by openWakeWord."""

from __future__ import annotations

import threading
import time
from typing import Any

import numpy as np
from PySide6.QtCore import QThread, Signal


class WakeWordListener(QThread):
    """Low-CPU background thread listening for 'Hey Jarvis' via openWakeWord (ONNX)."""

    wake_word_detected = Signal(float)
    status_changed = Signal(str)
    error_occurred = Signal(str)

    SAMPLE_RATE = 16000
    CHUNK_SAMPLES = 1280  # 80 ms frames expected by openWakeWord
    MODEL_NAME = "hey_jarvis"

    def __init__(self, threshold: float = 0.5, parent: Any = None) -> None:
        super().__init__(parent)
        self.threshold = float(threshold)
        self._stop_event = threading.Event()
        self._paused = threading.Event()  # set = paused
        self._cooldown_sec = 2.5

    def set_threshold(self, threshold: float) -> None:
        self.threshold = max(0.1, min(0.95, float(threshold)))

    def pause(self) -> None:
        self._paused.set()

    def resume(self) -> None:
        self._paused.clear()

    def stop_listener(self) -> None:
        self._stop_event.set()
        self._paused.clear()

    def run(self) -> None:
        self._stop_event.clear()
        try:
            import openwakeword
            from openwakeword.model import Model
            import sounddevice as sd
        except Exception as exc:  # noqa: BLE001
            self.error_occurred.emit(f"Wake word dependencies unavailable: {exc}")
            return

        try:
            self.status_changed.emit('Loading "Hey Jarvis" wake word model...')
            try:
                oww_model = Model(wakeword_models=[self.MODEL_NAME], inference_framework="onnx")
            except Exception:
                # Download pretrained hey_jarvis ONNX model on first run
                openwakeword.utils.download_models([self.MODEL_NAME])
                oww_model = Model(wakeword_models=[self.MODEL_NAME], inference_framework="onnx")

            self.status_changed.emit('Wake word active ("Hey Jarvis")')
            last_trigger = 0.0

            with sd.InputStream(
                samplerate=self.SAMPLE_RATE,
                channels=1,
                dtype="int16",
                blocksize=self.CHUNK_SAMPLES,
            ) as stream:
                while not self._stop_event.is_set():
                    data, _overflowed = stream.read(self.CHUNK_SAMPLES)
                    if self._paused.is_set():
                        time.sleep(0.05)
                        continue
                    pcm = np.asarray(data, dtype=np.int16).reshape(-1)
                    preds = oww_model.predict(pcm)
                    score = 0.0
                    for key, val in preds.items():
                        if "jarvis" in key.lower():
                            score = max(score, float(val))
                    now = time.monotonic()
                    if score >= self.threshold and (now - last_trigger) >= self._cooldown_sec:
                        last_trigger = now
                        oww_model.reset()
                        self.wake_word_detected.emit(score)
        except Exception as exc:  # noqa: BLE001
            self.error_occurred.emit(f"Wake word listener stopped: {exc}")
        finally:
            self.status_changed.emit("")
