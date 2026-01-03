"""
Large-v3を削除してLarge-v2を強制ダウンロードするスクリプト
"""

import os
import shutil
import platform
from pathlib import Path
from faster_whisper import WhisperModel

def get_cache_dir():
    """Hugging Faceキャッシュディレクトリを取得"""
    if platform.system() == "Windows":
        cache_dir = Path.home() / ".cache" / "huggingface" / "hub"
    else:
        cache_dir = Path.home() / ".cache" / "huggingface" / "hub"
    
    return cache_dir

def format_size(size_bytes):
    """バイトサイズを人間が読みやすい形式に変換"""
    if size_bytes == 0:
        return "0B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    import math
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    s = round(size_bytes / p, 2)
    return f"{s} {size_names[i]}"

def get_directory_size(path):
    """ディレクトリのサイズを計算"""
    total_size = 0
    try:
        for file_path in path.rglob("*"):
            if file_path.is_file():
                total_size += file_path.stat().st_size
    except PermissionError:
        pass
    return total_size

def delete_v3_models():
    """Large-v3モデルを削除"""
    print("🗑️ Large-v3モデルを削除中...")
    
    cache_dir = get_cache_dir()
    if not cache_dir.exists():
        print("❌ キャッシュディレクトリが見つかりません")
        return False
    
    deleted = False
    for item in cache_dir.iterdir():
        if item.is_dir() and "large-v3" in item.name:
            size = get_directory_size(item)
            print(f"🗑️ 削除中: {item.name} ({format_size(size)})")
            
            try:
                shutil.rmtree(item)
                print(f"✅ 削除完了")
                deleted = True
            except Exception as e:
                print(f"❌ 削除失敗: {e}")
    
    if not deleted:
        print("ℹ️ Large-v3モデルは見つかりませんでした")
    
    return True

def download_v2_model():
    """Large-v2モデルをダウンロード"""
    print("\n📥 Large-v2モデルをダウンロード中...")
    print("⏳ これには数分かかる場合があります...")
    
    try:
        # large-v2を明示的に指定してダウンロード
        model = WhisperModel("large-v2", device="cpu", compute_type="int8")
        print("✅ Large-v2モデルのダウンロード完了！")
        
        # モデルを解放
        del model
        return True
        
    except Exception as e:
        print(f"❌ ダウンロード失敗: {e}")
        return False

def verify_v2_model():
    """v2モデルが正しくダウンロードされたか確認"""
    print("\n🔍 Large-v2モデルの確認中...")
    
    cache_dir = get_cache_dir()
    v2_found = False
    
    for item in cache_dir.iterdir():
        if item.is_dir() and "large-v2" in item.name:
            size = get_directory_size(item)
            print(f"✅ 見つかりました: {item.name} ({format_size(size)})")
            v2_found = True
    
    if not v2_found:
        print("❌ Large-v2モデルが見つかりません")
        return False
    
    # 実際にモデルをロードしてテスト
    try:
        print("🧪 モデルロードテスト中...")
        model = WhisperModel("large-v2", device="cpu", compute_type="int8")
        print("✅ モデルロード成功！")
        del model
        return True
    except Exception as e:
        print(f"❌ モデルロード失敗: {e}")
        return False

def main():
    print("🎙️ Voice Memo V8 - Large-v2専用設定")
    print("=" * 60)
    
    print("📋 実行内容:")
    print("   1. 既存のLarge-v3モデルを削除")
    print("   2. Large-v2モデルをダウンロード")
    print("   3. モデルの動作確認")
    
    response = input("\n続行しますか？ (y/N): ")
    if response.lower() != 'y':
        print("❌ キャンセルしました")
        return
    
    # Step 1: v3削除
    if not delete_v3_models():
        return
    
    # Step 2: v2ダウンロード
    if not download_v2_model():
        print("❌ ダウンロードに失敗しました")
        return
    
    # Step 3: 確認
    if not verify_v2_model():
        print("❌ モデルの確認に失敗しました")
        return
    
    print("\n🎉 設定完了！")
    print("💡 Large-v2モデルが使用可能になりました")
    print("🚀 Web版アプリケーションを起動してください:")
    print("   python run.py")

if __name__ == "__main__":
    main()