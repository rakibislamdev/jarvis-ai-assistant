"""Dark futuristic HUD theme and QSS stylesheet for Jarvis."""

from __future__ import annotations

PALETTE = {
    "bg_deep": "#060A13",
    "bg_panel": "#0B1222",
    "bg_card": "#101A30",
    "bg_input": "#0D1629",
    "border": "#1B2E4E",
    "border_glow": "#00E5FF",
    "accent_cyan": "#00E5FF",
    "accent_blue": "#2979FF",
    "accent_violet": "#8B5CF6",
    "accent_emerald": "#00F5A0",
    "accent_amber": "#FFB347",
    "accent_danger": "#FF5370",
    "text_primary": "#E8F1FF",
    "text_secondary": "#8AA4CC",
    "text_muted": "#53688A",
}

STYLESHEET = """
QWidget {
    color: #E8F1FF;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
}

#RootFrame {
    background-color: #060A13;
    border: 1px solid rgba(0, 229, 255, 0.28);
    border-radius: 16px;
}

#TitleBar {
    background-color: #080E1B;
    border-top-left-radius: 15px;
    border-top-right-radius: 15px;
    border-bottom: 1px solid rgba(0, 229, 255, 0.14);
}

#BrandLabel {
    color: #00E5FF;
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 3px;
}

#SubtitleLabel {
    color: #6B84AD;
    font-size: 11px;
    letter-spacing: 1px;
}

QPushButton#TitleBtn {
    background: transparent;
    border: none;
    border-radius: 7px;
    color: #8AA4CC;
    font-size: 14px;
    min-width: 32px;
    min-height: 28px;
}
QPushButton#TitleBtn:hover {
    background-color: rgba(0, 229, 255, 0.14);
    color: #E8F1FF;
}
QPushButton#CloseBtn {
    background: transparent;
    border: none;
    border-radius: 7px;
    color: #8AA4CC;
    font-size: 14px;
    min-width: 32px;
    min-height: 28px;
}
QPushButton#CloseBtn:hover {
    background-color: rgba(255, 83, 112, 0.28);
    color: #FF8DA1;
}

#LeftRail {
    background-color: #091020;
    border-right: 1px solid rgba(0, 229, 255, 0.12);
    border-bottom-left-radius: 15px;
}

#GlassCard {
    background-color: #0E172B;
    border: 1px solid rgba(0, 229, 255, 0.16);
    border-radius: 12px;
}

#HeroCard {
    background: qradialgradient(cx:0.5, cy:0.42, radius:0.85, stop:0 #112140, stop:0.65 #0B1326, stop:1 #080E1C);
    border: 1px solid rgba(0, 229, 255, 0.28);
    border-radius: 16px;
}

QPushButton#NavPill {
    background-color: transparent;
    color: #8AA4CC;
    border: 1px solid rgba(0, 229, 255, 0.14);
    border-radius: 12px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1px;
    padding: 4px 12px;
}
QPushButton#NavPill:hover {
    background-color: rgba(0, 229, 255, 0.12);
    color: #E8F1FF;
}
QPushButton#NavPill[active="true"] {
    background-color: rgba(0, 229, 255, 0.20);
    border: 1px solid #00E5FF;
    color: #FFFFFF;
}

QPushButton#QuickTileBtn {
    background-color: #0A1326;
    color: #B4D2F5;
    border: 1px solid rgba(0, 229, 255, 0.18);
    border-radius: 9px;
    font-size: 11px;
    font-weight: 600;
    padding: 8px 6px;
    text-align: center;
}
QPushButton#QuickTileBtn:hover {
    background-color: rgba(0, 229, 255, 0.16);
    border-color: #00E5FF;
    color: #FFFFFF;
}

QCalendarWidget#HudCalendar QWidget {
    background-color: #0A1224;
    color: #D6E6FF;
}
QCalendarWidget#HudCalendar QWidget#qt_calendar_navigationbar {
    background-color: #0E1A33;
    border-radius: 6px;
    padding: 2px;
}
QCalendarWidget#HudCalendar QToolButton {
    color: #00E5FF;
    background: transparent;
    font-weight: 700;
    border-radius: 5px;
    padding: 2px 6px;
}
QCalendarWidget#HudCalendar QToolButton:hover {
    background-color: rgba(0, 229, 255, 0.18);
}
QCalendarWidget#HudCalendar QAbstractItemView:enabled {
    background-color: #0A1224;
    alternate-background-color: #0E1A33;
    color: #D6E6FF;
    selection-background-color: #00E5FF;
    selection-color: #04101F;
    font-size: 11px;
}

#SectionTitle {
    color: #6E8BB8;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 2px;
}

#ProviderBadge {
    background-color: rgba(0, 229, 255, 0.10);
    border: 1px solid rgba(0, 229, 255, 0.30);
    border-radius: 10px;
    color: #7CEEFF;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 10px;
}

#ToolStatusPill {
    background-color: rgba(139, 92, 246, 0.16);
    border: 1px solid rgba(139, 92, 246, 0.45);
    border-radius: 10px;
    color: #C4B5FD;
    font-size: 11px;
    font-weight: 600;
    padding: 4px 12px;
}

QListWidget#ConversationList {
    background-color: transparent;
    border: none;
    outline: none;
}
QListWidget#ConversationList::item {
    background-color: transparent;
    color: #9BB3D6;
    border-radius: 8px;
    padding: 8px 10px;
    margin-bottom: 3px;
}
QListWidget#ConversationList::item:hover {
    background-color: rgba(0, 229, 255, 0.08);
    color: #E8F1FF;
}
QListWidget#ConversationList::item:selected {
    background-color: rgba(0, 229, 255, 0.16);
    border: 1px solid rgba(0, 229, 255, 0.32);
    color: #FFFFFF;
}

QPushButton#PrimaryBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00C6FF, stop:1 #2979FF);
    color: #04101F;
    border: none;
    border-radius: 10px;
    font-weight: 700;
    padding: 8px 16px;
}
QPushButton#PrimaryBtn:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #38E4FF, stop:1 #4C91FF);
}
QPushButton#PrimaryBtn:disabled {
    background: #1B2A44;
    color: #55698A;
}

QPushButton#SecondaryBtn {
    background-color: rgba(0, 229, 255, 0.08);
    color: #A8D8FF;
    border: 1px solid rgba(0, 229, 255, 0.22);
    border-radius: 9px;
    font-weight: 600;
    padding: 6px 12px;
}
QPushButton#SecondaryBtn:hover {
    background-color: rgba(0, 229, 255, 0.16);
    border-color: rgba(0, 229, 255, 0.45);
    color: #FFFFFF;
}

QPushButton#ChipBtn {
    background-color: #0E182D;
    color: #8FB4E0;
    border: 1px solid rgba(0, 229, 255, 0.18);
    border-radius: 13px;
    font-size: 11px;
    padding: 4px 11px;
}
QPushButton#ChipBtn:hover {
    background-color: rgba(0, 229, 255, 0.15);
    border-color: #00E5FF;
    color: #E8F1FF;
}

QPushButton#MicBtn {
    background-color: #101C34;
    color: #00E5FF;
    border: 1px solid rgba(0, 229, 255, 0.30);
    border-radius: 10px;
    font-size: 15px;
    min-width: 40px;
    min-height: 38px;
}
QPushButton#MicBtn:hover {
    background-color: rgba(0, 229, 255, 0.18);
    border-color: #00E5FF;
}
QPushButton#MicBtn[recording="true"] {
    background-color: rgba(0, 245, 160, 0.22);
    border: 1px solid #00F5A0;
    color: #00F5A0;
}

QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
    background-color: #0D1629;
    border: 1px solid #1E3256;
    border-radius: 10px;
    color: #E8F1FF;
    padding: 8px 12px;
    selection-background-color: #00B4D8;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {
    border: 1px solid #00E5FF;
    background-color: #101B33;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox QAbstractItemView {
    background-color: #0E172B;
    border: 1px solid #00E5FF;
    selection-background-color: rgba(0, 229, 255, 0.25);
    color: #E8F1FF;
}

QProgressBar {
    background-color: #0A1120;
    border: 1px solid rgba(255, 255, 255, 0.06);
    border-radius: 4px;
    height: 7px;
    text-align: center;
}
QProgressBar::chunk {
    border-radius: 3px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00E5FF, stop:1 #2979FF);
}

QScrollArea {
    background: transparent;
    border: none;
}
QScrollBar:vertical {
    background: transparent;
    width: 7px;
    margin: 4px 1px;
}
QScrollBar::handle:vertical {
    background: rgba(0, 229, 255, 0.24);
    border-radius: 3px;
    min-height: 28px;
}
QScrollBar::handle:vertical:hover {
    background: rgba(0, 229, 255, 0.48);
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QTabWidget::pane {
    border: 1px solid rgba(0, 229, 255, 0.18);
    border-radius: 10px;
    background-color: #0B1222;
    padding: 8px;
}
QTabBar::tab {
    background-color: #0A1120;
    color: #7D97BF;
    border: 1px solid rgba(0, 229, 255, 0.12);
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 7px 14px;
    margin-right: 4px;
}
QTabBar::tab:selected {
    background-color: #101C34;
    color: #00E5FF;
    border-color: rgba(0, 229, 255, 0.35);
    font-weight: 600;
}

QCheckBox {
    spacing: 8px;
    color: #CFE0FA;
}
QCheckBox::indicator {
    width: 17px;
    height: 17px;
    border-radius: 5px;
    border: 1px solid #2A4573;
    background-color: #0B1324;
}
QCheckBox::indicator:checked {
    background-color: #00E5FF;
    border-color: #00E5FF;
}
"""
