"""Live Windows system telemetry widget (CPU, RAM, Battery)."""

from __future__ import annotations

import psutil
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget


class _MetricRow(QWidget):
    def __init__(self, label: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(4)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        self.name_lbl = QLabel(label)
        self.name_lbl.setStyleSheet("color: #8AA4CC; font-size: 11px; font-weight: 600;")
        self.val_lbl = QLabel("--")
        self.val_lbl.setStyleSheet("color: #E8F1FF; font-size: 11px; font-weight: 700;")
        top.addWidget(self.name_lbl)
        top.addStretch()
        top.addWidget(self.val_lbl)

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)

        layout.addLayout(top)
        layout.addWidget(self.bar)

    def update_metric(self, percent: float, detail: str, invert_warn: bool = False) -> None:
        pct = max(0, min(100, int(round(percent))))
        self.bar.setValue(pct)
        self.val_lbl.setText(detail)

        if invert_warn:
            # Battery: low is warning/danger
            if pct <= 20:
                color = "#FF5370"
            elif pct <= 40:
                color = "#FFB347"
            else:
                color = "#00F5A0"
        else:
            if pct >= 85:
                color = "#FF5370"
            elif pct >= 65:
                color = "#FFB347"
            else:
                color = "#00E5FF"

        self.bar.setStyleSheet(
            f"QProgressBar::chunk {{ background-color: {color}; border-radius: 3px; }}"
        )


class SystemStatsWidget(QFrame):
    """Compact HUD card displaying real-time CPU, RAM, and Battery usage."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("GlassCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)

        title = QLabel("SYSTEM TELEMETRY")
        title.setObjectName("SectionTitle")
        layout.addWidget(title)

        self.cpu_row = _MetricRow("CPU")
        self.ram_row = _MetricRow("MEMORY")
        self.bat_row = _MetricRow("POWER")

        layout.addWidget(self.cpu_row)
        layout.addWidget(self.ram_row)
        layout.addWidget(self.bat_row)

        # Prime psutil cpu_percent so first reading is accurate
        psutil.cpu_percent(interval=None)

        self._timer = QTimer(self)
        self._timer.setInterval(2000)
        self._timer.timeout.connect(self.refresh)
        self._timer.start()
        self.refresh()

    def refresh(self) -> None:
        cpu = psutil.cpu_percent(interval=None)
        self.cpu_row.update_metric(cpu, f"{cpu:.0f}%")

        vm = psutil.virtual_memory()
        used_gb = vm.used / (1024**3)
        total_gb = vm.total / (1024**3)
        self.ram_row.update_metric(vm.percent, f"{used_gb:.1f}/{total_gb:.0f} GB ({vm.percent:.0f}%)")

        bat = psutil.sensors_battery()
        if bat is None:
            self.bat_row.update_metric(100, "AC Power", invert_warn=True)
        else:
            bolt = " ⚡" if bat.power_plugged else ""
            self.bat_row.update_metric(bat.percent, f"{bat.percent:.0f}%{bolt}", invert_warn=True)
