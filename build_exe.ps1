# Build Jarvis as a standalone Windows .exe (no console window)
# Usage: .\build_exe.ps1

$ErrorActionPreference = "Stop"

Write-Host "Installing PyInstaller in .venv (if needed)..." -ForegroundColor Cyan
.\.venv\Scripts\pip.exe install --upgrade pyinstaller

Write-Host "Building Jarvis.exe..." -ForegroundColor Cyan
.\.venv\Scripts\pyinstaller.exe `
    --noconfirm `
    --clean `
    --onedir `
    --windowed `
    --name Jarvis `
    --add-data "config;config" `
    --hidden-import "pyttsx3.drivers" `
    --hidden-import "pyttsx3.drivers.sapi5" `
    --collect-all openwakeword `
    --collect-all faster_whisper `
    --collect-all ctranslate2 `
    --collect-all sounddevice `
    main.py

if (Test-Path ".env") {
    Copy-Item ".env" "dist\Jarvis\.env" -Force
}
Copy-Item ".env.example" "dist\Jarvis\.env.example" -Force

Write-Host ""
Write-Host "Build complete! Run: .\dist\Jarvis\Jarvis.exe" -ForegroundColor Green
Write-Host "Tip: Enable 'Start with Windows' in Jarvis Settings so it boots silently into the tray." -ForegroundColor Yellow
