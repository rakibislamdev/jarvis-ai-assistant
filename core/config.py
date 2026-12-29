"""Application configuration loader (.env + local settings.json)."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

if getattr(sys, "frozen", False):
    # Running as a PyInstaller .exe: store .env and data/ beside Jarvis.exe
    BASE_DIR = Path(sys.executable).resolve().parent
    BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
else:
    BASE_DIR = Path(__file__).resolve().parent.parent
    BUNDLE_DIR = BASE_DIR

DATA_DIR = BASE_DIR / "data"
CONFIG_DIR = (BASE_DIR / "config") if (BASE_DIR / "config").exists() else (BUNDLE_DIR / "config")
SETTINGS_FILE = DATA_DIR / "settings.json"
ENV_FILE = BASE_DIR / ".env"


def _default_search_roots() -> list[str]:
    home = Path.home()
    candidates = [
        home / "Desktop",
        home / "Documents",
        home / "Downloads",
        BASE_DIR.parent,
    ]
    return [str(p) for p in candidates if p.exists()]


@dataclass
class AppConfig:
    """Runtime configuration for Jarvis. Secrets remain in .env."""

    llm_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5"

    assistant_name: str = "Jarvis"
    user_name: str = "Rakib"
    language_mode: str = "auto"  # auto | en | bn | banglish

    # Voice settings (Voice-first defaults)
    tts_enabled: bool = True
    tts_rate: int = 185
    tts_voice: str = ""
    stt_model: str = "base"
    wake_word_enabled: bool = True
    wake_word_threshold: float = 0.35

    # System settings
    start_with_windows: bool = False
    minimize_to_tray: bool = True

    # Paths
    db_path: str = str(DATA_DIR / "jarvis.db")
    allowlist_path: str = str(CONFIG_DIR / "apps_allowlist.json")
    screenshots_dir: str = str(DATA_DIR / "screenshots")
    search_roots: list[str] = field(default_factory=_default_search_roots)

    @classmethod
    def load(cls, env_path: Path | None = None, settings_path: Path | None = None) -> "AppConfig":
        """Load config from .env first, then overlay persisted UI settings (excluding secrets)."""
        load_dotenv(dotenv_path=env_path or ENV_FILE, override=False)

        cfg = cls(
            llm_provider=os.getenv("LLM_PROVIDER", "gemini").strip().lower(),
            gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip(),
            ollama_host=os.getenv("OLLAMA_HOST", "http://localhost:11434").strip(),
            ollama_model=os.getenv("OLLAMA_MODEL", "qwen2.5").strip(),
            user_name=os.getenv("USER_NAME", "Rakib").strip() or "Rakib",
            language_mode=os.getenv("LANGUAGE_MODE", "auto").strip().lower(),
            stt_model=os.getenv("STT_MODEL", "base").strip(),
            wake_word_threshold=float(os.getenv("WAKE_WORD_THRESHOLD", "0.35")),
        )

        sp = settings_path or SETTINGS_FILE
        if sp.exists():
            try:
                saved: dict[str, Any] = json.loads(sp.read_text(encoding="utf-8"))
                # Never overwrite secrets from settings.json
                saved.pop("gemini_api_key", None)
                for key, value in saved.items():
                    if hasattr(cfg, key):
                        setattr(cfg, key, value)
            except (json.JSONDecodeError, OSError):
                pass

        return cfg

    def save(self, settings_path: Path | None = None) -> None:
        """Persist non-secret user preferences to data/settings.json."""
        sp = settings_path or SETTINGS_FILE
        sp.parent.mkdir(parents=True, exist_ok=True)
        payload = asdict(self)
        payload.pop("gemini_api_key", None)
        sp.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def has_valid_gemini_key(self) -> bool:
        return bool(self.gemini_api_key) and self.gemini_api_key != "your_gemini_api_key_here"
