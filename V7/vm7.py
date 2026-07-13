"""
Voice Memo V7 - Final Japanese-Supported Version
- English / 日本語 toggle
- Proper Japanese font rendering
- Japan-style time format (HH:MM:SS)
- Clean, minimal, production-ready
Date: January 03, 2026
"""

import tkinter as tk
from tkinter import ttk, messagebox
import os
import threading
import datetime
import sounddevice as sd
import numpy as np
import webrtcvad
from faster_whisper import WhisperModel
import logging
import json
import wave

# ----------------
# Enhanced Logging (File-only)
# ----------------
class DetailedLogger:
    def __init__(self, log_dir):
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        
        self.logger = logging.getLogger('VoiceMemo')
        self.logger.setLevel(logging.DEBUG)
        self.logger.handlers.clear()
        
        log_file = os.path.join(log_dir, f"voice_memo_{datetime.date.today().isoformat()}.log")
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
        ))
        self.logger.addHandler(file_handler)
        
        self.session_log = []
    
    def log(self, level, message, **kwargs):
        entry = {
            'timestamp': datetime.datetime.now().isoformat(),
            'level': level,
            'message': message,
            **kwargs
        }
        self.session_log.append(entry)
        getattr(self.logger, level.lower())(message)


# ----------------
# Voice Engine
# ----------------
class EnhancedVoiceEngine:
    def __init__(self):
        self.save_dir = os.path.join(os.path.expanduser("~"), "voice_memos")
        self.recordings_dir = os.path.join(self.save_dir, "recordings")
        os.makedirs(self.save_dir, exist_ok=True)
        os.makedirs(self.recordings_dir, exist_ok=True)
        
        self.logger = DetailedLogger(os.path.join(self.save_dir, "logs"))
        
        self.vad = webrtcvad.Vad(1)
        self.available_models = ["large-v2"]
        self.model_size = "large-v2"
        self.current_language = "auto"
        
        self.load_preferences()
        
        self.model = None
        self.model_loading = False
        self.current_recording = []
        self.buffer = []
        self.speech_active = False
        self.silence = 0
        self.vad_frame_size = int(16000 * 0.03)
        
        self.running = False
        self.stream = None
        
        self.on_speech_start = None
        self.on_speech_end = None
        self.on_transcription = None
        self.on_audio_level = None
        self.on_state_change = None
        self.on_model_changed = None
        self.on_language_changed = None
        
        self.logger.log('INFO', 'Engine initialized')
    
    def load_preferences(self):
        try:
            path = os.path.join(self.save_dir, "config.json")
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    cfg = json.load(f)
                    self.model_size = cfg.get("model_size", "small")
                    self.current_language = cfg.get("language", "auto")
        except: pass
    
    def save_preferences(self):
        try:
            cfg = {"model_size": self.model_size, "language": self.current_language}
            with open(os.path.join(self.save_dir, "config.json"), 'w', encoding='utf-8') as f:
                json.dump(cfg, f, indent=2, ensure_ascii=False)
        except: pass
    
    def swap_model(self):
        idx = self.available_models.index(self.model_size)
        self.model_size = self.available_models[(idx + 1) % len(self.available_models)]
        self.model = None
        self.save_preferences()
        if self.on_model_changed: self.on_model_changed(self.model_size)
        if self.running: self.load_model()
    
    def set_language(self, lang):
        self.current_language = lang
        self.save_preferences()
        if self.on_language_changed: self.on_language_changed(lang)
    
    def load_model(self):
        if self.model or self.model_loading: return
        self.model_loading = True
        def _load():
            try:
                self.model = WhisperModel(self.model_size, device="cpu", compute_type="int8")
                self.model_loading = False
            except Exception as e:
                self.model_loading = False
                self.logger.log('ERROR', f'Model load error: {e}')
        threading.Thread(target=_load, daemon=True).start()
    
    def save_recording(self, audio):
        ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        path = os.path.join(self.recordings_dir, f"{ts}.wav")
        audio = audio[:, 0] if len(audio.shape) > 1 else audio
        audio_int16 = (audio * 32767).astype(np.int16)
        with wave.open(path, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(16000)
            wf.writeframes(audio_int16.tobytes())
        return path, ts
    
    def save_text(self, text, ts):
        path = os.path.join(self.recordings_dir, f"{ts}.txt")
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text.strip())
    
    def transcribe(self, audio):
        if not self.model: 
            return None  # モデルロード中は何も返さない
        try:
            audio = audio[:, 0] if len(audio.shape) > 1 else audio
            lang = None if self.current_language == "auto" else self.current_language
            segments, _ = self.model.transcribe(audio, language=lang, beam_size=5)
            return "".join(s.text for s in segments).strip() or "（無音）"
        except Exception as e:
            return f"[Error: {e}]"
    
    def audio_callback(self, indata, frames, time, status):
        mono = indata[:, 0] if len(indata.shape) > 1 else indata.flatten()
        level = np.linalg.norm(mono) * 10
        if self.on_audio_level: self.on_audio_level(min(100, max(0, level)))
        
        self.current_recording.append(indata.copy())
        
        is_speech = False
        for i in range(0, len(mono), self.vad_frame_size):
            frame = mono[i:i+self.vad_frame_size]
            if len(frame) < self.vad_frame_size: break
            if self.vad.is_speech((frame * 32768).astype(np.int16).tobytes(), 16000):
                is_speech = True
                break
        
        if is_speech or level > 8:
            if not self.speech_active:
                if self.on_speech_start: self.on_speech_start()
                if self.on_state_change: self.on_state_change('recording')
            self.speech_active = True
            self.silence = 0
            self.buffer.append(indata.copy())
        else:
            if self.speech_active:
                self.silence += 1
                if self.silence > 10:
                    self.speech_active = False
                    if self.on_speech_end: self.on_speech_end()
                    if self.on_state_change: self.on_state_change('processing')
                    if self.buffer:
                        audio_full = np.concatenate(self.current_recording)
                        audio_seg = np.concatenate(self.buffer)
                        self.buffer.clear()
                        threading.Thread(target=self.process_segment, args=(audio_seg, audio_full), daemon=True).start()
    
    def process_segment(self, seg_audio, full_audio):
        rec_path, ts = self.save_recording(full_audio)
        text = self.transcribe(seg_audio)
        
        # モデルロード中やエラーの場合はトランザクションに保存しない
        if text and not text.startswith('[') and text != "（無音）":
            self.save_text(text, ts)
            if self.on_transcription: self.on_transcription(text, ts)
        
        if self.on_state_change: self.on_state_change('listening')
    
    def start(self):
        if self.running: return
        try:
            self.running = True
            self.stream = sd.InputStream(callback=self.audio_callback, channels=1, samplerate=16000)
            self.stream.start()
            self.load_model()
            if self.on_state_change: self.on_state_change('listening')
        except Exception as e:
            self.logger.log('ERROR', f'Start failed: {e}')
    
    def stop(self):
        self.running = False
        if self.stream:
            self.stream.stop()
            self.stream.close()
        self.buffer.clear()
        self.current_recording.clear()


