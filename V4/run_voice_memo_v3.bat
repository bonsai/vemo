@echo off
echo Starting Voice Memo V3 Enhanced Edition...
echo.

REM Change to the script directory
cd /d "%~dp0"

REM Go up one level to find new_venv
cd ..

REM Activate virtual environment and run the application
call new_venv\Scripts\activate.bat
python v4\voice_memo_v3.py

echo.
echo Voice Memo V3 has closed.
pause