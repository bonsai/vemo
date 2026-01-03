"""
voice_memo_unified.py
Unified Voice Memo Application - GUI + Background Engine in One File
Combines the GUI manager with the invisible voice memo functionality
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import threading
import datetime
import time
import sounddevice as sd
import numpy as np
import webrtcvad
from faster_whisper import WhisperModel

# ----------------
# Voice Engine Configuration
# ----------------
SAMPLE_RATE = 16000
FRAME_MS = 30
THRESHOLD = 0.01
SILENCE_LIMIT = 15

class VoiceEngine:
    """Background voice processing engine"""
    
    def __init__(self, save_dir=None):
        self.save_dir = save_dir or os.path.join(os.path.expanduser("~"), "voice_memos")
        os.makedirs(self.save_dir, exist_ok=True)
        
        # Voice Activity Detection
        self.vad = webrtcvad.Vad(2)
        
        # Initialize faster-whisper model
        self.model_size = "tiny"
        self.model = None
        self.model_loading = False
        
        # Audio processing state
        self.buffer = []
        self.speech_active = False
        self.silence = 0
        self.vad_frame_size = int(SAMPLE_RATE * (FRAME_MS / 1000))
        
        # Control flags
        self.running = False
        self.stream = None
        
        # Callbacks for GUI updates
        self.on_speech_start = None
        self.on_speech_end = None
        self.on_transcription = None
        self.on_error = None
    
    def load_model(self):
        """Load the Whisper model in a separate thread"""
        if self.model is None and not self.model_loading:
            self.model_loading = True
            def _load():
                try:
                    self.model = WhisperModel(self.model_size, device="cpu", compute_type="int8")
                    self.model_loading = False
                    if self.on_transcription:
                        self.on_transcription("Model loaded successfully")
                except Exception as e:
                    self.model_loading = False
                    if self.on_error:
                        self.on_error(f"Failed to load model: {e}")
            
            threading.Thread(target=_load, daemon=True).start()
    
    def asr_process(self, audio):
        """Process audio through speech recognition"""
        if self.model is None:
            return "Model not loaded yet"
        
        try:
            # Ensure audio is mono float32
            if len(audio.shape) > 1:
                audio = audio[:, 0]
            
            segments, info = self.model.transcribe(audio, beam_size=5)
            
            transcribed_text = ""
            for segment in segments:
                transcribed_text += segment.text
                
            if not transcribed_text.strip():
                return "（音声メモ）無音または認識できませんでした"
            
            return transcribed_text.strip()
        except Exception as e:
            return f"Transcription error: {e}"
    
    def store_text(self, text):
        """Store transcribed text to markdown file"""
        try:
            date = datetime.date.today().isoformat()
            path = os.path.join(self.save_dir, f"{date}.md")
            ts = datetime.datetime.now().strftime('%H:%M:%S')
            
            with open(path, 'a', encoding='utf-8') as f:
                f.write(f"""### {ts}
{text}

