"""Windows System Tray icon and quick menu for Jarvis."""

from __future__ import annotations

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPen, QPixmap, QRadialGradient
from PySide6.QtWidgets import QMenu, QSystemTrayIcon, QWidget


def create_jarvis_icon(size: int = 64) -> QIcon:
    """Render a crisp futuristic glowing cyan Arc-Reactor icon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    cx = cy = size / 2.0
    # Dark circular backdrop
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#070D1A"))
    painter.drawEllipse(QPointF(cx, cy), size * 0.46, size * 0.46)

    # Outer cyan ring
    painter.setPen(QPen(QColor("#00E5FF"), size * 0.06))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawEllipse(QPointF(cx, cy), size * 0.40, size * 0.40)

    # Glowing core
    grad = QRadialGradient(QPointF(cx, cy), size * 0.28)
    grad.setColorAt(0.0, QColor("#FFFFFF"))
    grad.setColorAt(0.45, QColor("#00E5FF"))
    grad.setColorAt(1.0, QColor(41, 121, 255, 60))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(grad)
    painter.drawEllipse(QPointF(cx, cy), size * 0.25, size * 0.25)

    painter.end()
    return QIcon(pixmap)


class JarvisTrayIcon(QSystemTrayIcon):
    """System tray controller with Show/Hide, Wake Word toggle, Settings, and Quit."""

    toggle_window_requested = Signal()
    ptt_requested = Signal()
    wake_word_toggled = Signal(bool)
    settings_requested = Signal()
    quit_requested = Signal()

    def __init__(self, wake_word_enabled: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(create_jarvis_icon(), parent)
        self.setToolTip("J.A.R.V.I.S. — Personal AI Assistant")

        menu = QMenu()
        menu.setStyleSheet(
            "QMenu { background-color: #0B1222; color: #E8F1FF; border: 1px solid #00E5FF; padding: 4px; }"
            "QMenu::item { padding: 6px 18px; border-radius: 5px; }"
            "QMenu::item:selected { background-color: rgba(0, 229, 255, 0.22); color: #FFFFFF; }"
        )

        show_act = QAction("Show / Hide Jarvis", menu)
        show_act.triggered.connect(self.toggle_window_requested.emit)
        menu.addAction(show_act)

        ptt_act = QAction("Push-to-Talk Voice", menu)
        ptt_act.triggered.connect(self.ptt_requested.emit)
        menu.addAction(ptt_act)

        self.wake_action = QAction('Wake Word ("Hey Jarvis")', menu)
        self.wake_action.setCheckable(True)
        self.wake_action.setChecked(wake_word_enabled)
        self.wake_action.toggled.connect(self.wake_word_toggled.emit)
        menu.addAction(self.wake_action)

        settings_act = QAction("Settings...", menu)
        settings_act.triggered.connect(self.settings_requested.emit)
        menu.addAction(settings_act)

        menu.addSeparator()

        quit_act = QAction("Quit Jarvis", menu)
        quit_act.triggered.connect(self.quit_requested.emit)
        menu.addAction(quit_act)

        self._menu = menu
        self.setContextMenu(menu)
        self.activated.connect(self._on_activated)

    def set_wake_word_checked(self, enabled: bool) -> None:
        self.wake_action.blockSignals(True)
        self.wake_action.setChecked(enabled)
        self.wake_action.blockSignals(False)

    def notify(self, title: str, message: str) -> None:
        if self.isVisible():
            self.showMessage(title, message, self.icon(), 4500)

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.toggle_window_requested.emit()
