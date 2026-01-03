"""
invisible_voice_memo.py
完全自動・不可視 音声メモアプリ（Windows想定）
UIなし / 常駐 / 自動保存
"""

import time, threading, datetime, os, sys
import sounddevice as sd
import numpy as np
import webrtcvad
from faster_whisper import WhisperModel # <-- Add this import

# ----------------
# Config
# ----------------
SAMPLE_RATE = 16000
FRAME_MS = 30
THRESHOLD = 0.01
SILENCE_LIMIT = 15

SAVE_DIR = os.environ.get('VOICE_MEMO_SAVE_DIR', os.path.join(os.path.expanduser("~"), "voice_memos"))
os.makedirs(SAVE_DIR, exist_ok=True)

vad = webrtcvad.Vad(2)

# Initialize faster-whisper model globally
# Using "tiny" model for initial setup, on CPU.
# Adjust model size and device as needed.
model_size = "tiny"
# The model is downloaded automatically the first time it is loaded
model = WhisperModel(model_size, device="cpu", compute_type="int8") # <-- Initialize model

# ----------------
# ASR Stub (差し替えポイント)
# ----------------
def asr_process(audio):
    # Transcribe the audio segment
    # faster-whisper expects the audio input to be a float32 numpy array
    # sounddevice's indata is already float32
    segments, info = model.transcribe(audio, beam_size=5) # Assuming audio is already a numpy array of appropriate format
    
    transcribed_text = ""
    for segment in segments:
        transcribed_text += segment.text
        
    if not transcribed_text.strip(): # If transcription is empty
        return "（音声メモ）無音または認識できませんでした" # Return a message for no recognized speech
    
    return transcribed_text.strip()

# ----------------
# Storage
# ----------------
def store_text(text):
    date = datetime.date.today().isoformat()
    path = os.path.join(SAVE_DIR, f"{date}.md")
    ts = datetime.datetime.now().strftime('%H:%M:%S')
    with open(path, 'a', encoding='utf-8') as f:
        f.write(f"""### {ts}
{text}

""")

# ----------------
# Audio Callback
# ----------------
buffer = []
speech_active = False
silence = 0
VAD_FRAME_SIZE = int(SAMPLE_RATE * (FRAME_MS / 1000)) # Calculate VAD frame size in samples


def audio_callback(indata, frames, time_info, status):
    global buffer, speech_active, silence

    # Ensure indata is mono and 16-bit PCM
    mono_audio = indata[:, 0]
    pcm_data = (mono_audio * 32768).astype('int16').tobytes()

    is_speech_in_this_chunk = False
    
    # Iterate through the incoming audio data in chunks suitable for webrtcvad
    for i in range(0, len(mono_audio), VAD_FRAME_SIZE):
        frame_samples = mono_audio[i : i + VAD_FRAME_SIZE]
        
        if len(frame_samples) == VAD_FRAME_SIZE: # Only process full frames
            frame_pcm = (frame_samples * 32768).astype('int16').tobytes()
            if vad.is_speech(frame_pcm, SAMPLE_RATE):
                is_speech_in_this_chunk = True
                break # If any part of this sounddevice chunk is speech, mark it as speech

    if is_speech_in_this_chunk: # Use the aggregate speech status for the whole sounddevice chunk
        speech_active = True
        silence = 0
        buffer.append(indata.copy()) # Keep appending original indata to buffer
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
