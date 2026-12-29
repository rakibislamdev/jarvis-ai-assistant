"""Optional Windows startup registration via HKCU Run registry key."""

from __future__ import annotations

import sys
from pathlib import Path

RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"


def default_startup_command() -> str:
    """Build the startup command (supports both PyInstaller .exe and Python script)."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --minimized'
    py_exe = Path(sys.executable)
    pythonw = py_exe.with_name("pythonw.exe")
    launcher = pythonw if pythonw.exists() else py_exe
    main_script = Path(__file__).resolve().parent.parent / "main.py"
    return f'"{launcher}" "{main_script}" --minimized'


def is_startup_enabled(app_name: str = "Jarvis") -> bool:
    if sys.platform != "win32":
        return False
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ) as key:
            winreg.QueryValueEx(key, app_name)
            return True
    except FileNotFoundError:
        return False
    except OSError:
        return False


def set_startup_enabled(
    enabled: bool,
    app_name: str = "Jarvis",
    command: str | None = None,
) -> tuple[bool, str]:
    """Enable or disable starting Jarvis with Windows for the current user."""
    if sys.platform != "win32":
        return False, "Windows startup toggle is only supported on Windows."

    import winreg

    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            RUN_KEY_PATH,
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            if enabled:
                cmd = command or default_startup_command()
                winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, cmd)
                return True, "Jarvis will start automatically with Windows."
            try:
                winreg.DeleteValue(key, app_name)
            except FileNotFoundError:
                pass
            return True, "Removed Jarvis from Windows startup."
    except OSError as exc:
        return False, f"Failed to update Windows startup registry: {exc}"
