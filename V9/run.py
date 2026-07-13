"""
Voice Memo V8 Web版 起動スクリプト
"""

import os
import sys

def main():
    print("🌐 Voice Memo V8 - Web版を起動中...")
    print("=" * 50)
    
    # 依存関係チェック
    try:
        import flask
        import flask_socketio
        import numpy
        import webrtcvad
        from faster_whisper import WhisperModel
        print("✅ すべての依存関係が確認できました")
    except ImportError as e:
        print(f"❌ 依存関係が不足しています: {e}")
        print("pip install -r requirements.txt を実行してください")
        return False
    
    # アプリケーション起動
    try:
        from app import app, socketio
        print("\n🚀 サーバーを起動しています...")
        print("📱 ブラウザで http://localhost:5000 にアクセスしてください")
        print("⏹️  停止するには Ctrl+C を押してください")
        
        socketio.run(app, debug=False, host='0.0.0.0', port=5000)
        
    except KeyboardInterrupt:
        print("\n\n⏹️  サーバーを停止しました")
        return True
    except Exception as e:
        print(f"\n❌ サーバー起動エラー: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)