@echo off
echo Building Voice Memo V1 (Invisible Version)...

REM Change to the script directory
cd /d "%~dp0"

REM Activate virtual environment (go up one level to find venv)
call ..\venv\Scripts\activate.bat

REM Clean previous builds
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build

REM Build invisible voice memo
pyinstaller --onefile --noconsole --name InvisibleVoiceMemo invisible_voice_memo.py

echo V1 Build complete! Check dist\InvisibleVoiceMemo.exe
pause