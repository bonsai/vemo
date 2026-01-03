"""
モデル切り替えテスト用スクリプト
各モデルのロード時間と精度をテスト
"""

import time
import os
from faster_whisper import WhisperModel
import numpy as np

def test_model_loading():
    """各モデルのロード時間をテスト"""
    models = ["small", "medium", "large"]
    
    print("🧪 Whisperモデル ロードテスト")
    print("=" * 50)
    
    for model_name in models:
        print(f"\n📦 {model_name}モデルをテスト中...")
        
        start_time = time.time()
        try:
            model = WhisperModel(model_name, device="cpu", compute_type="int8")
            load_time = time.time() - start_time
            
            print(f"✅ {model_name}: ロード成功 ({load_time:.2f}秒)")
            
            # メモリ使用量の概算
            model_sizes = {
                'small': '244MB',
                'medium': '769MB', 
                'large': '1550MB'
            }
            print(f"   💾 推定メモリ使用量: {model_sizes[model_name]}")
            
            # モデルを解放
            del model
            
        except Exception as e:
            print(f"❌ {model_name}: ロード失敗 - {e}")
    
    print(f"\n🎯 推奨設定:")
    print(f"   • リアルタイム重視: small (高速)")
    print(f"   • バランス重視: medium (中速・高精度)")
    print(f"   • 品質最優先: large (低速・最高精度)")

def test_model_performance():
    """簡単な音声認識パフォーマンステスト"""
    print(f"\n🎤 音声認識パフォーマンステスト")
    print("=" * 50)
    
    # テスト用の無音データ（実際の音声ファイルがある場合は置き換え）
    test_audio = np.zeros(16000, dtype=np.float32)  # 1秒の無音
    
    models = ["small", "medium", "large"]
    
    for model_name in models:
        print(f"\n🔍 {model_name}モデルでテスト...")
        
        try:
            model = WhisperModel(model_name, device="cpu", compute_type="int8")
            
            start_time = time.time()
            segments, info = model.transcribe(test_audio, beam_size=5)
            transcription_time = time.time() - start_time
            
            print(f"   ⏱️  処理時間: {transcription_time:.3f}秒")
            print(f"   🌐 検出言語: {getattr(info, 'language', 'unknown')}")
            
            del model
            
        except Exception as e:
            print(f"   ❌ エラー: {e}")

if __name__ == "__main__":
    print("🎙️ Voice Memo - モデルテストツール")
    print("=" * 60)
    
    # システム情報
    print(f"📍 作業ディレクトリ: {os.getcwd()}")
    
    # モデルロードテスト
    test_model_loading()
    
    # パフォーマンステスト
    test_model_performance()
    
    print(f"\n✅ テスト完了！")
    print(f"💡 Web版でSWAPボタンを押すと small → medium → large → small の順で切り替わります")