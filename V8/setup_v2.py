"""
Large-v2モデル自動セットアップ（対話なし）
"""

import os
import shutil
import platform
from pathlib import Path
from faster_whisper import WhisperModel

def get_cache_dir():
    cache_dir = Path.home() / ".cache" / "huggingface" / "hub"
    return cache_dir

def format_size(size_bytes):
    if size_bytes == 0:
        return "0B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    import math
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    s = round(size_bytes / p, 2)
    return f"{s} {size_names[i]}"

def get_directory_size(path):
    total_size = 0
    try:
        for file_path in path.rglob("*"):
            if file_path.is_file():
                total_size += file_path.stat().st_size
    except PermissionError:
        pass
    return total_size

def main():
    print("🎙️ Large-v2モデル自動セットアップ")
    print("=" * 50)
    
    # 1. 既存モデル確認
    cache_dir = get_cache_dir()
    if cache_dir.exists():
        print("📂 既存モデル:")
        for item in cache_dir.iterdir():
            if item.is_dir() and "whisper" in item.name.lower():
                size = get_directory_size(item)
                print(f"   {item.name}: {format_size(size)}")
                
                # v3があれば削除
                if "large-v3" in item.name:
                    print(f"🗑️ 削除中: {item.name}")
                    try:
                        shutil.rmtree(item)
                        print("✅ 削除完了")
                    except Exception as e:
                        print(f"❌ 削除失敗: {e}")
    
    # 2. Large-v2ダウンロード
    print("\n📥 Large-v2ダウンロード開始...")
    try:
        model = WhisperModel("large-v2", device="cpu", compute_type="int8")
        print("✅ ダウンロード完了！")
        del model
    except Exception as e:
        print(f"❌ エラー: {e}")
        return
    
    # 3. 確認
    print("\n🔍 最終確認:")
    for item in cache_dir.iterdir():
        if item.is_dir() and "large-v2" in item.name:
            size = get_directory_size(item)
            print(f"✅ {item.name}: {format_size(size)}")
    
    print("\n🎉 セットアップ完了！")
    print("🚀 python run.py でアプリを起動してください")

if __name__ == "__main__":
    main()