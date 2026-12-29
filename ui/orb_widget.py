"""Animated futuristic glowing Arc-Reactor Orb widget with 4 clear states."""

from __future__ import annotations

import math
from enum import Enum

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget


class OrbState(str, Enum):
    IDLE = "idle"
    LISTENING = "listening"
    THINKING = "thinking"
    SPEAKING = "speaking"


_STATE_STYLE: dict[OrbState, dict] = {
    OrbState.IDLE: {
        "label": "STANDBY",
        "primary": QColor("#00E5FF"),
        "secondary": QColor("#2979FF"),
        "speed": 1.0,
    },
    OrbState.LISTENING: {
        "label": "LISTENING",
        "primary": QColor("#00F5A0"),
        "secondary": QColor("#00E5FF"),
        "speed": 2.2,
    },
    OrbState.THINKING: {
        "label": "THINKING",
        "primary": QColor("#A78BFA"),
        "secondary": QColor("#00E5FF"),
        "speed": 3.4,
    },
    OrbState.SPEAKING: {
        "label": "SPEAKING",
        "primary": QColor("#00E5FF"),
        "secondary": QColor("#FFB347"),
        "speed": 2.6,
    },
}


class OrbWidget(QWidget):
    """60 FPS holographic glowing orb with reactive rings and clear visual states."""

    clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(190, 200)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._state = OrbState.IDLE
        self._phase = 0.0
        self._audio_level = 0.0
        self._target_audio_level = 0.0

        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.CoarseTimer)
        self._timer.setInterval(25)  # ~40 FPS, zero Windows PreciseTimer warning
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    @property
    def state(self) -> OrbState:
        return self._state

    def set_state(self, state: OrbState | str) -> None:
        self._state = OrbState(state) if isinstance(state, str) else state
        self.update()

    def set_audio_level(self, level: float) -> None:
        """Set normalized audio amplitude [0.0, 1.0] for reactive listening/speaking pulse."""
        self._target_audio_level = max(0.0, min(1.0, float(level)))

    def mousePressEvent(self, event) -> None:  # noqa: ANN001
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def _tick(self) -> None:
        style = _STATE_STYLE[self._state]
        self._phase = (self._phase + 0.025 * style["speed"]) % (math.tau * 100)
        # Smooth audio level interpolation
        self._audio_level += (self._target_audio_level - self._audio_level) * 0.22
        if self._state == OrbState.IDLE:
            self._target_audio_level *= 0.9
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: ANN001
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        cx = w / 2.0
        cy = (h - 24) / 2.0
        base_r = min(w, h - 28) * 0.34

        style = _STATE_STYLE[self._state]
        primary: QColor = style["primary"]
        secondary: QColor = style["secondary"]

        # Breathing & reactive scale
        breath = math.sin(self._phase * 1.1) * 0.055
        if self._state == OrbState.SPEAKING:
            energy = 0.08 * abs(math.sin(self._phase * 2.4)) + 0.14 * self._audio_level
        elif self._state == OrbState.LISTENING:
            energy = 0.05 * math.sin(self._phase * 2.0) + 0.20 * self._audio_level
        elif self._state == OrbState.THINKING:
            energy = 0.07 * math.sin(self._phase * 1.8)
        else:
            energy = breath

        core_r = base_r * (0.64 + energy)

        # 1. Outer ambient glow halo
        halo_r = base_r * (1.42 + energy * 0.8)
        halo = QRadialGradient(QPointF(cx, cy), halo_r)
        c1 = QColor(primary)
        c1.setAlpha(75 if self._state != OrbState.IDLE else 48)
        c2 = QColor(secondary)
        c2.setAlpha(28)
        c3 = QColor(0, 0, 0, 0)
        halo.setColorAt(0.0, c1)
        halo.setColorAt(0.55, c2)
        halo.setColorAt(1.0, c3)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(halo)
        painter.drawEllipse(QPointF(cx, cy), halo_r, halo_r)

        # 2. Outer HUD segmented ring (slowly rotating)
        outer_r = base_r * 1.16
        outer_rect = QRectF(cx - outer_r, cy - outer_r, outer_r * 2, outer_r * 2)
        ring_pen = QPen(QColor(primary.red(), primary.green(), primary.blue(), 110), 1.6)
        ring_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(ring_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        rot_deg = math.degrees(self._phase * 0.55)
        for idx in range(4):
            start_angle = int((rot_deg + idx * 90) * 16)
            span_angle = int(52 * 16)
            painter.drawArc(outer_rect, start_angle, span_angle)

        # 3. Counter-rotating inner orbital arcs (especially vivid when thinking/speaking)
        mid_r = base_r * (0.92 + energy * 0.35)
        mid_rect = QRectF(cx - mid_r, cy - mid_r, mid_r * 2, mid_r * 2)
        arc_alpha = 210 if self._state in (OrbState.THINKING, OrbState.SPEAKING) else 125
        mid_pen = QPen(QColor(secondary.red(), secondary.green(), secondary.blue(), arc_alpha), 2.3)
        mid_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(mid_pen)

        rev_deg = -math.degrees(self._phase * (1.5 if self._state == OrbState.THINKING else 0.85))
        for idx in range(3):
            start_angle = int((rev_deg + idx * 120) * 16)
            span_angle = int((70 if self._state == OrbState.THINKING else 45) * 16)
            painter.drawArc(mid_rect, start_angle, span_angle)

        # 4. Listening / Speaking expanding ripple ring
        if self._state in (OrbState.LISTENING, OrbState.SPEAKING):
            ripple_progress = (self._phase * 0.45) % 1.0
            rip_r = base_r * (0.72 + ripple_progress * 0.65)
            rip_alpha = int((1.0 - ripple_progress) * 160)
            rip_pen = QPen(QColor(primary.red(), primary.green(), primary.blue(), rip_alpha), 1.8)
            painter.setPen(rip_pen)
            painter.drawEllipse(QPointF(cx, cy), rip_r, rip_r)

        # 5. Glowing energy core
        core_grad = QRadialGradient(QPointF(cx - core_r * 0.22, cy - core_r * 0.25), core_r * 1.15)
        core_grad.setColorAt(0.0, QColor("#FFFFFF"))
        core_grad.setColorAt(0.32, primary)
        core_grad.setColorAt(0.78, secondary)
        edge = QColor(secondary)
        edge.setAlpha(40)
        core_grad.setColorAt(1.0, edge)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(core_grad)
        painter.drawEllipse(QPointF(cx, cy), core_r, core_r)

        # Crisp core rim
        rim_pen = QPen(QColor(255, 255, 255, 130), 1.2)
        painter.setPen(rim_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(cx, cy), core_r * 0.98, core_r * 0.98)

        # 6. State pill label below the orb
        label_rect = QRectF(cx - 56, h - 24, 112, 20)
        pill_bg = QColor(primary.red(), primary.green(), primary.blue(), 26)
        pill_border = QColor(primary.red(), primary.green(), primary.blue(), 130)
        painter.setBrush(pill_bg)
        painter.setPen(QPen(pill_border, 1.0))
        painter.drawRoundedRect(label_rect, 9, 9)

        font = QFont("Segoe UI", 8)
        font.setBold(True)
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 2.0)
        painter.setFont(font)
        painter.setPen(primary)
        painter.drawText(label_rect, Qt.AlignmentFlag.AlignCenter, style["label"])
