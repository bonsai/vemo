# Voice Memo V1 - Basic/Prototype Version

## Overview
This is the basic, invisible voice memo application that runs in the background without any GUI.

## Features
- **Invisible operation** - runs completely in background
- **Automatic voice detection** using WebRTC VAD
- **Speech-to-text** using faster-whisper
- **Auto-save** to markdown files by date
- **Task scheduler integration** via XML task file

## Files
- `invisible_voice_memo.py` - Main application script
- `invisible_voice_memo_task.xml` - Windows Task Scheduler configuration
- `dist/InvisibleVoiceMemo.exe` - Compiled executable
- `doc/` - Documentation and debugging guides
- `set/` - Setup and build scripts

## Usage
1. **Direct Python**: `python invisible_voice_memo.py`
2. **Executable**: Run `dist/InvisibleVoiceMemo.exe`
3. **Task Scheduler**: Import `invisible_voice_memo_task.xml`

## Build
```bash
# Activate virtual environment
venv\Scripts\activate.bat

# Build executable
pyinstaller --onefile --noconsole invisible_voice_memo.py
```

## Configuration
- Default save directory: `~/voice_memos/`
- Set custom directory: `set VOICE_MEMO_SAVE_DIR=C:\your\path`
- Adjust sensitivity in script: `THRESHOLD = 0.01`

## Dependencies
- sounddevice
- webrtcvad
- faster-whisper
- numpy

This version is ideal for:
- Background operation
- Minimal resource usage
- Server/headless environments
- Simple automation