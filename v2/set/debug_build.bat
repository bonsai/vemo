@echo off
echo Creating debug version with console output...

call venv\Scripts\activate.bat

REM Create debug version with console
pyinstaller --onefile --console --name VoiceMemoManager_Debug voice_memo_gui.py

echo Debug build complete! Run VoiceMemoManager_Debug.exe to see error messages
pause