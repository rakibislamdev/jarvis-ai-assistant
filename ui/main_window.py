"""Frameless dark futuristic main window for Jarvis (Voice-First Dashboard + Secondary Chat)."""

from __future__ import annotations

import threading
from typing import Any

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core.agent import JarvisAgent
from core.config import AppConfig
from core.database import Database
from core.reminder_service import ReminderService
from core.startup import set_startup_enabled
from core.workers import ChatWorker
from ui.chat_panel import ChatPanel
from ui.confirm_dialog import ConfirmActionDialog
from ui.dashboard_widget import DashboardWidget
from ui.orb_widget import OrbState, OrbWidget
from ui.settings_dialog import SettingsDialog
from ui.tray import JarvisTrayIcon, create_jarvis_icon
from voice.audio_capture import AudioRecorder
from voice.stt import STTWorker, WhisperSTT
from voice.tts import TTSEngine
from voice.wake_word import WakeWordListener


class MainWindow(QMainWindow):
    """Dark futuristic frameless HUD hosting the Voice-First Dashboard and Secondary Chat."""

    _confirm_requested = Signal(str, str, object, object, object)

    def __init__(self, config: AppConfig, db: Database, agent: JarvisAgent) -> None:
        super().__init__()
        self.config = config
        self.db = db
        self.agent = agent

        self._drag_pos: QPoint | None = None
        self._active_conversation_id: int | None = None
        self._chat_worker: ChatWorker | None = None
        self._stt_worker: STTWorker | None = None
        self._wake_listener: WakeWordListener | None = None
        self._last_turn_was_voice = False
        self._force_quit = False
        self._tray_notified = False

        self._confirm_requested.connect(self._show_confirm_dialog_on_ui_thread)

        # Voice subsystems
        self.recorder = AudioRecorder(self)
        self.stt = WhisperSTT(model_size=self.config.stt_model)
        self.tts = TTSEngine(rate=self.config.tts_rate, voice_id=self.config.tts_voice, parent=self)

        self.setWindowTitle("J.A.R.V.I.S.")
        self.setWindowIcon(create_jarvis_icon())
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.resize(1180, 740)
        self.setMinimumSize(940, 620)

        self._build_ui()
        self._bind_shortcuts()
        self._wire_voice_signals()
        self._setup_tray()
        self._refresh_provider_badge()
        self._load_conversations()
        self._switch_page(0)  # Dashboard is primary!

        self.reminder_service = ReminderService(self.db, interval_ms=10_000, parent=self)
        self.reminder_service.reminder_due.connect(self._on_reminder_due)
        self.reminder_service.start()

        if self.config.wake_word_enabled:
            self._start_wake_word()
        else:
            self.dashboard.set_wake_status("Wake word paused — press Ctrl+M to speak", active=False)

    @property
    def orb(self) -> OrbWidget:
        """Primary glowing orb on the Dashboard."""
        return self.dashboard.orb

    @property
    def stats_widget(self):  # noqa: ANN201
        return self.dashboard.stats_widget

    def _build_ui(self) -> None:
        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(8, 8, 8, 8)

        root_frame = QFrame()
        root_frame.setObjectName("RootFrame")
        root_layout = QVBoxLayout(root_frame)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ── Custom Frameless Title Bar ──
        title_bar = QFrame()
        title_bar.setObjectName("TitleBar")
        title_bar.setFixedHeight(48)
        title_bar.mousePressEvent = self._title_mouse_press  # type: ignore[method-assign]
        title_bar.mouseMoveEvent = self._title_mouse_move  # type: ignore[method-assign]
        title_bar.mouseDoubleClickEvent = lambda _e: self._toggle_maximize()  # type: ignore[method-assign]

        tb_layout = QHBoxLayout(title_bar)
        tb_layout.setContentsMargins(16, 0, 10, 0)
        tb_layout.setSpacing(10)

        dot = QLabel("●")
        dot.setStyleSheet("color: #00E5FF; font-size: 11px;")
        tb_layout.addWidget(dot)

        brand = QLabel("J.A.R.V.I.S.")
        brand.setObjectName("BrandLabel")
        tb_layout.addWidget(brand)

        # Primary / Secondary view switcher
        self.nav_dashboard_btn = QPushButton("⚡ DASHBOARD")
        self.nav_dashboard_btn.setObjectName("NavPill")
        self.nav_dashboard_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nav_dashboard_btn.clicked.connect(lambda: self._switch_page(0))
        tb_layout.addWidget(self.nav_dashboard_btn)

        self.nav_chat_btn = QPushButton("💬 CHAT")
        self.nav_chat_btn.setObjectName("NavPill")
        self.nav_chat_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nav_chat_btn.clicked.connect(lambda: self._switch_page(1))
        tb_layout.addWidget(self.nav_chat_btn)

        tb_layout.addStretch()

        self.top_tts_btn = QPushButton("🔊 Voice: ON")
        self.top_tts_btn.setObjectName("NavPill")
        self.top_tts_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.top_tts_btn.setToolTip("Toggle Jarvis spoken voice replies")
        self.top_tts_btn.clicked.connect(self._toggle_tts_btn)
        tb_layout.addWidget(self.top_tts_btn)

        self.top_wake_btn = QPushButton('🎙 "Hey Jarvis": ON')
        self.top_wake_btn.setObjectName("NavPill")
        self.top_wake_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.top_wake_btn.setToolTip('Toggle hands-free "Hey Jarvis" wake word')
        self.top_wake_btn.clicked.connect(self._toggle_wake_word_btn)
        tb_layout.addWidget(self.top_wake_btn)

        settings_btn = QPushButton("⚙")
        settings_btn.setObjectName("TitleBtn")
        settings_btn.setToolTip("Settings (Ctrl+,)")
        settings_btn.clicked.connect(self._open_settings)
        tb_layout.addWidget(settings_btn)

        min_btn = QPushButton("—")
        min_btn.setObjectName("TitleBtn")
        min_btn.setToolTip("Minimize")
        min_btn.clicked.connect(self.showMinimized)
        tb_layout.addWidget(min_btn)

        max_btn = QPushButton("▢")
        max_btn.setObjectName("TitleBtn")
        max_btn.setToolTip("Maximize / Restore")
        max_btn.clicked.connect(self._toggle_maximize)
        tb_layout.addWidget(max_btn)

        close_btn = QPushButton("✕")
        close_btn.setObjectName("CloseBtn")
        close_btn.setToolTip("Hide to System Tray")
        close_btn.clicked.connect(self.close)
        tb_layout.addWidget(close_btn)

        root_layout.addWidget(title_bar)

        # ── Stacked Views: Page 0 = Voice Dashboard (Primary), Page 1 = Full Chat (Secondary) ──
        self.pages = QStackedWidget()

        # Page 0: Dashboard
        self.dashboard = DashboardWidget(db=self.db, user_name=self.config.user_name)
        self.dashboard.voice_command_triggered.connect(self._on_orb_clicked)
        self.dashboard.quick_command.connect(self._on_user_message)
        self.dashboard.open_chat_requested.connect(lambda: self._switch_page(1))
        self.pages.addWidget(self.dashboard)

        # Page 1: Secondary Full Chat + Sessions Sidebar
        chat_page = QWidget()
        chat_layout = QHBoxLayout(chat_page)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        chat_layout.setSpacing(0)

        sessions_rail = QFrame()
        sessions_rail.setObjectName("LeftRail")
        sessions_rail.setFixedWidth(250)
        rail_layout = QVBoxLayout(sessions_rail)
        rail_layout.setContentsMargins(14, 14, 14, 14)
        rail_layout.setSpacing(10)

        conv_hdr = QHBoxLayout()
        conv_title = QLabel("SESSIONS")
        conv_title.setObjectName("SectionTitle")
        conv_hdr.addWidget(conv_title)
        conv_hdr.addStretch()

        new_chat_btn = QPushButton("+ New")
        new_chat_btn.setObjectName("SecondaryBtn")
        new_chat_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        new_chat_btn.setStyleSheet("padding: 3px 10px; font-size: 11px;")
        new_chat_btn.clicked.connect(self._start_new_conversation)
        conv_hdr.addWidget(new_chat_btn)
        rail_layout.addLayout(conv_hdr)

        self.conv_list = QListWidget()
        self.conv_list.setObjectName("ConversationList")
        self.conv_list.itemClicked.connect(self._on_conversation_selected)
        rail_layout.addWidget(self.conv_list, 1)

        del_conv_btn = QPushButton("Delete Session")
        del_conv_btn.setObjectName("SecondaryBtn")
        del_conv_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        del_conv_btn.setStyleSheet(
            "QPushButton { font-size: 11px; padding: 5px; color: #8AA4CC; border-color: rgba(255,83,112,0.22); }"
            "QPushButton:hover { color: #FF8DA1; border-color: rgba(255,83,112,0.55); background: rgba(255,83,112,0.12); }"
        )
        del_conv_btn.clicked.connect(self._delete_current_conversation)
        rail_layout.addWidget(del_conv_btn)

        chat_layout.addWidget(sessions_rail)

        self.chat_panel = ChatPanel()
        self.chat_panel.send_message.connect(self._on_user_message)
        self.chat_panel.mic_toggled.connect(self._toggle_push_to_talk)
        chat_layout.addWidget(self.chat_panel, 1)

        self.pages.addWidget(chat_page)
        root_layout.addWidget(self.pages, 1)

        container_layout.addWidget(root_frame)
        self.setCentralWidget(container)
        self._update_wake_button_style()
        self._update_tts_button_style()

    def _switch_page(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        for idx, btn in enumerate((self.nav_dashboard_btn, self.nav_chat_btn)):
            btn.setProperty("active", "true" if idx == index else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        if index == 0:
            self.dashboard.refresh_agenda()

    def _bind_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+N"), self, self._start_new_conversation)
        QShortcut(QKeySequence("Ctrl+,"), self, self._open_settings)
        QShortcut(QKeySequence("Ctrl+M"), self, self._toggle_push_to_talk)
        QShortcut(QKeySequence("Ctrl+1"), self, lambda: self._switch_page(0))
        QShortcut(QKeySequence("Ctrl+2"), self, lambda: self._switch_page(1))

    def _wire_voice_signals(self) -> None:
        self.recorder.audio_level.connect(self.orb.set_audio_level)
        self.recorder.auto_stopped.connect(self._on_audio_captured)
        self.recorder.error_occurred.connect(self._on_voice_error)
        self.tts.speaking_started.connect(self._on_tts_started)
        self.tts.speaking_finished.connect(self._on_tts_finished)
        self.tts.error_occurred.connect(self._on_voice_error)

    def _setup_tray(self) -> None:
        self.tray: JarvisTrayIcon | None = None
        if JarvisTrayIcon.isSystemTrayAvailable():
            self.tray = JarvisTrayIcon(wake_word_enabled=self.config.wake_word_enabled, parent=self)
            self.tray.toggle_window_requested.connect(self._toggle_visibility)
            self.tray.ptt_requested.connect(self._summon_and_listen)
            self.tray.wake_word_toggled.connect(self._on_tray_wake_word_toggled)
            self.tray.settings_requested.connect(self._open_settings)
            self.tray.quit_requested.connect(self.quit_application)
            self.tray.show()

    # ── Window Dragging & Maximize ──

    def _title_mouse_press(self, event) -> None:  # noqa: ANN001
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def _title_mouse_move(self, event) -> None:  # noqa: ANN001
        if self._drag_pos is not None and event.buttons() == Qt.MouseButton.LeftButton:
            if self.isMaximized():
                self.showNormal()
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def _toggle_maximize(self) -> None:
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    # ── Conversations ──

    def _load_conversations(self) -> None:
        self.conv_list.clear()
        convs = self.db.list_conversations()
        for c in convs:
            item = QListWidgetItem(c["title"])
            item.setData(Qt.ItemDataRole.UserRole, c["id"])
            self.conv_list.addItem(item)

        if convs:
            self.conv_list.setCurrentRow(0)
            self._select_conversation(convs[0]["id"], convs[0]["title"])
        else:
            self._start_new_conversation()

    def _start_new_conversation(self) -> None:
        conv_id = self.db.create_conversation("New Session")
        item = QListWidgetItem("New Session")
        item.setData(Qt.ItemDataRole.UserRole, conv_id)
        self.conv_list.insertItem(0, item)
        self.conv_list.setCurrentItem(item)
        self._active_conversation_id = conv_id
        self.chat_panel.session_title.setText("New Session")
        self.chat_panel.show_welcome(self.config.user_name)

    def _on_conversation_selected(self, item: QListWidgetItem) -> None:
        conv_id = int(item.data(Qt.ItemDataRole.UserRole))
        self._select_conversation(conv_id, item.text())

    def _select_conversation(self, conv_id: int, title: str) -> None:
        self._active_conversation_id = conv_id
        self.chat_panel.session_title.setText(title)
        messages = self.db.get_messages(conv_id)
        if not messages:
            self.chat_panel.show_welcome(self.config.user_name)
            return

        self.chat_panel.clear_messages()
        for m in messages:
            if m["role"] in ("user", "assistant"):
                ts = m["created_at"][11:16] if len(m["created_at"]) >= 16 else ""
                self.chat_panel.add_message(m["role"], m["content"], timestamp=ts)

    def _delete_current_conversation(self) -> None:
        if self._active_conversation_id is None:
            return
        reply = QMessageBox.question(
            self,
            "Delete Session",
            "Delete this conversation from local history?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_conversation(self._active_conversation_id)
            self._active_conversation_id = None
            self._load_conversations()

    # ── Chat & Command Execution (Non-Blocking QThread) ──

    def _on_user_message(self, text: str) -> None:
        if self._active_conversation_id is None:
            self._start_new_conversation()
        assert self._active_conversation_id is not None

        self.dashboard.set_heard_text(text)
        self.dashboard.set_reply_text("Thinking...")
        self.chat_panel.add_message("user", text)
        self.chat_panel.start_assistant_stream()
        self.chat_panel.set_busy(True)
        self.orb.set_state(OrbState.THINKING)

        conv_id = self._active_conversation_id

        def _run(on_token, on_tool_status) -> str:  # noqa: ANN001
            return self.agent.respond(
                conversation_id=conv_id,
                user_text=text,
                on_token=on_token,
                on_tool_status=on_tool_status,
            )

        self._chat_worker = ChatWorker(_run, self)
        self._chat_worker.token_received.connect(self._on_stream_token)
        self._chat_worker.tool_status.connect(self._on_tool_status)
        self._chat_worker.finished_reply.connect(self._on_reply_finished)
        self._chat_worker.error_occurred.connect(self._on_reply_error)
        self._chat_worker.start()

    def _on_stream_token(self, token: str) -> None:
        self.chat_panel.append_stream_token(token)

    def _on_tool_status(self, status: str) -> None:
        self.chat_panel.set_tool_status(status)
        if status:
            self.dashboard.set_reply_text(f"⚙ {status}")

    def _on_reply_finished(self, reply: str) -> None:
        self.chat_panel.finish_assistant_stream(reply)
        self.chat_panel.set_busy(False)
        self.dashboard.set_reply_text(reply)
        self.dashboard.refresh_agenda()
        self._sync_active_conversation_title()

        should_speak = self.config.tts_enabled or self._last_turn_was_voice
        self._last_turn_was_voice = False
        if should_speak and reply:
            self.tts.speak(reply)
        else:
            self.orb.set_state(OrbState.IDLE)
            if self._wake_listener is not None:
                self._wake_listener.resume()

    def _on_reply_error(self, error_text: str) -> None:
        first_line = error_text.strip().splitlines()[0] if error_text.strip() else "Unknown error"
        msg = (
            f"**Error:** {first_line}\n\n"
            "Tip: Open **Settings (⚙)** to check your `.env` Gemini API key or switch to **Ollama**."
        )
        self.chat_panel.finish_assistant_stream(msg)
        self.dashboard.set_reply_text(f"Error: {first_line}")
        self.chat_panel.set_busy(False)
        self.orb.set_state(OrbState.IDLE)
        if self._wake_listener is not None:
            self._wake_listener.resume()

    def _sync_active_conversation_title(self) -> None:
        if self._active_conversation_id is None:
            return
        convs = self.db.list_conversations()
        for c in convs:
            if c["id"] == self._active_conversation_id:
                self.chat_panel.session_title.setText(c["title"])
                item = self.conv_list.currentItem()
                if item and item.data(Qt.ItemDataRole.UserRole) == c["id"]:
                    item.setText(c["title"])
                break

    # ── Settings & Controls ──

    def _open_settings(self) -> None:
        dlg = SettingsDialog(self.config, self)
        if dlg.exec():
            self.agent.reload_provider()
            self.stt.set_model_size(self.config.stt_model)
            self.tts.set_rate(self.config.tts_rate)
            self.tts.set_voice(self.config.tts_voice)
            self.dashboard.clock_card.set_user_name(self.config.user_name)
            self._update_tts_button_style()
            self._apply_wake_word_setting(self.config.wake_word_enabled)
            set_startup_enabled(self.config.start_with_windows)
            self._refresh_provider_badge()

    def _refresh_provider_badge(self) -> None:
        model = (
            self.config.gemini_model
            if self.config.llm_provider == "gemini"
            else self.config.ollama_model
        )
        self.chat_panel.set_provider_badge(self.config.llm_provider, model)

    def _on_orb_clicked(self) -> None:
        if self.tts.is_speaking:
            self.tts.stop()
            self.orb.set_state(OrbState.IDLE)
            if self._wake_listener is not None:
                self._wake_listener.resume()
            return
        self._toggle_push_to_talk(auto_stop=True)

    def _toggle_push_to_talk(self, auto_stop: bool = True) -> None:
        if self._chat_worker and self._chat_worker.isRunning():
            return
        if self.recorder.is_recording:
            audio = self.recorder.stop()
            self.chat_panel.set_recording(False)
            self.dashboard.set_recording(False)
            self._on_audio_captured(audio)
        else:
            if self.tts.is_speaking:
                self.tts.stop()
            if self._wake_listener is not None:
                self._wake_listener.pause(wait_release=True)
            if self.recorder.start(auto_stop=auto_stop):
                self.chat_panel.set_recording(True)
                self.dashboard.set_recording(True)
                self.orb.set_state(OrbState.LISTENING)
                self.chat_panel.set_tool_status("Listening...")
            elif self._wake_listener is not None:
                self._wake_listener.resume()

    def _on_audio_captured(self, audio: object) -> None:
        import numpy as np

        self.chat_panel.set_recording(False)
        self.dashboard.set_recording(False)
        if not isinstance(audio, np.ndarray) or audio.size < 1600:
            self.chat_panel.set_tool_status("")
            self.orb.set_state(OrbState.IDLE)
            self.dashboard.heard_lbl.setText("Didn't catch that — try speaking again.")
            if self._wake_listener is not None:
                self._wake_listener.resume()
            return

        self.orb.set_state(OrbState.THINKING)
        self.chat_panel.set_busy(True)
        self.chat_panel.set_tool_status("Transcribing speech...")
        self.dashboard.heard_lbl.setText("Transcribing your voice...")

        self._stt_worker = STTWorker(
            self.stt,
            audio,
            language=self.config.language_mode,
            parent=self,
        )
        self._stt_worker.transcription_ready.connect(self._on_transcription_ready)
        self._stt_worker.error_occurred.connect(self._on_voice_error)
        self._stt_worker.start()

    def _on_transcription_ready(self, text: str) -> None:
        self.chat_panel.set_tool_status("")
        cleaned = text.strip()
        if not cleaned:
            self.chat_panel.set_busy(False)
            self.orb.set_state(OrbState.IDLE)
            self.dashboard.heard_lbl.setText("No speech detected.")
            if self._wake_listener is not None:
                self._wake_listener.resume()
            return
        self._last_turn_was_voice = True
        self._on_user_message(cleaned)

    def _on_tts_started(self) -> None:
        if self._wake_listener is not None:
            self._wake_listener.pause(wait_release=False)
        self.orb.set_state(OrbState.SPEAKING)

    def _on_tts_finished(self) -> None:
        if not self.recorder.is_recording and not (self._chat_worker and self._chat_worker.isRunning()):
            self.orb.set_state(OrbState.IDLE)
            if self._wake_listener is not None:
                self._wake_listener.resume()

    def _on_voice_error(self, err: str) -> None:
        self.chat_panel.set_recording(False)
        self.dashboard.set_recording(False)
        self.chat_panel.set_busy(False)
        self.orb.set_state(OrbState.IDLE)
        self.dashboard.set_reply_text(f"Voice Notice: {err}")
        if self._wake_listener is not None:
            self._wake_listener.resume()
        self.chat_panel.add_message("assistant", f"**Voice Notice:** {err}")

    # ── Wake Word, Tray & Window Lifecycle ──

    def _update_tts_button_style(self) -> None:
        on = self.config.tts_enabled
        self.top_tts_btn.setText("🔊 Voice: ON" if on else "🔇 Voice: OFF")
        self.top_tts_btn.setProperty("active", "true" if on else "false")
        self.top_tts_btn.style().unpolish(self.top_tts_btn)
        self.top_tts_btn.style().polish(self.top_tts_btn)

    def _toggle_tts_btn(self) -> None:
        self.config.tts_enabled = not self.config.tts_enabled
        if not self.config.tts_enabled and self.tts.is_speaking:
            self.tts.stop()
        self._update_tts_button_style()
        self.config.save()

    def _update_wake_button_style(self) -> None:
        on = self.config.wake_word_enabled
        self.top_wake_btn.setText('🎙 "Hey Jarvis": ON' if on else '🎙 "Hey Jarvis": OFF')
        self.top_wake_btn.setProperty("active", "true" if on else "false")
        self.top_wake_btn.style().unpolish(self.top_wake_btn)
        self.top_wake_btn.style().polish(self.top_wake_btn)

    def _toggle_wake_word_btn(self) -> None:
        self._apply_wake_word_setting(not self.config.wake_word_enabled)
        self.config.save()

    def _start_wake_word(self) -> None:
        if self._wake_listener is not None and self._wake_listener.isRunning():
            self._wake_listener.set_threshold(self.config.wake_word_threshold)
            return
        self._wake_listener = WakeWordListener(threshold=self.config.wake_word_threshold, parent=self)
        self._wake_listener.wake_word_detected.connect(self._on_wake_word_detected)
        self._wake_listener.status_changed.connect(self._on_wake_status_changed)
        self._wake_listener.error_occurred.connect(self._on_voice_error)
        self._wake_listener.start()
        self._update_wake_button_style()

    def _stop_wake_word(self) -> None:
        if self._wake_listener is not None:
            self._wake_listener.stop_listener()
            self._wake_listener.wait(2000)
            self._wake_listener = None
        self.dashboard.set_wake_status("Wake word off — press Ctrl+M to speak", active=False)
        self._update_wake_button_style()

    def _on_wake_status_changed(self, status: str) -> None:
        if status:
            self.dashboard.set_wake_status(status, active=True)

    def _apply_wake_word_setting(self, enabled: bool) -> None:
        self.config.wake_word_enabled = enabled
        self._update_wake_button_style()
        if self.tray is not None:
            self.tray.set_wake_word_checked(enabled)
        if enabled:
            self._start_wake_word()
        else:
            self._stop_wake_word()

    def _on_tray_wake_word_toggled(self, enabled: bool) -> None:
        self._apply_wake_word_setting(enabled)
        self.config.save()

    def _on_wake_word_detected(self, _score: float) -> None:
        self._summon_and_listen()

    def _summon_and_listen(self) -> None:
        # Play a crisp audio chime so the user knows Jarvis heard "Hey Jarvis"
        try:
            import winsound

            threading.Thread(target=winsound.Beep, args=(880, 90), daemon=True).start()
        except Exception:  # noqa: BLE001
            pass
        # Pop up onto the desktop, switch to the Voice Dashboard, and start auto-stop listening!
        self._switch_page(0)
        self.showNormal()
        self.raise_()
        self.activateWindow()
        if not self.recorder.is_recording:
            self._toggle_push_to_talk(auto_stop=True)

    def _toggle_visibility(self) -> None:
        if self.isVisible() and not self.isMinimized():
            self.hide()
        else:
            self.showNormal()
            self.raise_()
            self.activateWindow()

    def quit_application(self) -> None:
        self._force_quit = True
        self._stop_wake_word()
        self.reminder_service.stop()
        self.tts.shutdown()
        if self.tray is not None:
            self.tray.hide()
        self.close()

    def closeEvent(self, event) -> None:  # noqa: ANN001
        if not self._force_quit and self.config.minimize_to_tray and self.tray is not None and self.tray.isVisible():
            event.ignore()
            self.hide()
            if not self._tray_notified:
                self._tray_notified = True
                self.tray.notify(
                    "Jarvis is running in background",
                    'Say "Hey Jarvis" anytime or click the tray icon to open.',
                )
            return
        self._stop_wake_word()
        self.reminder_service.stop()
        self.tts.shutdown()
        super().closeEvent(event)

    # ── Thread-Safe Tool Confirmation & Reminders ──

    def request_tool_confirmation(
        self, tool_name: str, prompt: str, arguments: dict[str, Any]
    ) -> bool:
        """Called from ToolExecutor (often on a background thread) to prompt user on UI thread."""
        if threading.current_thread() is threading.main_thread():
            dlg = ConfirmActionDialog(tool_name, prompt, arguments, self)
            return bool(dlg.exec())

        done = threading.Event()
        result_box: list[bool] = [False]
        self._confirm_requested.emit(tool_name, prompt, arguments, done, result_box)
        done.wait()
        return result_box[0]

    def _show_confirm_dialog_on_ui_thread(
        self,
        tool_name: str,
        prompt: str,
        arguments: dict[str, Any],
        done: threading.Event,
        result_box: list[bool],
    ) -> None:
        try:
            dlg = ConfirmActionDialog(tool_name, prompt, arguments, self)
            result_box[0] = bool(dlg.exec())
        finally:
            done.set()

    def _on_reminder_due(self, reminder: dict[str, Any]) -> None:
        msg = reminder.get("message", "Reminder!")
        self.chat_panel.add_message("assistant", f"⏰ **Reminder Due:** {msg}")
        self.dashboard.set_reply_text(f"⏰ Reminder Due: {msg}")
        self.dashboard.refresh_agenda()
        if self.tray is not None:
            self.tray.notify("Jarvis Reminder", msg)
        if self.config.tts_enabled:
            self.tts.speak(f"Reminder: {msg}")
