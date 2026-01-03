# Voice Memo V4 - Windows Compatible Edition

## 🚀 What's New in V4

### ✅ Windows Compatibility Fixed
- **Fixed fcntl import error** - Now works on Windows without additional packages
- **Cross-platform single instance** - Uses Windows-native process checking
- **Improved error handling** - Better compatibility across different systems

### 🎯 All V3 Features Included
1. **複数起動を阻止する** - Prevent multiple instances (Windows compatible)
2. **録音ファイルを表示する** - Display and manage recording files
3. **STTmemoを表示する** - Enhanced STT memo display with metadata
4. **LOGを細かく表示する保存する** - Comprehensive logging system

## 🖥️ System Requirements

- **Windows 10/11** (primary target)
- **Python 3.8+** with virtual environment
- **Microphone** for voice input
- **Audio output** for playback testing

## 📦 Installation & Setup

### 1. Ensure Virtual Environment
```bash
# From huusenPY directory
cd WIN/huusen/src/huusenPY
```

### 2. Install Dependencies
```bash
# Activate virtual environment
new_venv\Scripts\activate.bat

# Install required packages (if not already installed)
pip install sounddevice webrtcvad numpy faster-whisper
```

### 3. Run Application

**Option A: Using Batch File (Recommended)**
```bash
# Double-click or run from command line
v4\run_voice_memo_v3.bat
```

**Option B: Direct Python**
```bash
# From huusenPY directory with activated venv
python v4\voice_memo_v3.py
```

## 🎮 How to Use

### Main Tab
- **Start Voice Memo**: Begin voice recording and transcription
- **Stop Voice Memo**: End the session
- **Microphone Test**: Check audio input levels
- **Live Transcription**: See real-time speech-to-text results

### Recordings Tab
- **View all audio recordings** with file details
- **Play recordings** by double-clicking
- **Open recordings folder** for direct file access
- **Refresh list** to see new recordings

### Logs Tab
- **Real-time logging** of all operations
- **Session statistics** tracking
- **Save session logs** as JSON files
- **Open log folder** for detailed analysis

## 📁 File Organization

```
voice_memos/
├── recordings/                    # WAV audio files
│   ├── speech_segment_YYYYMMDD_HHMMSS.wav
│   └── ...
├── logs/                         # System logs
│   ├── voice_memo_YYYY-MM-DD.log
│   ├── session_YYYYMMDD_HHMMSS.json
│   └── ...
├── YYYY-MM-DD.md                # Daily transcriptions
├── YYYY-MM-DD_metadata.json     # Transcription metadata
└── ...
```

## 🔧 Technical Features

### Enhanced Voice Processing
- **WebRTC VAD**: Accurate voice activity detection
- **Faster-Whisper**: High-quality speech recognition
- **Simultaneous recording**: Audio capture + transcription
- **Automatic file management**: Organized by date/time

### Professional GUI
- **Tabbed interface**: Organized workflow
- **Real-time feedback**: Live status and progress
- **File management**: Easy access to all content
- **Error handling**: Graceful recovery from issues

### Windows Optimizations
- **Native process checking**: No external dependencies
- **File locking compatibility**: Works with Windows file system
- **Path handling**: Proper Windows path management
- **Resource cleanup**: Automatic memory and file management

## 🧪 Testing

### Quick Test
```bash
# Test Windows compatibility
python v4\test_single_instance.py
```

### Full Application Test
1. Run the application
2. Click "Start Mic Test" - should show audio levels
3. Click "Start Voice Memo" - should show "Listening..."
4. Speak into microphone - should see transcription appear
5. Check Recordings tab - should show saved audio files
6. Check Logs tab - should show detailed operation logs

## 🐛 Troubleshooting

### Common Issues

**"ModuleNotFoundError: No module named 'fcntl'"**
- ✅ **Fixed in V4** - No longer uses fcntl on Windows

**"Another instance is already running"**
- Close any existing Voice Memo applications
- Check Task Manager for python processes
- Delete lockfile: `%TEMP%\voice_memo_v3.lock`

**"Failed to start voice memo engine"**
- Check microphone permissions
- Ensure microphone is not used by other applications
- Try running as administrator

**No audio input detected**
- Check Windows audio settings
- Test microphone in other applications
- Use "Start Mic Test" to verify input levels

### Performance Tips
- **Close other audio applications** for better performance
- **Use a good microphone** for better transcription accuracy
- **Ensure stable internet** for initial model download
- **Keep application running** for faster subsequent transcriptions

## 🎯 Version History

- **V4**: Windows compatibility fixes, improved error handling
- **V3**: Added logging, recordings display, single instance prevention
- **V2**: GUI manager with background process control
- **V1**: Basic invisible voice memo functionality

## 📞 Support

For issues or questions:
1. Check the Logs tab for error details
2. Review the session log files
3. Test with `test_single_instance.py`
4. Verify all dependencies are installed

---

**Voice Memo V4 - Windows Compatible Edition**  
*Professional voice recording and transcription solution*