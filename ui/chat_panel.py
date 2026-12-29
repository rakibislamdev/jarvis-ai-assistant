"""Chat panel with Markdown message bubbles, streaming updates, quick chips, and composer."""

from __future__ import annotations

from datetime import datetime

import markdown
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


def _render_markdown(text: str) -> str:
    html = markdown.markdown(
        text,
        extensions=["fenced_code", "tables", "nl2br"],
    )
    return (
        "<style>"
        "p { margin: 0 0 6px 0; line-height: 1.45; }"
        "code { background-color: #070E1C; color: #7CEEFF; padding: 1px 5px; border-radius: 4px; font-family: Consolas, monospace; }"
        "pre { background-color: #070E1C; color: #D8ECFF; padding: 8px; border-radius: 6px; font-family: Consolas, monospace; }"
        "ul, ol { margin: 4px 0 6px 16px; }"
        "a { color: #00E5FF; }"
        "</style>"
        f"{html}"
    )


class MessageBubble(QFrame):
    """Single glassmorphic chat message bubble supporting streaming text updates."""

    def __init__(self, role: str, content: str, timestamp: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.role = role
        self._raw_text = content

        outer = QHBoxLayout(self)
        outer.setContentsMargins(6, 4, 6, 4)

        card = QFrame()
        card.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        card.setMaximumWidth(640)

        if role == "user":
            card.setStyleSheet(
                "QFrame { background-color: rgba(0, 229, 255, 0.14); "
                "border: 1px solid rgba(0, 229, 255, 0.34); border-radius: 14px; }"
            )
            outer.addStretch()
            outer.addWidget(card)
        else:
            card.setStyleSheet(
                "QFrame { background-color: #0E182D; "
                "border: 1px solid rgba(138, 164, 204, 0.18); "
                "border-left: 3px solid #00E5FF; border-radius: 14px; }"
            )
            outer.addWidget(card)
            outer.addStretch()

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 10, 14, 10)
        card_layout.setSpacing(5)

        # Header row (sender + time + copy button for assistant)
        meta = QHBoxLayout()
        meta.setContentsMargins(0, 0, 0, 0)
        sender = QLabel("YOU" if role == "user" else "JARVIS")
        sender.setStyleSheet(
            f"color: {'#7CEEFF' if role == 'user' else '#00E5FF'}; "
            "font-size: 10px; font-weight: 700; letter-spacing: 1.5px; border: none; background: transparent;"
        )
        meta.addWidget(sender)

        ts_label = QLabel(timestamp or datetime.now().strftime("%I:%M %p"))
        ts_label.setStyleSheet(
            "color: #5D7599; font-size: 10px; border: none; background: transparent;"
        )
        meta.addWidget(ts_label)
        meta.addStretch()

        if role != "user":
            copy_btn = QPushButton("Copy")
            copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            copy_btn.setStyleSheet(
                "QPushButton { background: transparent; border: none; color: #6B84AD; font-size: 10px; padding: 1px 6px; }"
                "QPushButton:hover { color: #00E5FF; }"
            )
            copy_btn.clicked.connect(self._copy_text)
            self._copy_btn = copy_btn
            meta.addWidget(copy_btn)

        card_layout.addLayout(meta)

        self.body_label = QLabel()
        self.body_label.setWordWrap(True)
        self.body_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.LinksAccessibleByMouse
        )
        self.body_label.setOpenExternalLinks(True)
        self.body_label.setStyleSheet("border: none; background: transparent; color: #E8F1FF; font-size: 13px;")
        card_layout.addWidget(self.body_label)

        self.set_text(content)

    def set_text(self, text: str) -> None:
        self._raw_text = text
        if self.role == "user":
            self.body_label.setTextFormat(Qt.TextFormat.PlainText)
            self.body_label.setText(text)
        else:
            self.body_label.setTextFormat(Qt.TextFormat.RichText)
            self.body_label.setText(_render_markdown(text) if text else "<span style='color:#6B84AD'>...</span>")

    def append_token(self, token: str) -> None:
        self.set_text(self._raw_text + token)

    def _copy_text(self) -> None:
        QGuiApplication.clipboard().setText(self._raw_text)
        if hasattr(self, "_copy_btn"):
            self._copy_btn.setText("Copied!")
            QTimer.singleShot(1400, lambda: self._copy_btn.setText("Copy"))


