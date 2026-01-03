"""
Debug runner for Voice Memo V6
Runs the application with enhanced error handling and logging
"""

import sys
import os
import traceback

def main():
    """Main function with comprehensive error handling"""
    try:
        print("🎙️  Starting Voice Memo V6 Debug Mode")
        print("=" * 50)
        
        # Add current directory to path
        current_dir = os.path.dirname(os.path.abspath(__file__))
        if current_dir not in sys.path:
            sys.path.insert(0, current_dir)
        
        print("📍 Current directory:", current_dir)
        print("🐍 Python version:", sys.version)
        print("📦 Python path:", sys.executable)
        
        # Test imports first
        print("\n🧪 Testing imports...")
        
        try:
            import tkinter as tk
            print("✅ tkinter imported")
        except ImportError as e:
            print(f"❌ tkinter import failed: {e}")
            return False
        
        try:
            import sounddevice as sd
            print("✅ sounddevice imported")
        except ImportError as e:
            print(f"❌ sounddevice import failed: {e}")
            return False
        
        try:
            import numpy as np
            print("✅ numpy imported")
        except ImportError as e:
            print(f"❌ numpy import failed: {e}")
            return False
        
        try:
            import webrtcvad
            print("✅ webrtcvad imported")
        except ImportError as e:
            print(f"❌ webrtcvad import failed: {e}")
            return False
        
        try:
            from faster_whisper import WhisperModel
            print("✅ faster_whisper imported")
        except ImportError as e:
            print(f"❌ faster_whisper import failed: {e}")
            return False
        
        print("\n🚀 All imports successful, starting application...")
        
        # Import and run the main application
        try:
            from vemo import main as vemo_main
            print("✅ vemo module imported")
            
            print("\n🎯 Starting Voice Memo application...")
            vemo_main()
            
        except ImportError as e:
            print(f"❌ Failed to import vemo module: {e}")
            print("📁 Files in current directory:")
            for file in os.listdir(current_dir):
                if file.endswith('.py'):
                    print(f"  - {file}")
            return False
        
        except Exception as e:
            print(f"❌ Application error: {e}")
            print("\n📋 Full traceback:")
            traceback.print_exc()
            return False
        
    except KeyboardInterrupt:
        print("\n\n⏹️  Application stopped by user (Ctrl+C)")
        return True
    
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        print("\n📋 Full traceback:")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    try:
        success = main()
        if success:
            print("\n✅ Application completed successfully")
        else:
            print("\n❌ Application failed")
            sys.exit(1)
    except Exception as e:
        print(f"\n💥 Critical error: {e}")
        traceback.print_exc()
        sys.exit(1)