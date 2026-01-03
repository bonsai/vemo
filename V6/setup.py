"""
Voice Memo V6 Setup Script
Installs required dependencies and checks system compatibility
"""

import subprocess
import sys
import os
import platform

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"\n{description}...")
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {description} completed successfully")
            if result.stdout.strip():
                print(f"Output: {result.stdout.strip()}")
            return True
        else:
            print(f"❌ {description} failed")
            print(f"Error: {result.stderr.strip()}")
            return False
    except Exception as e:
        print(f"❌ {description} failed with exception: {e}")
        return False

def check_python_version():
    """Check if Python version is compatible"""
    version = sys.version_info
    print(f"Python version: {version.major}.{version.minor}.{version.micro}")
    
    if version.major == 3 and version.minor >= 8:
        print("✅ Python version is compatible")
        return True
    else:
        print("❌ Python 3.8+ required")
        return False

def check_virtual_environment():
    """Check if running in virtual environment"""
    in_venv = hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix)
    
    if in_venv:
        print("✅ Running in virtual environment")
        return True
    else:
        print("⚠️  Not running in virtual environment (recommended but not required)")
        return True

def install_dependencies():
    """Install required dependencies"""
    dependencies = [
        "sounddevice>=0.4.6",
        "numpy>=1.21.0", 
        "webrtcvad>=2.0.10",
        "faster-whisper>=0.9.0"
    ]
    
    print("\n📦 Installing dependencies...")
    
    for dep in dependencies:
        success = run_command(f"pip install {dep}", f"Installing {dep}")
        if not success:
            print(f"❌ Failed to install {dep}")
            return False
    
    return True

def test_imports():
    """Test if all required modules can be imported"""
    modules = [
        ("sounddevice", "Audio input/output"),
        ("numpy", "Numerical operations"),
        ("webrtcvad", "Voice activity detection"),
        ("faster_whisper", "Speech recognition")
    ]
    
    print("\n🧪 Testing module imports...")
    
    all_success = True
    for module_name, description in modules:
        try:
            __import__(module_name)
            print(f"✅ {module_name} - {description}")
        except ImportError as e:
            print(f"❌ {module_name} - {description} - Import failed: {e}")
            all_success = False
    
    return all_success

def check_audio_devices():
    """Check available audio devices"""
    print("\n🎤 Checking audio devices...")
    
    try:
        import sounddevice as sd
        devices = sd.query_devices()
        print("Available audio devices:")
        print(devices)
        
        # Check for input devices
        input_devices = [d for d in sd.query_devices() if d['max_input_channels'] > 0]
        if input_devices:
            print(f"✅ Found {len(input_devices)} input device(s)")
            return True
        else:
            print("❌ No input devices found")
            return False
            
    except Exception as e:
        print(f"❌ Failed to check audio devices: {e}")
        return False

def create_test_directories():
    """Create necessary directories"""
    print("\n📁 Creating directories...")
    
    home_dir = os.path.expanduser("~")
    voice_memos_dir = os.path.join(home_dir, "voice_memos")
    recordings_dir = os.path.join(voice_memos_dir, "recordings")
    logs_dir = os.path.join(voice_memos_dir, "logs")
    
    try:
        os.makedirs(recordings_dir, exist_ok=True)
        os.makedirs(logs_dir, exist_ok=True)
        print(f"✅ Created directories in {voice_memos_dir}")
        return True
    except Exception as e:
        print(f"❌ Failed to create directories: {e}")
        return False

def run_quick_test():
    """Run a quick functionality test"""
    print("\n🚀 Running quick functionality test...")
    
    try:
        # Test basic imports and initialization
        import sounddevice as sd
        import numpy as np
        import webrtcvad
        from faster_whisper import WhisperModel
        
        print("✅ All modules imported successfully")
        
        # Test VAD
        vad = webrtcvad.Vad(1)
        print("✅ Voice Activity Detection initialized")
        
        # Test audio query (don't start stream)
        devices = sd.query_devices()
        print("✅ Audio system accessible")
        
        print("✅ Quick test completed successfully")
        return True
        
    except Exception as e:
        print(f"❌ Quick test failed: {e}")
        return False

def main():
    """Main setup function"""
    print("🎙️  Voice Memo V6 Setup")
    print("=" * 50)
    
    # System checks
    if not check_python_version():
        return False
    
    check_virtual_environment()
    
    # Install dependencies
    if not install_dependencies():
        print("\n❌ Dependency installation failed")
        return False
    
    # Test imports
    if not test_imports():
        print("\n❌ Module import test failed")
        return False
    
    # Check audio
    audio_ok = check_audio_devices()
    if not audio_ok:
        print("\n⚠️  Audio device check failed - you may need to check your microphone")
    
    # Create directories
    if not create_test_directories():
        print("\n❌ Directory creation failed")
        return False
    
    # Run functionality test
    if not run_quick_test():
        print("\n❌ Functionality test failed")
        return False
    
    print("\n" + "=" * 50)
    print("🎉 Setup completed successfully!")
    print("\nYou can now run the Voice Memo application:")
    print("  python V6/vemo.py")
    print("\nOr test the UI without audio:")
    print("  python V6/debug_simple.py")
    
    return True

if __name__ == "__main__":
    try:
        success = main()
        if not success:
            print("\n❌ Setup failed. Please check the errors above.")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n\nSetup interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error during setup: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)