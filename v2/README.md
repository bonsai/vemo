# HuusenPY Voice Memo System

## Project Organization

This project is organized into two main versions:

### 📁 **v1/** - Basic/Prototype Version
- **Purpose**: Minimal, invisible voice memo recording
- **Target**: Background operation, automation, servers
- **Interface**: Command-line only
- **Files**: `invisible_voice_memo.py`, compiled executable
- **Use Case**: Set-and-forget voice recording

### 📁 **v2/** - GUI Manager Version  
- **Purpose**: User-friendly voice memo system with management interface
- **Target**: Desktop users, interactive control
- **Interface**: GUI manager + background engine
- **Files**: `voice_memo_gui.py`, `invisible_voice_memo.py`, compiled executable
- **Use Case**: Interactive voice memo management

## Quick Start

### For Basic Usage (V1)
```bash
cd v1
python invisible_voice_memo.py
```

### For GUI Usage (V2)
```bash
cd v2
python voice_memo_gui.py
```

## Development Structure

### Common Resources
- `doc/` - Comprehensive documentation and debugging guides
- `set/` - Setup scripts and build instructions
- `venv/` - Python virtual environment (shared)
- `dev/` - Development notebooks and prototypes

### Build Artifacts
- `build/` - PyInstaller build cache
- `dist/` - Compiled executables
- Various `.bat` scripts for building and debugging

## Documentation

Each version contains:
- **README.md** - Version-specific usage instructions
- **doc/debug.md** - Systematic debugging framework
- **doc/dev.md** - 4-day development methodology
- **doc/flow.md** - Application flow documentation
- **doc/tech.md** - Technical implementation details

## Architecture

Both versions share the same core voice processing engine but differ in their user interface:

- **V1**: Direct execution of voice memo engine
- **V2**: GUI wrapper that manages V1 engine as subprocess

This organization allows for:
- **Clean separation** of concerns
- **Independent development** of each version
- **Shared documentation** and resources
- **Easy comparison** between approaches

Choose the version that best fits your use case!