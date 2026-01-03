# ==================================================
# Colab: Windows用 PyInstaller ビルドコード生成ノート
# 目的：
#   - Colabでは実行しない
#   - Windows常駐アプリ用の .py ファイルを自動生成する
#   - 生成物を zip でダウンロード → Windowsで PyInstaller
# ==================================================

# ================================
# Cell 0 : Config
# ================================
APP_NAME = "invisible_voice_memo"
OUTPUT_DIR = "/content/generated"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ================================
# Cell 1 : Python Source Template
# ================================
MAIN_PY = f'''"""
{APP_NAME}.py
完全自動・不可視 音声メモアプリ（Windows想定）
UIなし / 常駐 / 自動保存
"""

import time, threading, datetime, os, sys
import sounddevice as sd
import numpy as np
import webrtcvad

# ----------------
# Config
# ----------------
SAMPLE_RATE = 16000
FRAME_MS = 30
THRESHOLD = 0.01
SILENCE_LIMIT = 15

SAVE_DIR = os.path.join(os.path.expanduser("~"), "voice_memos")
os.makedirs(SAVE_DIR, exist_ok=True)

vad = webrtcvad.Vad(2)

# ----------------
# ASR Stub (差し替えポイント)
# ----------------
def asr_process(audio):
    # TODO: faster-whisper に差し替え
    time.sleep(1)
    return "（音声メモ）思考が自動保存されました"

# ----------------
# Storage
# ----------------
def store_text(text):
    date = datetime.date.today().isoformat()
    path = os.path.join(SAVE_DIR, f"{date}.md")
    ts = datetime.datetime.now().strftime('%H:%M:%S')
    with open(path, 'a', encoding='utf-8') as f:
        f.write(f"### {{ts}}\\n{{text}}\\n\\n")

# ----------------
# Audio Callback
# ----------------
buffer = []
speech_active = False
silence = 0


def audio_callback(indata, frames, time_info, status):
    global buffer, speech_active, silence
    pcm = (indata[:,0] * 32768).astype('int16').tobytes()
    is_speech = vad.is_speech(pcm, SAMPLE_RATE)

    if is_speech:
        speech_active = True
        silence = 0
        buffer.append(indata.copy())
    else:
        if speech_active:
            silence += 1
            if silence > SILENCE_LIMIT:
                speech_active = False
                audio = np.concatenate(buffer)
                buffer.clear()
                threading.Thread(target=handle_segment, args=(audio,), daemon=True).start()

# ----------------
# Orchestration
# ----------------
def handle_segment(audio):
    try:
        text = asr_process(audio)
        store_text(text)
    except Exception:
        pass

# ----------------
# Main
# ----------------
def main():
    with sd.InputStream(callback=audio_callback, channels=1, samplerate=SAMPLE_RATE):
        while True:
            time.sleep(1)

if __name__ == '__main__':
    main()
'''

# ================================
# Cell 2 : Write main .py
# ================================
main_path = os.path.join(OUTPUT_DIR, f"{APP_NAME}.py")
with open(main_path, "w", encoding="utf-8") as f:
    f.write(MAIN_PY)

print("Generated:", main_path)

# ================================
# Cell 3 : PyInstaller Build Guide
# ================================
BUILD_TXT = '''Windows側で実行:

pip install pyinstaller sounddevice webrtcvad numpy

pyinstaller --onefile --noconsole invisible_voice_memo.py

※ faster-whisper 導入時はモデル同梱に注意
'''

guide_path = os.path.join(OUTPUT_DIR, "BUILD.txt")
with open(guide_path, "w", encoding="utf-8") as f:
    f.write(BUILD_TXT)

print("Build guide written")

# ================================
# Cell 4 : Zip for Download
# ================================
import shutil
zip_path = "/content/invisible_voice_memo_codegen.zip"
shutil.make_archive(zip_path.replace('.zip',''), 'zip', OUTPUT_DIR)
print("Ready to download:", zip_path)
