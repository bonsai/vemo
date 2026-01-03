"""
Debug runner for Voice Memo V7
Clean production version with minimal debug output
"""

import sys
import os
import traceback

def main():
    """Main function with error handling"""
    try:
        print("🎙️  Voice Memo V7 - Clean Production Version")
        print("=" * 50)
        
        # Add current directory to path
        current_dir = os.path.dirname(os.path.abspath(__file__))
        if current_dir not in sys.path:
            sys.path.insert(0, current_dir)
        
        print("📍 Directory:", current_dir)
        print("🐍 Python:", sys.version.split()[0])
        
        # Test critical imports
        print("\n🧪 Testing imports...")
        
        try:
            import tkinter as tk
            print("✅ tkinter")
        except ImportError as e:
            print(f"❌ tkinter: {e}")
            return False
        
        try:
            import sounddevice as sd
            print("✅ sounddevice")
        except ImportError as e:
            print(f"❌ sounddevice: {e}")
            return False
        
        try:
            import numpy as np
            print(f"✅ numpy {np.__version__}")
        except ImportError as e:
            print(f"❌ numpy: {e}")
            return False
        
        try:
            import webrtcvad
            print("✅ webrtcvad")
        except ImportError as e:
            print(f"❌ webrtcvad: {e}")
            return False
        
        try:
            from faster_whisper import WhisperModel
            print("✅ faster_whisper")
        except ImportError as e:
            print(f"❌ faster_whisper: {e}")
            return False
        
        print("\n🚀 Starting Voice Memo V7...")
        
        # Import and run the main application
        try:
            import vm7
            app = vm7.VoiceMemoApp()
            app.root.mainloop()
            
        except ImportError as e:
            print(f"❌ Failed to import vm7: {e}")
            return False
        
        except Exception as e:
            print(f"❌ Application error: {e}")
            traceback.print_exc()
            return False
        
    except KeyboardInterrupt:
        print("\n\n⏹️  Application stopped by user")
        return True
    
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    try:
        success = main()
        if success:
            print("\n✅ Application completed")
        else:
            print("\n❌ Application failed")
            sys.exit(1)
    except Exception as e:
        print(f"\n💥 Critical error: {e}")
        traceback.print_exc()
        sys.exit(1)