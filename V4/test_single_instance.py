"""
Test script for Windows compatibility
"""
import os
import sys
import tempfile

# Test the imports
try:
    import fcntl
    print("✅ fcntl available (Unix/Linux)")
    HAS_FCNTL = True
except ImportError:
    print("❌ fcntl not available (Windows)")
    HAS_FCNTL = False

try:
    import msvcrt
    print("✅ msvcrt available (Windows)")
    HAS_MSVCRT = True
except ImportError:
    print("❌ msvcrt not available")
    HAS_MSVCRT = False

print(f"Platform: {sys.platform}")
print(f"Python version: {sys.version}")

# Test lockfile creation
lockfile = os.path.join(tempfile.gettempdir(), 'test_voice_memo.lock')
print(f"Test lockfile: {lockfile}")

try:
    with open(lockfile, 'w') as f:
        f.write(str(os.getpid()))
    print("✅ Lockfile creation successful")
    
    # Cleanup
    os.unlink(lockfile)
    print("✅ Lockfile cleanup successful")
    
except Exception as e:
    print(f"❌ Lockfile test failed: {e}")

print("\n🎯 Ready to run voice_memo_v3.py!")