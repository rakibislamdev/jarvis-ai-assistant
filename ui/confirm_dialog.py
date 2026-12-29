"""Dark futuristic confirmation dialog for sensitive/destructive tool actions."""

from __future__ import annotations

import json
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class ConfirmActionDialog(QDialog):
    """Modal safety gate asking user approval before sensitive tool execution."""

    def __init__(
        self,
        tool_name: str,
        prompt: str,
        arguments: dict[str, Any],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Jarvis Safety Confirmation")
        self.setModal(True)
        self.setMinimumWidth(440)
        self.setStyleSheet("QDialog { background-color: #070C17; }")

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(12)

        badge = QLabel("⚠  CONFIRMATION REQUIRED")
        badge.setStyleSheet(
            "color: #FFB347; font-size: 12px; font-weight: 700; letter-spacing: 2px;"
        )
        root.addWidget(badge)

        msg = QLabel(prompt)
        msg.setWordWrap(True)
        msg.setStyleSheet("color: #E8F1FF; font-size: 14px; font-weight: 600;")
        root.addWidget(msg)

        details_card = QFrame()
        details_card.setObjectName("GlassCard")
        d_layout = QVBoxLayout(details_card)
        d_layout.setContentsMargins(12, 10, 12, 10)
        d_layout.setSpacing(4)

        tool_lbl = QLabel(f"Tool: {tool_name}")
        tool_lbl.setStyleSheet("color: #00E5FF; font-size: 12px; font-weight: 700;")
        d_layout.addWidget(tool_lbl)

        args_lbl = QLabel(json.dumps(arguments, indent=2, ensure_ascii=False))
        args_lbl.setWordWrap(True)
        args_lbl.setStyleSheet(
            "color: #9BB3D6; font-family: Consolas, monospace; font-size: 11px;"
        )
        d_layout.addWidget(args_lbl)
        root.addWidget(details_card)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        deny_btn = QPushButton("Cancel / Deny")
        deny_btn.setObjectName("SecondaryBtn")
        deny_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        deny_btn.clicked.connect(self.reject)
        btn_row.addWidget(deny_btn)

        allow_btn = QPushButton("Approve & Execute")
        allow_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        allow_btn.setStyleSheet(
            "QPushButton { background-color: #FFB347; color: #08101E; border: none; "
            "border-radius: 10px; font-weight: 700; padding: 8px 16px; }"
            "QPushButton:hover { background-color: #FFC670; }"
        )
        allow_btn.clicked.connect(self.accept)
        btn_row.addWidget(allow_btn)

        root.addLayout(btn_row)