# ----------------
# UI Components
# ----------------
class StatusBar:
    def __init__(self, parent, engine, app):
        self.engine = engine
        self.app = app
        frame = ttk.Frame(parent)
        frame.pack(fill='x', pady=10)
        
        ttk.Button(frame, text="CLEAR ALL", command=app.erase_all).pack(side='left', padx=10)
        
        # Language Toggle Button
        self.lang_btn = ttk.Button(frame, text="日本語", command=self.toggle_lang)
        self.lang_btn.pack(side='left', padx=5)
        self.is_japanese = False
        
        self.status_var = tk.StringVar(value="Listening...")
        ttk.Label(frame, textvariable=self.status_var, font=('Segoe UI', 13, 'bold')).pack(side='left', expand=True)
        
        self.model_var = tk.StringVar(value=engine.model_size)
        ttk.Label(frame, text="Model:", font=('Segoe UI', 11)).pack(side='right', padx=5)
        ttk.Label(frame, textvariable=self.model_var, font=('Segoe UI', 11, 'bold')).pack(side='right')
        ttk.Button(frame, text="SWAP", command=engine.swap_model).pack(side='right', padx=10)
        
        engine.on_model_changed = lambda m: self.model_var.set(m)
    
    def toggle_lang(self):
        self.is_japanese = not self.is_japanese
        if self.is_japanese:
            self.lang_btn.config(text="English")
            self.app.set_language("ja")
            self.status_var.set("処理中..." if self.status_var.get() == "Processing..." else "待機中...")
        else:
            self.lang_btn.config(text="日本語")
            self.app.set_language("en")
            self.status_var.set("Processing..." if self.status_var.get() == "処理中..." else "Listening...")
    
    def update_status(self, text):
        self.status_var.set(text)


