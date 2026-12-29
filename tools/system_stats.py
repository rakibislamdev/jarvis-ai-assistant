"""Tool: Report current Windows CPU, RAM, and Battery stats."""

from __future__ import annotations

from typing import Any

import psutil

from tools.base import BaseTool, ToolContext


class SystemStatsTool(BaseTool):
    name = "get_system_stats"
    description = "Get live system statistics: CPU usage, RAM usage, and battery status."
    parameters = {
        "type": "object",
        "properties": {},
        "required": [],
    }

    def run(self, context: ToolContext, **_kwargs: Any) -> str:
        cpu = psutil.cpu_percent(interval=0.2)
        vm = psutil.virtual_memory()
        used_gb = vm.used / (1024**3)
        total_gb = vm.total / (1024**3)

        bat = psutil.sensors_battery()
        if bat is None:
            bat_str = "AC Power (no battery detected)"
        else:
            plugged = "charging / plugged in" if bat.power_plugged else "on battery"
            bat_str = f"{bat.percent:.0f}% ({plugged})"

        return (
            f"CPU: {cpu:.1f}% | "
            f"RAM: {used_gb:.1f}/{total_gb:.1f} GB ({vm.percent:.1f}%) | "
            f"Battery: {bat_str}"
        )
