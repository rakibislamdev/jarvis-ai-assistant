"""Jarvis desktop assistant entry point."""

from __future__ import annotations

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
    app.setStyleSheet(STYLESHEET)

    config = AppConfig.load()
    db = Database(config.db_path)
    executor = ToolExecutor(config=config, db=db)
    agent = JarvisAgent(config=config, db=db, tool_executor=executor)

    window = MainWindow(config=config, db=db, agent=agent)
    executor.confirm_callback = window.request_tool_confirmation
    window.show()

    exit_code = app.exec()
    db.close()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
