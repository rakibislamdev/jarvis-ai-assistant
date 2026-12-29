"""Phase 3 test suite: audio recorder, faster-whisper STT wrapper, and pyttsx3 TTS cleaning/lifecycle."""

from __future__ import annotations

import numpy as np

from voice.audio_capture import AudioRecorder
from voice.stt import WhisperSTT
from voice.tts import TTSEngine, clean_text_for_speech


def test_clean_text_for_speech_strips_markdown() -> None:
    raw = "**Hello Rakib!** Check [Google](https://google.com) and `print('hi')`\n```python\nx=1\n```"
    cleaned = clean_text_for_speech(raw)
    assert "**" not in cleaned
    assert "`" not in cleaned
    assert "Hello Rakib!" in cleaned
    assert "Google" in cleaned
    assert "code snippet omitted" in cleaned


def test_stt_ignores_empty_or_tiny_audio() -> None:
    stt = WhisperSTT(model_size="tiny")
    # Tiny audio (< 0.1s) should return empty string without even loading the model
    assert stt.transcribe(np.zeros(100, dtype=np.float32)) == ""
    assert stt._model is None


def test_audio_recorder_stop_when_idle_returns_empty_array() -> None:
    rec = AudioRecorder()
    assert rec.is_recording is False
    arr = rec.stop()
    assert isinstance(arr, np.ndarray)
    assert arr.size == 0


def test_tts_engine_starts_and_shuts_down_cleanly() -> None:
    tts = TTSEngine(rate=190)
    assert tts.is_speaking is False
    tts.set_rate(200)
    tts.stop()
    tts.shutdown()
