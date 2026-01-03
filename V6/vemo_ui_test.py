"""
Voice Memo V6 - UI Test Version (No Audio Dependencies)
For testing the UI without requiring audio libraries
"""

import tkinter as tk
from tkinter import ttk, messagebox
import os
import datetime
import json
import sys
import threading
import time

# Mock classes for testing without audio dependencies
class MockVAD:
    def __init__(self, level):
        pass
    
    def is_speech(self, frame, rate):
        return False

class MockWhisperModel:
    def __init__(self, model_size, device="cpu", compute_type="int8"):
        self.model_size = model_size
    
    def transcribe(self, audio, beam_size=5, language=None):
        # Mock transcription result
        class MockSegment:
            def __init__(self, text):
                self.text = text
        
        class MockInfo:
            def __init__(self):
                self.language = 'en'
        
        return [MockSegment("This is a test transcription")], MockInfo()

class MockInputStream:
    def __init__(self, callback, channels, samplerate):
        self.callback = callback
        self.running = False
    
    def start(self):
        self.running = True
        # Simulate audio input with a timer
        self.simulate_audio()
    
    def stop(self):
        self.running = False
    
    def close(self):
        pass
    
    def simulate_audio(self):
        if self.running:
            # Simulate audio data
            import numpy as np
            fake_audio = np.random.random((1024, 1)) * 0.1  # Low level audio
            self.callback(fake_audio, 1024, None, None)
            # Schedule next callback
            threading.Timer(0.1, self.simulate_audio).start()

# Mock sounddevice module
class MockSoundDevice:
    @staticmethod
    def InputStream(callback, channels, samplerate):
        return MockInputStream(callback, channels, samplerate)
    
    @staticmethod
    def query_devices():
        return "Mock audio device list"

# Mock numpy
class MockNumpy:
    @staticmethod
    def random():
        class Random:
            @staticmethod
            def random(shape):
                return [[0.1] * shape[1] for _ in range(shape[0])]
        return Random()
    
    @staticmethod
    def linalg():
        class Linalg:
            @staticmethod
            def norm(data):
                return 5.0  # Mock audio level
        return Linalg()
    
    @staticmethod
    def concatenate(arrays):
        result = []
        for arr in arrays:
            result.extend(arr)
        return result
    
    @staticmethod
    def min(a, b):
        return min(a, b)
    
    @staticmethod
    def max(a, b):
        return max(a, b)

# Replace imports with mocks
import sys
sys.modules['sounddevice'] = MockSoundDevice()
sys.modules['numpy'] = MockNumpy()
sys.modules['webrtcvad'] = type('MockModule', (), {'Vad': MockVAD})()
sys.modules['faster_whisper'] = type('MockModule', (), {'WhisperModel': MockWhisperModel})()

# Now import the main application code
sd = MockSoundDevice()
np = MockNumpy()

