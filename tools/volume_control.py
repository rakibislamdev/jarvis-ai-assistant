"""Tool: Control Windows master audio volume (get, set, increase, decrease, mute, unmute)."""

from __future__ import annotations

from typing import Any

from tools.base import BaseTool, ToolContext


def _get_volume_interface() -> Any:
    import comtypes
    from pycaw.pycaw import AudioUtilities

    comtypes.CoInitialize()
    devices = AudioUtilities.GetSpeakers()
    # pycaw 2025+ exposes EndpointVolume directly on AudioDevice
    if hasattr(devices, "EndpointVolume"):
        return devices.EndpointVolume
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import IAudioEndpointVolume

    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return interface.QueryInterface(IAudioEndpointVolume)


class VolumeControlTool(BaseTool):
    name = "volume_control"
    description = (
        "Control Windows master volume. Supports actions: 'get', 'set' (level 0-100), "
        "'up' (by delta, default 10), 'down' (by delta, default 10), 'mute', 'unmute'."
    )
    parameters = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["get", "set", "up", "down", "mute", "unmute"],
                "description": "Volume action to perform.",
            },
            "level": {
                "type": "integer",
                "description": "Target volume (0-100) for 'set', or step size for 'up'/'down'.",
            },
        },
        "required": ["action"],
    }

    def run(self, context: ToolContext, action: str, level: int | None = None, **_kwargs: Any) -> str:
        act = action.strip().lower()
        vol = _get_volume_interface()
        current = int(round(vol.GetMasterVolumeLevelScalar() * 100))

        if act == "get":
            muted = bool(vol.GetMute())
            return f"Current volume: {current}% ({'muted' if muted else 'unmuted'})."

        if act == "mute":
            vol.SetMute(1, None)
            return f"System audio muted (volume level: {current}%)."

        if act == "unmute":
            vol.SetMute(0, None)
            return f"System audio unmuted (volume level: {current}%)."

        if act == "set":
            if level is None:
                return "Error: 'level' (0-100) is required for action 'set'."
            target = max(0, min(100, int(level)))
            vol.SetMasterVolumeLevelScalar(target / 100.0, None)
            return f"Volume set to {target}%."

        if act in ("up", "down"):
            delta = int(level) if level is not None else 10
            target = max(0, min(100, current + delta if act == "up" else current - delta))
            vol.SetMasterVolumeLevelScalar(target / 100.0, None)
            return f"Volume {'increased' if act == 'up' else 'decreased'} from {current}% to {target}%."

        return f"Error: Unsupported volume action '{action}'."
