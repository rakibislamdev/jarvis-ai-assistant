"""Phase 4 test suite: Windows startup registry helper, system tray icon, and wake-word listener."""

from __future__ import annotations

import pytest

from core.startup import default_startup_command, is_startup_enabled, set_startup_enabled
from voice.wake_word import WakeWordListener


def test_default_startup_command_points_to_main_py() -> None:
    cmd = default_startup_command()
    assert "main.py" in cmd
    assert "python" in cmd.lower()


def test_startup_registry_toggle_with_test_key() -> None:
    test_name = "JarvisUnitTestTemporaryKey"
    try:
        ok, _msg = set_startup_enabled(True, app_name=test_name, command='"python.exe" "main.py"')
        assert ok is True
        assert is_startup_enabled(app_name=test_name) is True

        ok2, _msg2 = set_startup_enabled(False, app_name=test_name)
        assert ok2 is True
        assert is_startup_enabled(app_name=test_name) is False
    finally:
        set_startup_enabled(False, app_name=test_name)


def test_wake_word_listener_threshold_and_pause_state() -> None:
    listener = WakeWordListener(threshold=0.55)
    assert listener.threshold == pytest.approx(0.55)
    listener.set_threshold(0.8)
    assert listener.threshold == pytest.approx(0.8)
    listener.pause()
    assert listener._paused.is_set() is True
    listener.resume()
    assert listener._paused.is_set() is False


def test_tray_icon_creation_offscreen(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    from ui.tray import JarvisTrayIcon, create_jarvis_icon

    _app = QApplication.instance() or QApplication([])
    icon = create_jarvis_icon(64)
    assert not icon.isNull()

    tray = JarvisTrayIcon(wake_word_enabled=True)
    assert tray.wake_action.isChecked() is True
    tray.set_wake_word_checked(False)
    assert tray.wake_action.isChecked() is False