class VolumeDot:
    def __init__(self, parent):
        canvas = tk.Canvas(parent, height=120, bg='#f8f9fa', highlightthickness=0)
        canvas.pack(fill='x', pady=15)
        self.canvas = canvas
        self.center_x = 360
        self.center_y = 60
        self.size = 20
        
        self.glow = canvas.create_oval(0,0,0,0, outline='#e0e0e0', width=8, state='hidden')
        self.dot = canvas.create_oval(0,0,0,0, fill='#757575', outline='#424242', width=3)
        
        canvas.bind('<Configure>', lambda e: self.update_center(e.width))
    
    def update_center(self, width):
        self.center_x = width // 2
        self.redraw()
    
    def redraw(self):
        x, y, s = self.center_x, self.center_y, self.size
        self.canvas.coords(self.dot, x-s, y-s, x+s, y+s)
        self.canvas.coords(self.glow, x-s-15, y-s-15, x+s+15, y+s+15)
    
    def update_level(self, level):
        target = 20 + (level / 100) * 30
        if abs(self.size - target) > 0.5:
            self.size += (target - self.size) * 0.25
            self.redraw()
            self.canvas.after(20, lambda: self.update_level(level))
        else:
            self.size = target
            self.redraw()
    
    def update_state(self, state):
        colors = {
            'listening': ('#4CAF50', '#388E3C', '#C8E6C9'),
            'recording': ('#F44336', '#D32F2F', '#FFCDD2'),
            'processing': ('#FF9800', '#F57C00', '#FFE0B2'),
            'idle': ('#757575', '#424242', '#e0e0e0')
        }
        fill, outline, glow = colors.get(state, colors['idle'])
        self.canvas.itemconfig(self.dot, fill=fill, outline=outline)
        self.canvas.itemconfig(self.glow, outline=glow, state='normal' if state != 'idle' else 'hidden')


