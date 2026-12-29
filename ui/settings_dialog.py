"""Settings modal dialog for LLM provider, voice, wake-word, and system preferences."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.config import AppConfig
from core.workers import FunctionWorker
from llm.factory import create_provider


class SettingsDialog(QDialog):
    """Dark futuristic settings screen with live LLM connection testing."""

    def __init__(self, config: AppConfig, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.config = config
        self._test_worker: FunctionWorker | None = None

        self.setWindowTitle("Jarvis Settings")
        self.setMinimumSize(520, 440)
        self.setStyleSheet("QDialog { background-color: #070C17; }")

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        header = QLabel("JARVIS CONFIGURATION")
        header.setStyleSheet("color: #00E5FF; font-size: 15px; font-weight: 700; letter-spacing: 2px;")
        root.addWidget(header)

        tabs = QTabWidget()
        tabs.addTab(self._build_llm_tab(), "LLM & Language")
        tabs.addTab(self._build_voice_tab(), "Voice & Wake Word")
        tabs.addTab(self._build_safety_tab(), "System & Safety")
        root.addWidget(tabs, 1)

        # Footer buttons
        footer = QHBoxLayout()
        self.status_lbl = QLabel("")
        self.status_lbl.setWordWrap(True)
        self.status_lbl.setStyleSheet("color: #8AA4CC; font-size: 11px;")
        footer.addWidget(self.status_lbl, 1)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("SecondaryBtn")
        cancel_btn.clicked.connect(self.reject)
        footer.addWidget(cancel_btn)

        save_btn = QPushButton("Save Settings")
        save_btn.setObjectName("PrimaryBtn")
        save_btn.clicked.connect(self._on_save)
        footer.addWidget(save_btn)

        root.addLayout(footer)

    def _build_llm_tab(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        form.setSpacing(10)

        self.provider_combo = QComboBox()
        self.provider_combo.addItems(["gemini", "ollama"])
        self.provider_combo.setCurrentText(self.config.llm_provider)
        form.addRow("Active Provider:", self.provider_combo)

        self.gemini_model_edit = QLineEdit(self.config.gemini_model)
        form.addRow("Gemini Model:", self.gemini_model_edit)

        key_status = (
            "Configured in .env ✓"
            if self.config.has_valid_gemini_key()
            else "Missing — set GEMINI_API_KEY in .env"
        )
        key_lbl = QLabel(key_status)
        key_lbl.setStyleSheet(
            f"color: {'#00F5A0' if self.config.has_valid_gemini_key() else '#FFB347'}; font-weight: 600;"
        )
        form.addRow("Gemini API Key:", key_lbl)

        self.ollama_host_edit = QLineEdit(self.config.ollama_host)
        form.addRow("Ollama Host:", self.ollama_host_edit)

        self.ollama_model_edit = QLineEdit(self.config.ollama_model)
        form.addRow("Ollama Model:", self.ollama_model_edit)

        self.user_name_edit = QLineEdit(self.config.user_name)
        form.addRow("Your Name:", self.user_name_edit)

        self.lang_combo = QComboBox()
        self.lang_combo.addItem("Auto (English / বাংলা / Banglish)", "auto")
        self.lang_combo.addItem("English", "en")
        self.lang_combo.addItem("বাংলা (Bangla)", "bn")
        self.lang_combo.addItem("Banglish", "banglish")
        idx = self.lang_combo.findData(self.config.language_mode)
        self.lang_combo.setCurrentIndex(max(0, idx))
        form.addRow("Reply Language:", self.lang_combo)

        self.test_btn = QPushButton("Test Active Provider Connection")
        self.test_btn.setObjectName("SecondaryBtn")
        self.test_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.test_btn.clicked.connect(self._on_test_connection)
        form.addRow("", self.test_btn)

        return page

    def _build_voice_tab(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        form.setSpacing(10)

        self.stt_combo = QComboBox()
        self.stt_combo.addItems(["tiny", "base", "small", "medium"])
        self.stt_combo.setCurrentText(self.config.stt_model)
        form.addRow("Whisper STT Model:", self.stt_combo)

        self.tts_check = QCheckBox("Enable spoken replies (pyttsx3)")
        self.tts_check.setChecked(self.config.tts_enabled)
        form.addRow("Text-to-Speech:", self.tts_check)

        self.tts_rate_spin = QSpinBox()
        self.tts_rate_spin.setRange(100, 300)
        self.tts_rate_spin.setValue(self.config.tts_rate)
        form.addRow("Speech Rate (WPM):", self.tts_rate_spin)

        self.wake_check = QCheckBox('Enable "Hey Jarvis" wake word (openWakeWord)')
        self.wake_check.setChecked(self.config.wake_word_enabled)
        form.addRow("Wake Word:", self.wake_check)

        self.wake_thresh = QDoubleSpinBox()
        self.wake_thresh.setRange(0.1, 0.95)
        self.wake_thresh.setSingleStep(0.05)
        self.wake_thresh.setValue(self.config.wake_word_threshold)
        form.addRow("Wake Sensitivity:", self.wake_thresh)

        return page

    def _build_safety_tab(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        form.setSpacing(10)

        self.tray_check = QCheckBox("Minimize to system tray on close")
        self.tray_check.setChecked(self.config.minimize_to_tray)
        form.addRow("System Tray:", self.tray_check)

        self.startup_check = QCheckBox("Start Jarvis automatically with Windows")
        self.startup_check.setChecked(self.config.start_with_windows)
        form.addRow("Windows Startup:", self.startup_check)

        info = QLabel(
            "Safety Policy Active:\n"
            "• Arbitrary shell commands are permanently disabled.\n"
            "• Apps are restricted to config/apps_allowlist.json.\n"
            "• Closing apps, deleting/overwriting data, or shutting down always asks confirmation.\n"
            "• API keys stay strictly in .env (gitignored)."
        )
        info.setWordWrap(True)
        info.setStyleSheet(
            "color: #8AA4CC; background: #0D1629; border: 1px solid rgba(0,229,255,0.18); "
            "border-radius: 8px; padding: 10px; font-size: 12px;"
        )
        form.addRow(info)
        return page

    def _build_preview_config(self) -> AppConfig:
        preview = AppConfig(**self.config.__dict__)
        preview.llm_provider = self.provider_combo.currentText()
        preview.gemini_model = self.gemini_model_edit.text().strip() or "gemini-3.5-flash-lite"
        preview.ollama_host = self.ollama_host_edit.text().strip() or "http://localhost:11434"
        preview.ollama_model = self.ollama_model_edit.text().strip() or "qwen2.5"
        return preview

    def _on_test_connection(self) -> None:
        self.test_btn.setEnabled(False)
        self.status_lbl.setStyleSheet("color: #00E5FF; font-size: 11px;")
        self.status_lbl.setText("Testing connection...")

        preview = self._build_preview_config()
        provider = create_provider(preview)

        self._test_worker = FunctionWorker(provider.test_connection, self)
        self._test_worker.result_ready.connect(self._on_test_done)
        self._test_worker.error_occurred.connect(
            lambda err: self._on_test_done((False, err))
        )
        self._test_worker.start()

    def _on_test_done(self, result: object) -> None:
        self.test_btn.setEnabled(True)
        ok, msg = result if isinstance(result, tuple) else (False, str(result))
        color = "#00F5A0" if ok else "#FF5370"
        self.status_lbl.setStyleSheet(f"color: {color}; font-size: 11px;")
        self.status_lbl.setText(msg)

    def _on_save(self) -> None:
        self.config.llm_provider = self.provider_combo.currentText()
        self.config.gemini_model = self.gemini_model_edit.text().strip() or "gemini-3.5-flash-lite"
        self.config.ollama_host = self.ollama_host_edit.text().strip() or "http://localhost:11434"
        self.config.ollama_model = self.ollama_model_edit.text().strip() or "qwen2.5"
        self.config.user_name = self.user_name_edit.text().strip() or "Rakib"
        self.config.language_mode = str(self.lang_combo.currentData())
        self.config.stt_model = self.stt_combo.currentText()
        self.config.tts_enabled = self.tts_check.isChecked()
        self.config.tts_rate = self.tts_rate_spin.value()
        self.config.wake_word_enabled = self.wake_check.isChecked()
        self.config.wake_word_threshold = self.wake_thresh.value()
        self.config.minimize_to_tray = self.tray_check.isChecked()
        self.config.start_with_windows = self.startup_check.isChecked()
        self.config.save()
        self.accept()
