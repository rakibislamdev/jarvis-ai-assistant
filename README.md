# J.A.R.V.I.S. — Personal AI Desktop Assistant for Windows

A dark, futuristic personal AI assistant for Windows built in Python with **PySide6**, **Google Gemini API (`google-genai`)** & **Ollama** local LLMs, **SQLite** local memory, **safe single-file tool calling**, **English / বাংলা / Banglish** support, **faster-whisper + pyttsx3** voice chat, **`"Hey Jarvis"`** wake word (`openWakeWord`), and a **Windows System Tray** integration.

---

## Features

- **Dark Futuristic HUD UI**: Frameless glass-neon window, 60 FPS animated glowing Arc-Reactor orb (`idle`, `listening`, `thinking`, `speaking`), live CPU/RAM/Battery telemetry, streaming Markdown chat bubbles, quick-action chips, session history, and a tabbed Settings screen.
- **Pluggable LLM Backends**: Switch between **Gemini API** (default, via official `google-genai` SDK) and **Ollama** (local, via official `ollama` SDK) directly from Settings or `.env`.
- **Multilingual**: Understands and replies naturally in **English**, **বাংলা (Bangla)**, and **Banglish**.
- **Safe Single-File Tools** (`tools/`):
  - `open_app` / `close_app` (strictly limited to `config/apps_allowlist.json`)
  - `open_website` (validated `http`/`https` URLs)
  - `web_search` (DuckDuckGo via `ddgs`)
  - `find_files` (scoped to configured user folders)
  - `volume_control` (Windows master volume get/set/up/down/mute/unmute)
  - `take_screenshot` (saves PNG locally; confirms before overwriting)
  - `get_system_stats` (CPU, RAM, battery)
  - `manage_reminders` (SQLite reminders + desktop tray alerts)
  - `open_in_vscode` (opens a validated project folder in VS Code)
  - `manage_notes` (local SQLite notes; confirms before overwriting or deleting)
  - `power_control` (shutdown/restart/sleep; always requires confirmation)
- **Safety First**: Zero arbitrary shell execution, no `shell=True`, strict app allowlist, modal confirmation dialog for all sensitive actions, secrets isolated in `.env`.
- **Voice & Wake Word**: Push-to-Talk (`Ctrl+M`, mic button, or click the orb) via `faster-whisper` + `pyttsx3`, plus optional hands-free `"Hey Jarvis"` wake word (`openWakeWord`).
- **System Tray & Startup**: Minimize to tray with quick controls and optional "Start with Windows" toggle (`HKCU\...\Run`).

---

## Quick Setup (Windows PowerShell)

```powershell
# 1. Navigate to the project folder
cd d:\work\personal\rakib-assistant\jarvis

# 2. Create and activate the virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your local .env from the template
Copy-Item .env.example .env
# Open .env and set GEMINI_API_KEY (or set LLM_PROVIDER=ollama)

# 5. Launch Jarvis
python main.py
```

---

## Building a Standalone Windows `.exe`

Package Jarvis into `dist\Jarvis\Jarvis.exe` (no terminal window) with:

```powershell
.\build_exe.ps1
```

Then open **Settings (`⚙`) → System & Safety → Start Jarvis automatically with Windows**. On reboot, Jarvis starts silently in the system tray and pops up whenever you say **`"Hey Jarvis"`**.

---

## Keyboard Shortcuts

- `Enter` — Send message
- `Ctrl+M` — Toggle Push-to-Talk voice recording (or click the glowing orb)
- `Ctrl+N` — Start a new conversation session
- `Ctrl+,` — Open Settings

---

## Adding a New Tool (Single File)

Create one new `.py` file inside `tools/` containing a subclass of `BaseTool`:

```python
from tools.base import BaseTool, ToolContext

class MyCustomTool(BaseTool):
    name = "my_custom_tool"
    description = "Describe what this tool does."
    parameters = {
        "type": "object",
        "properties": {"query": {"type": "string"}},
        "required": ["query"],
    }
    requires_confirmation = False  # Set True for sensitive actions

    def run(self, context: ToolContext, query: str, **kwargs) -> str:
        return f"Handled: {query}"
```

`core/tool_registry.py` automatically discovers and registers it on startup.

---

## Running Tests

```powershell
.\.venv\Scripts\pytest.exe -v
```
