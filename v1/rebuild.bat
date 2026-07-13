@echo off
echo Rebuilding VoiceMemoManager with corrected settings...

REM Change to the script directory
cd /d "%~dp0"

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Clean previous builds
if exist build\VoiceMemoManager rmdir /s /q build\VoiceMemoManager
if exist dist\VoiceMemoManager rmdir /s /q dist\VoiceMemoManager

REM Rebuild with corrected spec
pyinstaller VoiceMemoManager.spec

echo Build complete! Check dist\VoiceMemoManager.exe
pause