# ----------------
# Enhanced Logging System
# ----------------
class DetailedLogger:
    """Comprehensive logging system for voice memo operations"""
    
    def __init__(self, log_dir):
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        self.gui_callback = None
        self.session_log = []
        
    def log(self, level, message, **kwargs):
        """Enhanced logging with GUI callback and session tracking"""
        print(f"[{level}] {message}")
        log_entry = {
            'timestamp': datetime.datetime.now().isoformat(),
            'level': level,
            'message': message,
            **kwargs
        }
        self.session_log.append(log_entry)
        
        if self.gui_callback:
            self.gui_callback(level, message, log_entry)
    
    def save_session_log(self):
        """Save session log as JSON"""
        session_file = os.path.join(
            self.log_dir, 
            f"session_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        with open(session_file, 'w', encoding='utf-8') as f:
            json.dump(self.session_log, f, indent=2, ensure_ascii=False)
        return session_file

# ----------------
# Mock Voice Engine
# ----------------
class MockVoiceEngine:
    """Mock voice processing engine for UI testing"""
    
    def __init__(self, save_dir=None, logger=None):
        self.save_dir = save_dir or os.path.join(os.path.expanduser("~"), "voice_memos")
        self.recordings_dir = os.path.join(self.save_dir, "recordings")
        os.makedirs(self.save_dir, exist_ok=True)
        os.makedirs(self.recordings_dir, exist_ok=True)
        
        self.logger = logger or DetailedLogger(os.path.join(self.save_dir, "logs"))
        
        # Model and language configuration
        self.available_models = ["small", "medium"]
        self.model_size = "small"
        self.current_language = "auto"
        self.available_languages = {
            "auto": "Auto Detect",
            "en": "English",
            "ja": "Japanese", 
            "es": "Spanish",
            "fr": "French",
            "de": "German",
            "it": "Italian",
            "pt": "Portuguese",
            "ru": "Russian",
            "zh": "Chinese",
            "ko": "Korean"
        }
        
        # Load saved preferences
        self.load_preferences()
        
        # Mock state
        self.model = None
        self.model_loading = False
        self.running = False
        self.stream = None
        
        # Statistics
        self.stats = {
            'sessions_started': 0,
            'recordings_saved': 0,
            'transcriptions_completed': 0,
            'errors_encountered': 0
        }
        
        # Callbacks for GUI updates
        self.on_speech_start = None
        self.on_speech_end = None
        self.on_transcription = None
        self.on_error = None
        self.on_recording_saved = None
        self.on_audio_level = None
        self.on_state_change = None
        self.on_model_changed = None
        self.on_language_changed = None
        
        self.logger.log('INFO', 'Mock voice engine initialized')
    
    def load_preferences(self):
        """Load model and language preferences from config file"""
        try:
            config_file = os.path.join(self.save_dir, "config.json")
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.model_size = config.get('model_size', 'small')
                    self.current_language = config.get('language', 'auto')
        except Exception as e:
            self.logger.log('WARNING', f'Failed to load preferences: {e}')
            if self.model_size not in self.available_models:
                self.model_size = "small"
    
    def save_preferences(self):
        """Save model and language preferences to config file"""
        try:
            config_file = os.path.join(self.save_dir, "config.json")
            config = {
                'model_size': self.model_size,
                'language': self.current_language
            }
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            self.logger.log('WARNING', f'Failed to save preferences: {e}')
    
    def swap_model(self):
        """Swap to next available model"""
        try:
            current_index = self.available_models.index(self.model_size)
            next_index = (current_index + 1) % len(self.available_models)
            new_model = self.available_models[next_index]
            
            self.logger.log('INFO', f'Swapping model from {self.model_size} to {new_model}')
            
            old_model = self.model_size
            self.model_size = new_model
            
            self.save_preferences()
            
            if self.on_model_changed:
                self.on_model_changed(self.model_size)
            
            return True
            
        except Exception as e:
            self.logger.log('ERROR', f'Failed to swap model: {e}')
            return False
    
    def set_language(self, language_code):
        """Set the language for transcription"""
        if language_code in self.available_languages:
            old_language = self.current_language
            self.current_language = language_code
            
            self.logger.log('INFO', f'Language changed from {old_language} to {language_code}')
            
            self.save_preferences()
            
            if self.on_language_changed:
                self.on_language_changed(self.current_language)
            
            return True
        return False
    
    def start(self):
        """Start the mock voice engine"""
        if self.running:
            return False
        
        try:
            print("DEBUG: Mock voice engine start() called")
            self.running = True
            self.stats['sessions_started'] += 1
            self.logger.log('INFO', 'Starting mock voice engine')
            
            # Create mock stream
            self.stream = MockInputStream(self.mock_audio_callback, 1, 16000)
            self.stream.start()
            
            if self.on_state_change:
                self.on_state_change('listening')
            
            # Simulate some activity after a delay
            threading.Timer(3.0, self.simulate_recording).start()
            
            print("DEBUG: Mock voice engine started successfully")
            return True
        except Exception as e:
            print(f"DEBUG: Exception in mock voice engine start: {e}")
            self.running = False
            self.stats['errors_encountered'] += 1
            self.logger.log('ERROR', f'Failed to start mock voice engine: {e}')
            if self.on_error:
                self.on_error(f"Failed to start voice engine: {e}")
            return False
    
    def mock_audio_callback(self, indata, frames, time_info, status):
        """Mock audio callback"""
        if not self.running:
            return
        
        # Simulate audio level
        audio_level = 15.0  # Mock level
        
        if self.on_audio_level:
            self.on_audio_level(audio_level)
    
    def simulate_recording(self):
        """Simulate a recording session"""
        if not self.running:
            return
        
        # Simulate speech detection
        if self.on_speech_start:
            self.on_speech_start()
        if self.on_state_change:
            self.on_state_change('recording')
        
        # Simulate recording for 2 seconds
        threading.Timer(2.0, self.simulate_processing).start()
    
    def simulate_processing(self):
        """Simulate processing"""
        if not self.running:
            return
        
        if self.on_speech_end:
            self.on_speech_end()
        if self.on_state_change:
            self.on_state_change('processing')
        
        # Simulate transcription
        threading.Timer(1.0, self.simulate_transcription_complete).start()
    
    def simulate_transcription_complete(self):
        """Simulate transcription completion"""
        if not self.running:
            return
        
        # Create mock files
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Create mock WAV file (empty)
        wav_file = os.path.join(self.recordings_dir, f"{timestamp}.wav")
        with open(wav_file, 'wb') as f:
            f.write(b'mock wav data')
        
        # Create mock TXT file
        txt_file = os.path.join(self.recordings_dir, f"{timestamp}.txt")
        with open(txt_file, 'w', encoding='utf-8') as f:
            f.write("This is a mock transcription for testing the UI.")
        
        self.stats['recordings_saved'] += 1
        self.stats['transcriptions_completed'] += 1
        
        if self.on_transcription:
            self.on_transcription("This is a mock transcription for testing the UI.", wav_file)
        
        if self.on_state_change:
            self.on_state_change('listening')
        
        # Schedule next recording simulation
        threading.Timer(5.0, self.simulate_recording).start()
    
    def stop(self):
        """Stop the mock voice engine"""
        self.logger.log('INFO', 'Stopping mock voice engine')
        self.running = False
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        
        if self.on_state_change:
            self.on_state_change('idle')

# Import the UI components from the original file
# (Copy the UI classes here)

class FixedPositionStatusComponent:
    """Fixed position status bar with clear button, language, status, swap, and model"""
    
    def __init__(self, parent, voice_engine=None):
        self.parent = parent
        self.voice_engine = voice_engine
        
        # Main frame with fixed height
        self.frame = ttk.Frame(parent)
        self.frame.pack(fill='x', pady=5)
        self.frame.pack_propagate(False)
        
        # CLEAR button (left-most)
        self.clear_btn = ttk.Button(
            self.frame, 
            text="CLEAR", 
            command=self.clear_all,
            width=8
        )
        self.clear_btn.pack(side='left', padx=5)
        
        # Language selector
        self.lang_frame = ttk.Frame(self.frame)
        self.lang_frame.pack(side='left', padx=10)
        
        ttk.Label(self.lang_frame, text="Lang:").pack(side='left')
        self.language_var = tk.StringVar(value="auto")
        self.language_combo = ttk.Combobox(
            self.lang_frame, 
            textvariable=self.language_var,
            values=list(self.get_language_options().keys()),
            state="readonly",
            width=6
        )
        self.language_combo.pack(side='left', padx=2)
        self.language_combo.bind('<<ComboboxSelected>>', self.on_language_changed)
        
        # Status text (center, flexible)
        self.status_frame = ttk.Frame(self.frame)
        self.status_frame.pack(side='left', fill='x', expand=True, padx=10)
        
        self.status_var = tk.StringVar(value="Ready")
        self.status_label = ttk.Label(
            self.status_frame, 
            textvariable=self.status_var, 
            font=('Arial', 11, 'bold'),
            anchor='center'
        )
        self.status_label.pack(fill='x')
        
        # SWAP button (right side)
        self.swap_btn = ttk.Button(
            self.frame, 
            text="SWAP", 
            command=self.swap_model,
            width=6
        )
        self.swap_btn.pack(side='right', padx=2)
        
        # Model detail (right-most)
        self.model_frame = ttk.Frame(self.frame)
        self.model_frame.pack(side='right', padx=5)
        
        ttk.Label(self.model_frame, text="Model:").pack(side='left')
        self.model_var = tk.StringVar(value="small")
        self.model_label = ttk.Label(
            self.model_frame, 
            textvariable=self.model_var, 
            font=('Arial', 10, 'bold')
        )
        self.model_label.pack(side='left', padx=2)
        
        # Initialize with voice engine settings
        if self.voice_engine:
            self.model_var.set(self.voice_engine.model_size)
            self.language_var.set(self.voice_engine.current_language)
    
    def get_language_options(self):
        """Get available language options"""
        if self.voice_engine:
            return self.voice_engine.available_languages
        return {"auto": "Auto", "en": "EN", "ja": "JA"}
    
    def clear_all(self):
        """Handle clear all button"""
        if hasattr(self, 'main_app') and self.main_app:
            self.main_app.erase_all_recordings()
    
    def swap_model(self):
        """Handle model swap button click"""
        if self.voice_engine:
            success = self.voice_engine.swap_model()
            if success:
                self.model_var.set(self.voice_engine.model_size)
                self.show_swap_feedback()
    
    def show_swap_feedback(self):
        """Show brief feedback when model is swapped"""
        original_text = self.swap_btn.cget('text')
        self.swap_btn.config(text="OK!", state='disabled')
        self.parent.after(1000, lambda: self.swap_btn.config(text=original_text, state='normal'))
    
    def on_language_changed(self, event=None):
        """Handle language selection change"""
        if self.voice_engine:
            new_language = self.language_var.get()
            self.voice_engine.set_language(new_language)
    
    def update_status(self, status):
        """Update status text"""
        self.status_var.set(status)
    
    def update_model_display(self, model_name):
        """Update model display when changed"""
        self.model_var.set(model_name)
    
    def update_language_display(self, language_code):
        """Update language display when changed"""
        self.language_var.set(language_code)


class SmartphoneVolumeIndicator:
    """Smartphone-style volume indicator with smooth animations"""
    
    def __init__(self, parent):
        self.parent = parent
        
        # Fixed height frame for volume indicator
        self.frame = ttk.Frame(parent)
        self.frame.pack(fill='x', pady=10)
        self.frame.pack_propagate(False)
        
        # Canvas for the volume dot with smartphone styling
        self.canvas = tk.Canvas(
            self.frame, 
            height=80, 
            bg='#FAFAFA', 
            highlightthickness=0,
            relief='flat'
        )
        self.canvas.pack(fill='x', padx=20)
        
        # Calculate center position
        self.center_x = 350
        self.center_y = 40
        
        # Create the volume dot with glow effect
        self.dot_size = 20
        self.max_dot_size = 40
        self.min_dot_size = 15
        
        # Create glow effect (outer circle)
        self.glow = self.canvas.create_oval(
            self.center_x - self.dot_size - 5, self.center_y - self.dot_size - 5,
            self.center_x + self.dot_size + 5, self.center_y + self.dot_size + 5,
            fill='', outline='#E0E0E0', width=2, state='hidden'
        )
        
        # Main dot
        self.dot = self.canvas.create_oval(
            self.center_x - self.dot_size, self.center_y - self.dot_size,
            self.center_x + self.dot_size, self.center_y + self.dot_size,
            fill='#757575', outline='#424242', width=2
        )
        
        # Bind canvas resize to update center
        self.canvas.bind('<Configure>', self.on_canvas_resize)
        
        # Animation state
        self.current_state = 'idle'
        self.current_level = 0
        self.animation_job = None
        self.breathing_phase = 0
        
    def on_canvas_resize(self, event):
        """Update center position when canvas is resized"""
        self.center_x = event.width // 2
        self.update_dot_position()
    
    def update_dot_position(self):
        """Update dot position based on current size and center"""
        # Main dot
        self.canvas.coords(
            self.dot,
            self.center_x - self.dot_size, self.center_y - self.dot_size,
            self.center_x + self.dot_size, self.center_y + self.dot_size
        )
        
        # Glow effect
        glow_size = self.dot_size + 8
        self.canvas.coords(
            self.glow,
            self.center_x - glow_size, self.center_y - glow_size,
            self.center_x + glow_size, self.center_y + glow_size
        )
    
    def update_volume(self, level):
        """Update volume level with smooth animation"""
        self.current_level = level
        
        # Calculate target dot size
        size_range = self.max_dot_size - self.min_dot_size
        target_size = self.min_dot_size + (level / 100.0) * size_range
        
        # Smooth size transition
        self.animate_to_size(target_size)
    
    def animate_to_size(self, target_size):
        """Smoothly animate dot to target size"""
        current_size = self.dot_size
        diff = target_size - current_size
        
        if abs(diff) > 1:
            self.dot_size = current_size + (diff * 0.3)
            self.update_dot_position()
            
            if self.animation_job:
                self.parent.after_cancel(self.animation_job)
            self.animation_job = self.parent.after(16, lambda: self.animate_to_size(target_size))
        else:
            self.dot_size = target_size
            self.update_dot_position()
    
    def update_state(self, state):
        """Update state with smartphone-style colors and effects"""
        self.current_state = state
        
        # Material Design colors
        colors = {
            'idle': {'fill': '#757575', 'outline': '#424242', 'glow': '#E0E0E0'},
            'listening': {'fill': '#4CAF50', 'outline': '#388E3C', 'glow': '#C8E6C9'},
            'recording': {'fill': '#F44336', 'outline': '#D32F2F', 'glow': '#FFCDD2'},
            'processing': {'fill': '#FF9800', 'outline': '#F57C00', 'glow': '#FFE0B2'}
        }
        
        color_set = colors.get(state, colors['idle'])
        
        # Update colors
        self.canvas.itemconfig(self.dot, fill=color_set['fill'], outline=color_set['outline'])
        self.canvas.itemconfig(self.glow, outline=color_set['glow'])
        
        # Show/hide glow and start animations based on state
        if state in ['listening', 'recording']:
            self.canvas.itemconfig(self.glow, state='normal')
            self.start_breathing_animation()
        else:
            self.canvas.itemconfig(self.glow, state='hidden')
            self.stop_breathing_animation()
    
    def start_breathing_animation(self):
        """Start smartphone-style breathing animation"""
        if self.animation_job:
            self.parent.after_cancel(self.animation_job)
        self.breathing_phase = 0
        self.breathing_animation()
    
    def stop_breathing_animation(self):
        """Stop breathing animation"""
        if self.animation_job:
            self.parent.after_cancel(self.animation_job)
            self.animation_job = None
    
    def breathing_animation(self):
        """Smooth breathing animation"""
        import math
        
        self.breathing_phase += 0.1
        
        # Calculate breathing scale
        scale = 1.0 + 0.1 * math.sin(self.breathing_phase)
        
        # Apply breathing to glow
        glow_size = (self.dot_size + 8) * scale
        self.canvas.coords(
            self.glow,
            self.center_x - glow_size, self.center_y - glow_size,
            self.center_x + glow_size, self.center_y + glow_size
        )
        
        # Also apply subtle breathing to main dot
        dot_scale = 1.0 + 0.05 * math.sin(self.breathing_phase)
        breathing_dot_size = self.dot_size * dot_scale
        self.canvas.coords(
            self.dot,
            self.center_x - breathing_dot_size, self.center_y - breathing_dot_size,
            self.center_x + breathing_dot_size, self.center_y + breathing_dot_size
        )
        
        # Schedule next frame
        self.animation_job = self.parent.after(16, self.breathing_animation)


class SmartphoneStyleTransactionViewer:
    """Smartphone-style card-based transaction viewer"""
    
    def __init__(self, parent):
        self.parent = parent
        self.frame = ttk.Frame(parent)
        
        # Header with title and refresh icon
        self.header_frame = ttk.Frame(self.frame)
        self.header_frame.pack(fill='x', padx=16, pady=(16, 8))
        
        # Title with emoji
        self.title_label = ttk.Label(
            self.header_frame, 
            text="📝 Recent Transcriptions", 
            font=('Arial', 14, 'bold')
        )
        self.title_label.pack(side='left')
        
        # Refresh button
        self.refresh_btn = ttk.Button(
            self.header_frame, 
            text="⟲", 
            command=self.refresh_cards,
            width=3
        )
        self.refresh_btn.pack(side='right')
        
        # Scrollable frame for cards
        self.setup_scrollable_area()
        
        # Store data
        self.recordings_dir = None
        self.transactions = []
        self.card_frames = []
        
    def setup_scrollable_area(self):
        """Setup scrollable area for transaction cards"""
        self.canvas_frame = ttk.Frame(self.frame)
        self.canvas_frame.pack(fill='both', expand=True, padx=16, pady=8)
        
        self.canvas = tk.Canvas(self.canvas_frame, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self.canvas_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        
    def create_transaction_card(self, time_str, preview_text, txt_filename, index):
        """Create a smartphone-style card for a transaction"""
        card_frame = ttk.Frame(self.scrollable_frame, relief='solid', borderwidth=1)
        card_frame.pack(fill='x', pady=4, ipady=8, ipadx=12)
        
        content_frame = ttk.Frame(card_frame)
        content_frame.pack(fill='x')
        
        # Time label
        time_label = ttk.Label(
            content_frame, 
            text=time_str, 
            font=('Arial', 10, 'bold'),
            foreground='#757575'
        )
        time_label.pack(side='left', anchor='nw')
        
        # Copy button
        copy_btn = ttk.Button(
            content_frame, 
            text="📋", 
            command=lambda: self.copy_transaction_text(txt_filename),
            width=3
        )
        copy_btn.pack(side='right', padx=(8, 0))
        
        # Preview text
        preview_frame = ttk.Frame(content_frame)
        preview_frame.pack(fill='x', padx=(8, 8))
        
        if len(preview_text) > 50:
            display_text = preview_text[:47] + "..."
        else:
            display_text = preview_text
        
        preview_label = ttk.Label(
            preview_frame, 
            text=display_text, 
            font=('Arial', 11),
            foreground='#212121',
            wraplength=400
        )
        preview_label.pack(fill='x')
        
        # Store reference
        self.card_frames.append({
            'frame': card_frame,
            'txt_filename': txt_filename,
            'preview_text': preview_text
        })
        
        # Add hover effect
        self.add_card_hover_effect(card_frame)
        
    def add_card_hover_effect(self, card_frame):
        """Add hover effect to card"""
        def on_enter(event):
            card_frame.configure(relief='raised', borderwidth=2)
        
        def on_leave(event):
            card_frame.configure(relief='solid', borderwidth=1)
        
        card_frame.bind("<Enter>", on_enter)
        card_frame.bind("<Leave>", on_leave)
        
        for child in card_frame.winfo_children():
            child.bind("<Enter>", on_enter)
            child.bind("<Leave>", on_leave)
    
    def copy_transaction_text(self, txt_filename):
        """Copy transaction text to clipboard"""
        try:
            if not self.recordings_dir:
                return
                
            txt_filepath = os.path.join(self.recordings_dir, txt_filename)
            if os.path.exists(txt_filepath):
                with open(txt_filepath, 'r', encoding='utf-8') as f:
                    text = f.read().strip()
                    
                # Copy to clipboard
                self.parent.clipboard_clear()
                self.parent.clipboard_append(text)
                
                # Show feedback
                self.show_copy_feedback(text)
                
        except Exception as e:
            messagebox.showerror("Copy Error", f"Failed to copy: {e}")
    
    def show_copy_feedback(self, text):
        """Show smartphone-style copy feedback"""
        toast = tk.Toplevel(self.parent)
        toast.title("")
        toast.geometry("300x80")
        toast.transient(self.parent)
        toast.grab_set()
        toast.configure(bg='#323232')
        toast.overrideredirect(True)
        
        # Center the toast
        toast.update_idletasks()
        x = (toast.winfo_screenwidth() // 2) - (300 // 2)
        y = (toast.winfo_screenheight() // 2) - (80 // 2)
        toast.geometry(f"300x80+{x}+{y}")
        
        toast_label = tk.Label(
            toast, 
            text="📋 Copied to clipboard!", 
            font=('Arial', 12),
            bg='#323232',
            fg='white',
            pady=20
        )
        toast_label.pack(fill='both', expand=True)
        
        toast.after(2000, toast.destroy)
    
    def set_recordings_dir(self, recordings_dir):
        """Set recordings directory and load transactions"""
        self.recordings_dir = recordings_dir
        self.load_recent_transactions()
    
    def load_recent_transactions(self):
        """Load recent transactions and create cards"""
        if not self.recordings_dir or not os.path.exists(self.recordings_dir):
            return
            
        try:
            txt_files = []
            for filename in os.listdir(self.recordings_dir):
                if filename.endswith('.txt'):
                    filepath = os.path.join(self.recordings_dir, filename)
                    stat = os.stat(filepath)
                    
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            preview_text = f.read().strip()
                    except:
                        preview_text = "[Could not read file]"
                    
                    txt_files.append({
                        'filename': filename,
                        'filepath': filepath,
                        'modified': datetime.datetime.fromtimestamp(stat.st_mtime),
                        'preview_text': preview_text
                    })
            
            txt_files.sort(key=lambda x: x['modified'], reverse=True)
            self.transactions = txt_files[:5]
            self.refresh_cards()
            
        except Exception as e:
            print(f"Error loading transactions: {e}")
    
    def refresh_cards(self):
        """Refresh the card display"""
        for card_info in self.card_frames:
            card_info['frame'].destroy()
        self.card_frames.clear()
        
        for i, transaction in enumerate(self.transactions):
            timestamp_str = transaction['filename'].replace('.txt', '')
            if '_' in timestamp_str:
                date_part, time_part = timestamp_str.split('_')
                time_str = f"{time_part[:2]}:{time_part[2:4]}:{time_part[4:6]}"
            else:
                time_str = transaction['modified'].strftime('%H:%M:%S')
            
            self.create_transaction_card(
                time_str, 
                transaction['preview_text'], 
                transaction['filename'], 
                i
            )
    
    def add_new_transaction(self, txt_filename):
        """Add new transaction"""
        if not self.recordings_dir:
            return
            
        txt_filepath = os.path.join(self.recordings_dir, txt_filename)
        if os.path.exists(txt_filepath):
            try:
                with open(txt_filepath, 'r', encoding='utf-8') as f:
                    preview_text = f.read().strip()
            except:
                preview_text = "[Could not read file]"
            
            stat = os.stat(txt_filepath)
            new_transaction = {
                'filename': txt_filename,
                'filepath': txt_filepath,
                'modified': datetime.datetime.fromtimestamp(stat.st_mtime),
                'preview_text': preview_text
            }
            
            self.transactions.insert(0, new_transaction)
            self.transactions = self.transactions[:5]
            self.refresh_cards()
    
    def clear_all_transactions(self):
        """Clear all transactions"""
        self.transactions.clear()
        for card_info in self.card_frames:
            card_info['frame'].destroy()
        self.card_frames.clear()


# ----------------
# Main Application Class
# ----------------

class VoiceMemoApp:
    """Voice Memo Application - UI Test Version"""
    
    def __init__(self):
        print("DEBUG: Initializing VoiceMemoApp (UI Test)...")
        self.root = tk.Tk()
        self.root.title("Voice Memo V6 - UI Test")
        self.root.geometry("700x500")
        self.root.resizable(False, False)
        
        print("DEBUG: Creating mock voice engine...")
        self.voice_engine = MockVoiceEngine()
        self.setup_voice_callbacks()
        
        print("DEBUG: Setting up GUI...")
        self.setup_gui()
        
        print("DEBUG: Auto-starting engine...")
        self.auto_start()
        print("DEBUG: VoiceMemoApp initialization complete")
        
    def setup_voice_callbacks(self):
        """Setup callbacks for voice engine events"""
        self.voice_engine.on_speech_start = self.on_speech_start
        self.voice_engine.on_speech_end = self.on_speech_end
        self.voice_engine.on_transcription = self.on_transcription
        self.voice_engine.on_error = self.on_error
        self.voice_engine.on_recording_saved = self.on_recording_saved
        self.voice_engine.on_audio_level = self.on_audio_level
        self.voice_engine.on_state_change = self.on_state_change
        self.voice_engine.on_model_changed = self.on_model_changed
        self.voice_engine.on_language_changed = self.on_language_changed
        
    def setup_gui(self):
        """Setup the GUI"""
        main_frame = ttk.Frame(self.root, padding="5")
        main_frame.pack(fill='both', expand=True)
        
        # Top status bar
        self.status_component = FixedPositionStatusComponent(main_frame, self.voice_engine)
        self.status_component.main_app = self
        
        # Volume indicator
        self.volume_indicator = SmartphoneVolumeIndicator(main_frame)
        
        # Transaction viewer
        self.transaction_viewer = SmartphoneStyleTransactionViewer(main_frame)
        self.transaction_viewer.frame.pack(fill='both', expand=True, pady=5)
        self.transaction_viewer.set_recordings_dir(self.voice_engine.recordings_dir)
        
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
    def auto_start(self):
        """Auto-start the voice engine"""
        try:
            print("DEBUG: Starting mock voice engine...")
            if self.voice_engine.start():
                self.status_component.update_status("Listening...")
                print("DEBUG: Mock voice engine started successfully")
            else:
                print("DEBUG: Failed to start mock voice engine")
        except Exception as e:
            print(f"DEBUG: Exception in auto_start: {e}")
        
    def erase_all_recordings(self):
        """Erase all recordings and transcriptions"""
        result = messagebox.askyesno(
            "Confirm Clear All", 
            "This will permanently delete ALL recordings and transcriptions.\n\nAre you sure?",
            icon='warning'
        )
        
        if result:
            try:
                was_running = self.voice_engine.running
                if was_running:
                    self.voice_engine.stop()
                
                recordings_dir = self.voice_engine.recordings_dir
                if os.path.exists(recordings_dir):
                    for filename in os.listdir(recordings_dir):
                        filepath = os.path.join(recordings_dir, filename)
                        if os.path.isfile(filepath):
                            os.remove(filepath)
                
                self.transaction_viewer.clear_all_transactions()
                
                if was_running:
                    self.voice_engine.start()
                
                messagebox.showinfo("Clear Complete", "All recordings and transcriptions have been deleted.")
                
            except Exception as e:
                messagebox.showerror("Clear Error", f"Failed to clear files: {e}")
    
    # Voice engine event handlers
    def on_speech_start(self):
        """Handle speech start event"""
        self.root.after(0, lambda: self.status_component.update_status("Recording..."))
        
    def on_speech_end(self):
        """Handle speech end event"""
        self.root.after(0, lambda: self.status_component.update_status("Processing..."))
        
    def on_transcription(self, text, recording_file=None):
        """Handle transcription completion"""
        def update_ui():
            self.status_component.update_status("Listening...")
            if recording_file:
                wav_basename = os.path.basename(recording_file)
                if wav_basename.endswith('.wav'):
                    timestamp = wav_basename.replace('.wav', '')
                    txt_filename = f"{timestamp}.txt"
                    self.transaction_viewer.add_new_transaction(txt_filename)
        
        self.root.after(0, update_ui)
        
    def on_error(self, error_message):
        """Handle error events"""
        def show_error():
            self.status_component.update_status(f"Error: {error_message}")
        
        self.root.after(0, show_error)
        
    def on_recording_saved(self, filepath, filename):
        """Handle recording saved event"""
        pass
        
    def on_audio_level(self, level):
        """Handle audio level updates"""
        self.root.after(0, lambda: self.volume_indicator.update_volume(level))
        
    def on_state_change(self, state):
        """Handle state change events"""
        self.root.after(0, lambda: self.volume_indicator.update_state(state))
    
    def on_model_changed(self, model_name):
        """Handle model change events"""
        self.root.after(0, lambda: self.status_component.update_model_display(model_name))
    
    def on_language_changed(self, language_code):
        """Handle language change events"""
        self.root.after(0, lambda: self.status_component.update_language_display(language_code))
        
    def on_closing(self):
        """Handle application closing"""
        if self.voice_engine.running:
            self.voice_engine.stop()
        self.root.destroy()


def main():
    """Main application entry point - UI Test Version"""
    try:
        print("DEBUG: Starting Voice Memo V6 UI Test...")
        app = VoiceMemoApp()
        print("DEBUG: Starting main loop...")
        app.root.mainloop()
        print("DEBUG: Main loop ended")
    except KeyboardInterrupt:
        print("\nApplication interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"DEBUG: Exception in main: {e}")
        import traceback
        traceback.print_exc()
        messagebox.showerror("Voice Memo", f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()