""")
            return True
        except Exception as e:
            if self.on_error:
                self.on_error(f"Failed to save: {e}")
            return False
    
    def audio_callback(self, indata, frames, time_info, status):
        """Audio input callback for real-time processing"""
        if not self.running:
            return
        
        # Ensure indata is mono
        mono_audio = indata[:, 0] if len(indata.shape) > 1 else indata
        
        is_speech_in_this_chunk = False
        
        # Check for speech using VAD
        for i in range(0, len(mono_audio), self.vad_frame_size):
            frame_samples = mono_audio[i : i + self.vad_frame_size]
            
            if len(frame_samples) == self.vad_frame_size:
                frame_pcm = (frame_samples * 32768).astype('int16').tobytes()
                if self.vad.is_speech(frame_pcm, SAMPLE_RATE):
                    is_speech_in_this_chunk = True
                    break
        
        if is_speech_in_this_chunk:
            if not self.speech_active and self.on_speech_start:
                self.on_speech_start()
            
            self.speech_active = True
            self.silence = 0
            self.buffer.append(indata.copy())
        else:
            if self.speech_active:
                self.silence += 1
                if self.silence > SILENCE_LIMIT:
                    self.speech_active = False
                    if self.on_speech_end:
                        self.on_speech_end()
                    
                    # Process the accumulated audio
                    if self.buffer:
                        audio = np.concatenate(self.buffer)
                        self.buffer.clear()
                        threading.Thread(target=self.handle_segment, args=(audio,), daemon=True).start()
    
    def handle_segment(self, audio):
        """Handle a complete speech segment"""
        try:
            text = self.asr_process(audio)
            if self.store_text(text):
                if self.on_transcription:
                    self.on_transcription(text)
        except Exception as e:
            if self.on_error:
                self.on_error(f"Segment processing error: {e}")
    
    def start(self):
        """Start the voice engine"""
        if self.running:
            return False
        
        try:
            self.running = True
            self.stream = sd.InputStream(
                callback=self.audio_callback,
                channels=1,
                samplerate=SAMPLE_RATE
            )
            self.stream.start()
            
            # Load model if not already loaded
            if self.model is None:
                self.load_model()
            
            return True
        except Exception as e:
            self.running = False
            if self.on_error:
                self.on_error(f"Failed to start voice engine: {e}")
            return False
    
    def stop(self):
        """Stop the voice engine"""
        self.running = False
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        
        # Clear any remaining buffer
        self.buffer.clear()
        self.speech_active = False
        self.silence = 0
    
    def set_save_directory(self, save_dir):
        """Update the save directory"""
        self.save_dir = save_dir
        os.makedirs(self.save_dir, exist_ok=True)

# ----------------
# GUI Application
# ----------------
class VoiceMemoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Unified Voice Memo Manager")
        self.root.geometry("900x700")
        
        # Initialize voice engine
        self.voice_engine = VoiceEngine()
        self.voice_engine.on_speech_start = self.on_speech_start
        self.voice_engine.on_speech_end = self.on_speech_end
        self.voice_engine.on_transcription = self.on_transcription
        self.voice_engine.on_error = self.on_error
        
        # GUI state
        self.mic_test_stream = None
        self.current_save_dir = tk.StringVar(value=self.voice_engine.save_dir)
        
        # Status tracking
        self.is_recording = False
        self.transcription_count = 0
        
        self.create_widgets()
        self.load_memo_files()
        
        # Update status periodically
        self.update_status()
    
    def create_widgets(self):
        # --- Status Frame ---
        status_frame = ttk.LabelFrame(self.root, text="Status", padding="10")
        status_frame.pack(pady=5, padx=10, fill="x")
        
        self.status_label = ttk.Label(status_frame, text="Ready", foreground="blue")
        self.status_label.pack(side="left")
        
        self.recording_indicator = ttk.Label(status_frame, text="●", foreground="red", font=("Arial", 16))
        self.recording_indicator.pack(side="right")
        
        # --- Controls Frame ---
        controls_frame = ttk.LabelFrame(self.root, text="Voice Memo Controls", padding="10")
        controls_frame.pack(pady=5, padx=10, fill="x")
        
        # Save Directory
        ttk.Label(controls_frame, text="Save Folder:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.save_dir_entry = ttk.Entry(controls_frame, textvariable=self.current_save_dir, width=60, state="readonly")
        self.save_dir_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        ttk.Button(controls_frame, text="Browse", command=self.browse_save_dir).grid(row=0, column=2, padx=5, pady=5)
        
        # Start/Stop Buttons
        self.start_button = ttk.Button(controls_frame, text="Start Voice Memo", command=self.start_voice_memo)
        self.start_button.grid(row=1, column=0, padx=5, pady=5, sticky="ew")
        self.stop_button = ttk.Button(controls_frame, text="Stop Voice Memo", command=self.stop_voice_memo, state="disabled")
        self.stop_button.grid(row=1, column=1, padx=5, pady=5, sticky="ew")
        
        controls_frame.grid_columnconfigure(1, weight=1)
        
        # --- Microphone Test Frame ---
        mic_frame = ttk.LabelFrame(self.root, text="Microphone Test", padding="10")
        mic_frame.pack(pady=5, padx=10, fill="x")
        
        ttk.Label(mic_frame, text="Mic Level:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.mic_level_bar = ttk.Progressbar(mic_frame, orient="horizontal", length=300, mode="determinate")
        self.mic_level_bar.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        self.mic_test_button = ttk.Button(mic_frame, text="Start Mic Test", command=self.toggle_mic_test)
        self.mic_test_button.grid(row=0, column=2, padx=5, pady=5)
        
        mic_frame.grid_columnconfigure(1, weight=1)
        
        # --- Live Transcription Frame ---
        live_frame = ttk.LabelFrame(self.root, text="Live Transcription", padding="10")
        live_frame.pack(pady=5, padx=10, fill="x")
        
        self.live_text = tk.Text(live_frame, height=4, wrap="word", state="disabled")
        self.live_text.pack(fill="x", padx=5, pady=5)
        
        # --- Saved Memos Frame ---
        memos_frame = ttk.LabelFrame(self.root, text="Saved Memos", padding="10")
        memos_frame.pack(pady=5, padx=10, fill="both", expand=True)
        memos_frame.grid_columnconfigure(0, weight=1)
        memos_frame.grid_rowconfigure(0, weight=1)
        
        self.memo_listbox = tk.Listbox(memos_frame, height=8)
        self.memo_listbox.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        self.memo_listbox.bind("<<ListboxSelect>>", self.display_selected_memo)
        
        memo_scrollbar = ttk.Scrollbar(memos_frame, orient="vertical", command=self.memo_listbox.yview)
        memo_scrollbar.grid(row=0, column=1, sticky="ns")
        self.memo_listbox.config(yscrollcommand=memo_scrollbar.set)
        
        self.memo_content_text = tk.Text(memos_frame, height=8, wrap="word", state="disabled")
        self.memo_content_text.grid(row=1, column=0, columnspan=2, padx=5, pady=5, sticky="nsew")
        
        ttk.Button(memos_frame, text="Refresh Memos", command=self.load_memo_files).grid(row=2, column=0, columnspan=2, pady=5)
    
    def browse_save_dir(self):
        new_dir = filedialog.askdirectory(initialdir=self.current_save_dir.get())
        if new_dir:
            self.current_save_dir.set(new_dir)
            self.voice_engine.set_save_directory(new_dir)
            messagebox.showinfo("Folder Changed", f"Save directory set to: {new_dir}")
            self.load_memo_files()
    
    def start_voice_memo(self):
        if self.voice_engine.start():
            self.start_button.config(state="disabled")
            self.stop_button.config(state="enabled")
            self.status_label.config(text="Voice memo active - Listening...", foreground="green")
        else:
            messagebox.showerror("Error", "Failed to start voice memo engine")
    
    def stop_voice_memo(self):
        self.voice_engine.stop()
        self.start_button.config(state="enabled")
        self.stop_button.config(state="disabled")
        self.status_label.config(text="Voice memo stopped", foreground="blue")
        self.is_recording = False
        self.recording_indicator.config(foreground="gray")
    
    def toggle_mic_test(self):
        if self.mic_test_stream is None:
            self.start_mic_test()
            self.mic_test_button.config(text="Stop Mic Test")
        else:
            self.stop_mic_test()
            self.mic_test_button.config(text="Start Mic Test")
    
    def start_mic_test(self):
        try:
            def mic_callback(indata, frames, time_info, status):
                volume_norm = np.linalg.norm(indata) * 10
                # Clamp to 0-100 range
                volume_norm = min(100, max(0, volume_norm))
                self.root.after(0, lambda: self.mic_level_bar.config(value=volume_norm))
            
            self.mic_test_stream = sd.InputStream(callback=mic_callback, channels=1, samplerate=16000)
            self.mic_test_stream.start()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start mic test: {e}")
            self.mic_test_stream = None
            self.mic_test_button.config(text="Start Mic Test")
    
    def stop_mic_test(self):
        if self.mic_test_stream:
            self.mic_test_stream.stop()
            self.mic_test_stream.close()
            self.mic_test_stream = None
            self.mic_level_bar.config(value=0)
    
    def load_memo_files(self):
        self.memo_listbox.delete(0, tk.END)
        memo_files = []
        try:
            save_dir = self.current_save_dir.get()
            if os.path.exists(save_dir):
                for filename in os.listdir(save_dir):
                    if filename.endswith(".md"):
                        memo_files.append(filename)
                memo_files.sort(reverse=True)  # Show newest first
                for f in memo_files:
                    self.memo_listbox.insert(tk.END, f)
        except Exception as e:
            messagebox.showerror("Error", f"Could not load memo files: {e}")
    
    def display_selected_memo(self, event):
        selected_indices = self.memo_listbox.curselection()
        if not selected_indices:
            return
        
        selected_file_name = self.memo_listbox.get(selected_indices[0])
        file_path = os.path.join(self.current_save_dir.get(), selected_file_name)
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            self.memo_content_text.config(state="normal")
            self.memo_content_text.delete("1.0", tk.END)
            self.memo_content_text.insert(tk.END, content)
            self.memo_content_text.config(state="disabled")
        except Exception as e:
            messagebox.showerror("Error", f"Could not read file: {e}")
    
    def update_status(self):
        """Update status indicators periodically"""
        # Update recording indicator
        if self.is_recording:
            current_color = self.recording_indicator.cget("foreground")
            new_color = "red" if current_color == "gray" else "gray"
            self.recording_indicator.config(foreground=new_color)
        
        # Schedule next update
        self.root.after(500, self.update_status)
    
    # Voice engine callbacks
    def on_speech_start(self):
        self.is_recording = True
        self.root.after(0, lambda: self.status_label.config(text="Recording speech...", foreground="red"))
    
    def on_speech_end(self):
        self.is_recording = False
        self.root.after(0, lambda: self.status_label.config(text="Processing speech...", foreground="orange"))
    
    def on_transcription(self, text):
        self.transcription_count += 1
        
        def update_ui():
            # Update live transcription display
            self.live_text.config(state="normal")
            self.live_text.insert(tk.END, f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {text}\n")
            self.live_text.see(tk.END)
            self.live_text.config(state="disabled")
            
            # Update status
            self.status_label.config(text=f"Listening... ({self.transcription_count} transcriptions)", foreground="green")
            
            # Refresh memo files to show new content
            self.load_memo_files()
        
        self.root.after(0, update_ui)
    
    def on_error(self, error_msg):
        def show_error():
            self.status_label.config(text=f"Error: {error_msg}", foreground="red")
            # Don't show popup for every error to avoid spam
            print(f"Voice Engine Error: {error_msg}")
        
        self.root.after(0, show_error)
    
    def on_closing(self):
        self.voice_engine.stop()
        self.stop_mic_test()
        self.root.destroy()

# ----------------
# Main Application
# ----------------
if __name__ == "__main__":
    root = tk.Tk()
    app = VoiceMemoApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()