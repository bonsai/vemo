@echo off
echo Building Voice Memo V2 (GUI Manager Version)...

REM Change to the script directory
cd /d "%~dp0"

REM Activate virtual environment (go up one level to find venv)
call ..\venv\Scripts\activate.bat

REM Clean previous builds
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build

REM Build GUI manager
pyinstaller VoiceMemoManager.spec

echo V2 Build complete! Check dist\VoiceMemoManager.exe
pause