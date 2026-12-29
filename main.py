"""Jarvis desktop assistant entry point (supports --minimized for Windows startup)."""

from __future__ import annotations

import signal
import sys

from PySide6.QtWidgets import QApplication

from core.agent import JarvisAgent
from core.config import AppConfig
from core.database import Database
from core.tool_executor import ToolExecutor
from ui.main_window import MainWindow
from ui.theme import STYLESHEET


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Jarvis")
    app.setQuitOnLastWindowClosed(False)
    app.setStyleSheet(STYLESHEET)

    config = AppConfig.load()
    db = Database(config.db_path)
    executor = ToolExecutor(config=config, db=db)
    agent = JarvisAgent(config=config, db=db, tool_executor=executor)

    window = MainWindow(config=config, db=db, agent=agent)
    executor.confirm_callback = window.request_tool_confirmation

    # Handle Ctrl+C in terminal cleanly without KeyboardInterrupt spam in Qt timers
    def _handle_sigint(*_args: object) -> None:
        window.quit_application()
        app.quit()

    signal.signal(signal.SIGINT, _handle_sigint)

    start_minimized = "--minimized" in sys.argv
    if start_minimized and window.tray is not None and window.tray.isVisible():
        window.tray.notify(
            "Jarvis Ready",
            'Running in background. Say "Hey Jarvis" anytime to summon.',
        )
    else:
        window.show()
        if config.tts_enabled:
            window.tts.speak(f"Jarvis online. Ready when you are, {config.user_name}.")

    exit_code = app.exec()
    db.close()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