class TransactionList:
    def __init__(self, parent, recordings_dir):
        header = ttk.Label(parent, text="Recent Transcriptions", font=('Segoe UI', 14, 'bold'))
        header.pack(pady=(20,10))
        
        canvas_frame = ttk.Frame(parent)
        canvas_frame.pack(fill='both', expand=True, padx=20)
        canvas = tk.Canvas(canvas_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(canvas_frame, orient='vertical', command=canvas.yview)
        self.inner = ttk.Frame(canvas)
        
        self.inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0,0), window=self.inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        self.recordings_dir = recordings_dir
        self.cards = []
        self.load()
    
    def load(self):
        if not os.path.exists(self.recordings_dir): return
        files = [f for f in os.listdir(self.recordings_dir) if f.endswith('.txt')]
        files.sort(reverse=True)
        for f in files[:5]:
            self.add_card(f)
    
    def add_card(self, txt_file):
        try:
            path = os.path.join(self.recordings_dir, txt_file)
            with open(path, 'r', encoding='utf-8') as f:
                text = f.read().strip()
            
            # 日本時間表示: 14:30:45
            time_str = f"{txt_file[9:11]}:{txt_file[11:13]}:{txt_file[13:15]}"
            
            card = ttk.Frame(self.inner, relief='solid', borderwidth=1)
            card.pack(fill='x', pady=6, padx=10, ipady=8)
            
            ttk.Label(card, text=time_str, font=('Segoe UI', 10), foreground='#555').pack(side='left', padx=10)
            ttk.Button(card, text="Copy", command=lambda p=path: self.copy(p)).pack(side='right', padx=10)
            
            preview = text if len(text) <= 80 else text[:77] + "..."
            ttk.Label(card, text=preview, font=('Segoe UI', 11), anchor='w', justify='left').pack(side='left', fill='x', expand=True, padx=10)
            
            self.cards.append(card)
        except: pass
    
    def copy(self, path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                text = f.read()
            self.inner.winfo_toplevel().clipboard_clear()
            self.inner.winfo_toplevel().clipboard_append(text)
            
            toast = tk.Toplevel()
            toast.overrideredirect(True)
            toast.geometry("280x60")
            toast.attributes('-topmost', True)
            w, h = toast.winfo_screenwidth(), toast.winfo_screenheight()
            toast.geometry(f"+{(w-280)//2}+{(h-200)}")
            toast.configure(bg='#333333')
            tk.Label(toast, text="Copied to clipboard!", fg='white', bg='#333333', font=('Segoe UI', 12)).pack(pady=20)
            toast.after(1500, toast.destroy)
        except: pass
    
    def add_new(self, timestamp):
        txt_file = f"{timestamp[:8]}_{timestamp[8:]}.txt"
        self.add_card(txt_file)
        if len(self.cards) > 5:
            self.cards[0].destroy()
            self.cards.pop(0)
    
    def clear(self):
        for c in self.cards:
            c.destroy()
        self.cards.clear()


# ----------------
# Main App
# ----------------
class VoiceMemoApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Voice Memo V7")
        self.root.geometry("760x620")
        self.root.resizable(False, False)
        self.root.configure(bg='#f8f9fa')
        
        # 日本語フォント対応（Windows/macOS/Linux共通）
        default_font = ('Segoe UI', 11)
        jp_font = ('Yu Gothic', 11) if os.name == 'nt' else ('Hiragino Sans', 11)
        self.root.option_add("*Font", jp_font if os.name == 'nt' else default_font)
        
        self.engine = EnhancedVoiceEngine()
        
        main = ttk.Frame(self.root)
        main.pack(fill='both', expand=True)
        
        self.status = StatusBar(main, self.engine, self)
        self.dot = VolumeDot(main)
        self.list = TransactionList(main, self.engine.recordings_dir)
        
        self.engine.on_speech_start = lambda: self.status.update_status("Recording...")
        self.engine.on_speech_end = lambda: self.status.update_status("Processing...")
        self.engine.on_transcription = lambda text, ts: self.list.add_new(ts)
        self.engine.on_audio_level = self.dot.update_level
        self.engine.on_state_change = self.dot.update_state
        
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.engine.start()
    
    def set_language(self, lang_code):
        self.engine.set_language("ja" if lang_code == "ja" else "en")
    
    def erase_all(self):
        if messagebox.askyesno("Clear All", "本当にすべての録音と文字起こしを削除しますか？"):
            try:
                self.engine.stop()
                for f in os.listdir(self.engine.recordings_dir):
                    os.remove(os.path.join(self.engine.recordings_dir, f))
                self.list.clear()
                self.engine.start()
                messagebox.showinfo("完了", "すべて削除しました")
            except Exception as e:
                messagebox.showerror("エラー", str(e))
    
    def close(self):
        self.engine.stop()
        self.root.destroy()


if __name__ == "__main__":
    VoiceMemoApp().root.mainloop()