class ChatPanel(QWidget):
    """Main conversation workspace with streaming bubbles, quick chips, and input bar."""

    send_message = Signal(str)
    mic_toggled = Signal()

    QUICK_CHIPS = [
        ("⚡ System Status", "Check my CPU, RAM, and battery status."),
        ("🇧🇩 Banglish Hello", "Kemon acho Jarvis? Aajker kaj gulo shuru kori."),
        ("📝 Quick Note", "Show my saved notes or help me take a new note."),
        ("⏰ Set Reminder", "Remind me in 15 minutes to take a short break."),
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._streaming_bubble: MessageBubble | None = None

        self._scroll_timer = QTimer(self)
        self._scroll_timer.setSingleShot(True)
        self._scroll_timer.setTimerType(Qt.TimerType.CoarseTimer)
        self._scroll_timer.setInterval(25)
        self._scroll_timer.timeout.connect(
            lambda: self.scroll_area.verticalScrollBar().setValue(
                self.scroll_area.verticalScrollBar().maximum()
            )
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 14)
        root.setSpacing(10)

        # Top session bar
        top_bar = QHBoxLayout()
        self.session_title = QLabel("New Session")
        self.session_title.setStyleSheet("font-size: 15px; font-weight: 700; color: #E8F1FF;")
        top_bar.addWidget(self.session_title)
        top_bar.addStretch()

        self.tool_pill = QLabel("")
        self.tool_pill.setObjectName("ToolStatusPill")
        self.tool_pill.hide()
        top_bar.addWidget(self.tool_pill)

        self.provider_badge = QLabel("GEMINI")
        self.provider_badge.setObjectName("ProviderBadge")
        top_bar.addWidget(self.provider_badge)
        root.addLayout(top_bar)

        # Scrollable messages area
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.messages_container = QWidget()
        self.messages_container.setStyleSheet("background: transparent;")
        self.messages_layout = QVBoxLayout(self.messages_container)
        self.messages_layout.setContentsMargins(0, 6, 6, 6)
        self.messages_layout.setSpacing(8)
        self.messages_layout.addStretch()

        self.scroll_area.setWidget(self.messages_container)
        root.addWidget(self.scroll_area, 1)

        # Quick-action command chips
        chips_row = QHBoxLayout()
        chips_row.setSpacing(8)
        for label, prompt in self.QUICK_CHIPS:
            btn = QPushButton(label)
            btn.setObjectName("ChipBtn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _checked=False, p=prompt: self._submit_text(p))
            chips_row.addWidget(btn)
        chips_row.addStretch()
        root.addLayout(chips_row)

        # Bottom composer bar
        composer = QFrame()
        composer.setObjectName("GlassCard")
        comp_layout = QHBoxLayout(composer)
        comp_layout.setContentsMargins(10, 8, 10, 8)
        comp_layout.setSpacing(8)

        self.mic_btn = QPushButton("🎙")
        self.mic_btn.setObjectName("MicBtn")
        self.mic_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mic_btn.setToolTip("Push-to-Talk Voice (Ctrl+M)")
        self.mic_btn.clicked.connect(self.mic_toggled.emit)
        comp_layout.addWidget(self.mic_btn)

        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText("Ask Jarvis in English, বাংলা, or Banglish...")
        self.input_edit.returnPressed.connect(self._on_send_clicked)
        comp_layout.addWidget(self.input_edit, 1)

        self.send_btn = QPushButton("Send  ➤")
        self.send_btn.setObjectName("PrimaryBtn")
        self.send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.send_btn.clicked.connect(self._on_send_clicked)
        comp_layout.addWidget(self.send_btn)

        root.addWidget(composer)

    def set_provider_badge(self, provider: str, model: str) -> None:
        self.provider_badge.setText(f"{provider.upper()} · {model}")

    def set_tool_status(self, status: str) -> None:
        if status:
            self.tool_pill.setText(f"⚙ {status}")
            self.tool_pill.show()
        else:
            self.tool_pill.hide()

    def set_recording(self, recording: bool) -> None:
        self.mic_btn.setProperty("recording", "true" if recording else "false")
        self.mic_btn.style().unpolish(self.mic_btn)
        self.mic_btn.style().polish(self.mic_btn)
        self.mic_btn.setText("⏹" if recording else "🎙")
        self.mic_btn.setToolTip("Stop Recording (Ctrl+M)" if recording else "Push-to-Talk Voice (Ctrl+M)")

    def set_busy(self, busy: bool) -> None:
        self.input_edit.setEnabled(not busy)
        self.send_btn.setEnabled(not busy)
        if not busy:
            self.set_tool_status("")
            self.input_edit.setFocus()

    def clear_messages(self) -> None:
        self._streaming_bubble = None
        while self.messages_layout.count() > 1:
            item = self.messages_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def add_message(self, role: str, content: str, timestamp: str = "") -> MessageBubble:
        bubble = MessageBubble(role=role, content=content, timestamp=timestamp)
        self.messages_layout.insertWidget(self.messages_layout.count() - 1, bubble)
        self._scroll_to_bottom()
        return bubble

    def start_assistant_stream(self) -> MessageBubble:
        self._streaming_bubble = self.add_message("assistant", "")
        return self._streaming_bubble

    def append_stream_token(self, token: str) -> None:
        if self._streaming_bubble is None:
            self.start_assistant_stream()
        assert self._streaming_bubble is not None
        self._streaming_bubble.append_token(token)
        self._scroll_to_bottom()

    def finish_assistant_stream(self, full_text: str) -> None:
        if self._streaming_bubble is None:
            self.add_message("assistant", full_text)
        else:
            self._streaming_bubble.set_text(full_text)
        self._streaming_bubble = None
        self._scroll_to_bottom()

    def show_welcome(self, user_name: str) -> None:
        self.clear_messages()
        self.add_message(
            "assistant",
            f"Hello **{user_name}**! I'm **Jarvis**, your local Windows AI assistant.\n\n"
            "You can talk to me in **English**, **বাংলা**, or **Banglish**. "
            "Ask me anything, or configure your Gemini API key / Ollama model in **Settings (⚙)**.",
        )

    def _on_send_clicked(self) -> None:
        text = self.input_edit.text().strip()
        if not text:
            return
        self.input_edit.clear()
        self._submit_text(text)

    def _submit_text(self, text: str) -> None:
        if not self.send_btn.isEnabled():
            return
        self.send_message.emit(text)

    def _scroll_to_bottom(self) -> None:
        self._scroll_timer.start()
