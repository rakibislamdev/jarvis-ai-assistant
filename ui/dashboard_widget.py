"""Voice-first futuristic HUD Dashboard: Clock, Calendar, Telemetry, Centerpiece Orb, Reminders & Notes."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QCalendarWidget,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.database import Database
from ui.orb_widget import OrbWidget
from ui.stats_widget import SystemStatsWidget


class ClockCard(QFrame):
    """Glowing digital clock, date, and dynamic time-of-day greeting."""

    def __init__(self, user_name: str = "Rakib", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("GlassCard")
        self._user_name = user_name

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(3)

        self.greeting_lbl = QLabel("")
        self.greeting_lbl.setStyleSheet(
            "color: #00E5FF; font-size: 11px; font-weight: 700; letter-spacing: 1.5px;"
        )
        layout.addWidget(self.greeting_lbl)

        self.time_lbl = QLabel("00:00:00")
        self.time_lbl.setStyleSheet(
            "color: #FFFFFF; font-size: 28px; font-weight: 700; letter-spacing: 2px;"
        )
        layout.addWidget(self.time_lbl)

        self.date_lbl = QLabel("")
        self.date_lbl.setStyleSheet("color: #8AA4CC; font-size: 12px;")
        layout.addWidget(self.date_lbl)

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._refresh)
        self._timer.start()
        self._refresh()

    def set_user_name(self, name: str) -> None:
        self._user_name = name
        self._refresh()

    def _refresh(self) -> None:
        now = datetime.now()
        hour = now.hour
        if 5 <= hour < 12:
            greet = "GOOD MORNING"
        elif 12 <= hour < 17:
            greet = "GOOD AFTERNOON"
        elif 17 <= hour < 21:
            greet = "GOOD EVENING"
        else:
            greet = "GOOD NIGHT"

        self.greeting_lbl.setText(f"{greet}, {self._user_name.upper()}")
        self.time_lbl.setText(now.strftime("%I:%M:%S %p"))
        self.date_lbl.setText(now.strftime("%A, %B %d, %Y"))


class DashboardWidget(QWidget):
    """Primary Voice-First Sci-Fi Dashboard view."""

    voice_command_triggered = Signal()
    quick_command = Signal(str)
    open_chat_requested = Signal()

    QUICK_TILES = [
        ("💻 VS Code", "Open vscode"),
        ("🌐 Chrome", "Open chrome"),
        ("📸 Screenshot", "Take a screenshot"),
        ("🔇 Mute Audio", "Mute system volume"),
        ("⚡ System Check", "Show my CPU, RAM, and battery status"),
        ("📝 My Notes", "List my saved notes"),
    ]

    def __init__(self, db: Database, user_name: str = "Rakib", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.db = db

        root = QHBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(14)

        # ── LEFT COLUMN: Clock, Telemetry, Quick Actions ──
        left_col = QVBoxLayout()
        left_col.setSpacing(12)

        self.clock_card = ClockCard(user_name=user_name)
        left_col.addWidget(self.clock_card)

        self.stats_widget = SystemStatsWidget()
        left_col.addWidget(self.stats_widget)

        # Quick Action Tiles
        actions_card = QFrame()
        actions_card.setObjectName("GlassCard")
        act_layout = QVBoxLayout(actions_card)
        act_layout.setContentsMargins(12, 10, 12, 12)
        act_layout.setSpacing(8)

        act_title = QLabel("QUICK COMMANDS")
        act_title.setObjectName("SectionTitle")
        act_layout.addWidget(act_title)

        grid = QGridLayout()
        grid.setSpacing(7)
        for idx, (label, prompt) in enumerate(self.QUICK_TILES):
            btn = QPushButton(label)
            btn.setObjectName("QuickTileBtn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _c=False, p=prompt: self.quick_command.emit(p))
            grid.addWidget(btn, idx // 2, idx % 2)
        act_layout.addLayout(grid)
        left_col.addWidget(actions_card)
        left_col.addStretch()

        left_wrap = QWidget()
        left_wrap.setFixedWidth(285)
        left_wrap.setLayout(left_col)
        root.addWidget(left_wrap)

        # ── CENTER HERO COLUMN: Giant Orb + Live Voice Console ──
        center_col = QVBoxLayout()
        center_col.setSpacing(12)

        hero_card = QFrame()
        hero_card.setObjectName("HeroCard")
        hero_layout = QVBoxLayout(hero_card)
        hero_layout.setContentsMargins(18, 16, 18, 16)
        hero_layout.setSpacing(10)

        self.wake_hint = QLabel('● SAY "HEY JARVIS" OR PRESS CTRL+M TO SPEAK')
        self.wake_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.wake_hint.setStyleSheet(
            "color: #00F5A0; font-size: 11px; font-weight: 700; letter-spacing: 1.5px;"
        )
        hero_layout.addWidget(self.wake_hint)

        self.orb = OrbWidget()
        self.orb.setMinimumSize(260, 270)
        self.orb.setToolTip("Click to speak (Ctrl+M) or stop voice playback")
        self.orb.clicked.connect(self.voice_command_triggered.emit)
        hero_layout.addWidget(self.orb, 1)

        # Live Voice Transcript & Latest Reply
        self.heard_lbl = QLabel("Ready for your voice command...")
        self.heard_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.heard_lbl.setWordWrap(True)
        self.heard_lbl.setStyleSheet("color: #7CEEFF; font-size: 13px; font-weight: 600;")
        hero_layout.addWidget(self.heard_lbl)

        self.reply_lbl = QLabel(
            'Try saying: "Hey Jarvis, open Chrome" or "Hey Jarvis, remind me in 10 minutes to take a break."'
        )
        self.reply_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.reply_lbl.setWordWrap(True)
        self.reply_lbl.setMaximumHeight(95)
        self.reply_lbl.setStyleSheet(
            "color: #CFE0FA; background-color: rgba(8, 14, 28, 0.75); "
            "border: 1px solid rgba(0, 229, 255, 0.16); border-radius: 10px; "
            "padding: 10px 14px; font-size: 13px;"
        )
        hero_layout.addWidget(self.reply_lbl)

        # Voice Action Row
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.speak_btn = QPushButton("🎙  Tap to Speak  (Ctrl+M)")
        self.speak_btn.setObjectName("PrimaryBtn")
        self.speak_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.speak_btn.setMinimumHeight(40)
        self.speak_btn.clicked.connect(self.voice_command_triggered.emit)
        btn_row.addWidget(self.speak_btn, 2)

        chat_btn = QPushButton("💬 Open Full Chat")
        chat_btn.setObjectName("SecondaryBtn")
        chat_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        chat_btn.setMinimumHeight(40)
        chat_btn.clicked.connect(self.open_chat_requested.emit)
        btn_row.addWidget(chat_btn, 1)

        hero_layout.addLayout(btn_row)
        center_col.addWidget(hero_card, 1)

        # Subtle inline quick-command input at bottom of dashboard
        quick_bar = QFrame()
        quick_bar.setObjectName("GlassCard")
        qb_layout = QHBoxLayout(quick_bar)
        qb_layout.setContentsMargins(10, 8, 10, 8)
        qb_layout.setSpacing(8)

        self.quick_input = QLineEdit()
        self.quick_input.setPlaceholderText("Or type a quick command here (English / বাংলা / Banglish)...")
        self.quick_input.returnPressed.connect(self._submit_quick_input)
        qb_layout.addWidget(self.quick_input, 1)

        send_quick = QPushButton("Run ➤")
        send_quick.setObjectName("SecondaryBtn")
        send_quick.setCursor(Qt.CursorShape.PointingHandCursor)
        send_quick.clicked.connect(self._submit_quick_input)
        qb_layout.addWidget(send_quick)

        center_col.addWidget(quick_bar)
        root.addLayout(center_col, 1)

        # ── RIGHT COLUMN: Futuristic Calendar + Reminders/Notes ──
        right_col = QVBoxLayout()
        right_col.setSpacing(12)

        cal_card = QFrame()
        cal_card.setObjectName("GlassCard")
        cal_layout = QVBoxLayout(cal_card)
        cal_layout.setContentsMargins(10, 10, 10, 10)
        cal_layout.setSpacing(6)

        cal_title = QLabel("CALENDAR")
        cal_title.setObjectName("SectionTitle")
        cal_layout.addWidget(cal_title)

        self.calendar = QCalendarWidget()
        self.calendar.setObjectName("HudCalendar")
        self.calendar.setGridVisible(False)
        self.calendar.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        self.calendar.setMaximumHeight(230)
        cal_layout.addWidget(self.calendar)
        right_col.addWidget(cal_card)

        # Reminders & Notes Live Card
        agenda_card = QFrame()
        agenda_card.setObjectName("GlassCard")
        ag_layout = QVBoxLayout(agenda_card)
        ag_layout.setContentsMargins(10, 10, 10, 10)
        ag_layout.setSpacing(6)

        tabs = QTabWidget()
        tabs.setUsesScrollButtons(False)
        self.reminders_list = QListWidget()
        self.reminders_list.setObjectName("ConversationList")
        self.reminders_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.reminders_list.setWordWrap(True)

        self.notes_list = QListWidget()
        self.notes_list.setObjectName("ConversationList")
        self.notes_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.notes_list.setWordWrap(True)

        tabs.addTab(self.reminders_list, "Reminders")
        tabs.addTab(self.notes_list, "Notes")
        ag_layout.addWidget(tabs)
        right_col.addWidget(agenda_card, 1)

        right_wrap = QWidget()
        right_wrap.setFixedWidth(295)
        right_wrap.setLayout(right_col)
        root.addWidget(right_wrap)

        self.refresh_agenda()

    def set_wake_status(self, text: str, active: bool = True) -> None:
        color = "#00F5A0" if active else "#8AA4CC"
        self.wake_hint.setStyleSheet(
            f"color: {color}; font-size: 11px; font-weight: 700; letter-spacing: 1.5px;"
        )
        self.wake_hint.setText(f"● {text.upper()}")

    def set_recording(self, recording: bool) -> None:
        if recording:
            self.speak_btn.setText("⏹  Listening... Tap to Stop")
            self.heard_lbl.setText("Listening to your voice...")
        else:
            self.speak_btn.setText("🎙  Tap to Speak  (Ctrl+M)")

    def set_heard_text(self, text: str) -> None:
        self.heard_lbl.setText(f'You: "{text}"')

    def set_reply_text(self, text: str) -> None:
        preview = " ".join(text.strip().split())
        if len(preview) > 260:
            preview = preview[:257] + "..."
        self.reply_lbl.setText(preview or "Done.")

    def refresh_agenda(self) -> None:
        self.reminders_list.clear()
        reminders = self.db.list_reminders(include_completed=False)
        if not reminders:
            self.reminders_list.addItem("No upcoming reminders")
        else:
            for r in reminders[:10]:
                due_short = r["remind_at"].replace("T", " ")[5:16]
                self.reminders_list.addItem(f"⏰ [{due_short}] {r['message']}")

        self.notes_list.clear()
        notes = self.db.list_notes()
        if not notes:
            self.notes_list.addItem("No saved notes yet")
        else:
            for n in notes[:10]:
                preview = n["content"].replace("\n", " ")[:32]
                self.notes_list.addItem(f"📝 {n['title']} — {preview}")

    def _submit_quick_input(self) -> None:
        text = self.quick_input.text().strip()
        if not text:
            return
        self.quick_input.clear()
        self.quick_command.emit(text)
