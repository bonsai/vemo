"""
Voice Memo V5 - Redesigned UI Implementation
Based on V5 UI Redesign Specifications

Key Features:
1. Unified Status Component (status + mic level + big red dot)
2. Automatic Control Engine (no manual buttons, sound-based operation)
3. Unified File Viewer (WAV + JSON merged)
4. Integrated Log Display (collapsible)
5. Minimal user intervention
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
import logging
import json
import wave
import tempfile
import sys
from pathlib import Path

# Windows-compatible imports
try:
    import fcntl
    HAS_FCNTL = True
except ImportError:
    HAS_FCNTL = False
    try:
        import msvcrt
        HAS_MSVCRT = True
    except ImportError:
        HAS_MSVCRT = False

# ----------------
# Single Instance Lock (from V4)
# ----------------
class SingleInstance:
    """Ensure only one instance of the application runs - Windows compatible"""
    
    def __init__(self, lockfile):
        self.lockfile = lockfile
        self.fp = None
        
    def __enter__(self):
        try:
            if os.path.exists(self.lockfile):
                try:
                    with open(self.lockfile, 'r') as f:
                        pid = int(f.read().strip())
                    
                    if sys.platform == 'win32':
                        import subprocess
                        try:
                            subprocess.check_output(['tasklist', '/FI', f'PID eq {pid}'], 
                                                   stderr=subprocess.DEVNULL)
                            raise RuntimeError("Another instance is already running")
                        except subprocess.CalledProcessError:
                            os.unlink(self.lockfile)
                    else:
                        try:
                            os.kill(pid, 0)
                            raise RuntimeError("Another instance is already running")
                        except OSError:
                            os.unlink(self.lockfile)
                except (ValueError, FileNotFoundError):
                    pass
            
            self.fp = open(self.lockfile, 'w')
            
            if sys.platform == 'win32' and HAS_MSVCRT:
                try:
                    msvcrt.locking(self.fp.fileno(), msvcrt.LK_NBLCK, 1)
                except IOError:
                    raise RuntimeError("Another instance is already running")
            elif HAS_FCNTL:
                fcntl.lockf(self.fp, fcntl.LOCK_EX | fcntl.LOCK_NB)
            
            self.fp.write(str(os.getpid()))
            self.fp.flush()
            return self
        except (IOError, RuntimeError):
            if self.fp:
                self.fp.close()
            raise RuntimeError("Another instance is already running")
    
    def __exit__(self, type, value, traceback):
        if self.fp:
            try:
                if sys.platform != 'win32' and HAS_FCNTL:
                    fcntl.lockf(self.fp, fcntl.LOCK_UN)
                elif sys.platform == 'win32' and HAS_MSVCRT:
                    try:
                        msvcrt.locking(self.fp.fileno(), msvcrt.LK_UNLCK, 1)
                    except:
                        pass
                
                self.fp.close()
                try:
                    os.unlink(self.lockfile)
                except:
                    pass
            except:
                pass

# ----------------
# Enhanced Logging System (from V4)
# ----------------
class DetailedLogger:
    """Comprehensive logging system for voice memo operations"""
    
    def __init__(self, log_dir):
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        
        self.logger = logging.getLogger('VoiceMemo')
        self.logger.setLevel(logging.DEBUG)
        
        log_file = os.path.join(log_dir, f"voice_memo_{datetime.date.today().isoformat()}.log")
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        self.gui_callback = None
        self.session_log = []
        
    def log(self, level, message, **kwargs):
        """Enhanced logging with GUI callback and session tracking"""
        log_entry = {
            'timestamp': datetime.datetime.now().isoformat(),
            'level': level,
            'message': message,
            **kwargs
        }
        self.session_log.append(log_entry)
        
        getattr(self.logger, level.lower())(message)
        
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
# Enhanced Voice Engine with Auto-Operation (from V4 + modifications)
# ----------------
class EnhancedVoiceEngine:
    """Enhanced voice processing engine with automatic operation"""
    
    def __init__(self, save_dir=None, logger=None):
        self.save_dir = save_dir or os.path.join(os.path.expanduser("~"), "voice_memos")
        self.recordings_dir = os.path.join(self.save_dir, "recordings")
        os.makedirs(self.save_dir, exist_ok=True)
        os.makedirs(self.recordings_dir, exist_ok=True)
        
        self.logger = logger or DetailedLogger(os.path.join(self.save_dir, "logs"))
        
        # Voice Activity Detection
        self.vad = webrtcvad.Vad(1)
        
        # Model and language configuration
        self.available_models = ["small", "medium", "large"]  # small, medium, large
        self.model_size = "small"  # Default to small model
        self.current_language = "auto"  # Default to auto-detect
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
        
        # Initialize faster-whisper model
        self.model = None
        self.model_loading = False
        
        # Audio processing state
        self.buffer = []
        self.speech_active = False
        self.silence = 0
        self.vad_frame_size = int(16000 * (30 / 1000))
        
        # Recording state
        self.current_recording = []
        self.recording_start_time = None
        
        # Control flags
        self.running = False
        self.stream = None
        
        # Auto-operation parameters
        self.auto_start_threshold = 8.0
        self.auto_stop_timeout = 30.0
        self.last_activity_time = datetime.datetime.now()
        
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
        self.on_state_change = None  # New callback for state changes
        self.on_model_changed = None  # New callback for model changes
        self.on_language_changed = None  # New callback for language changes
        
        self.logger.log('INFO', 'Voice engine initialized with auto-operation', 
                       save_dir=self.save_dir, recordings_dir=self.recordings_dir,
                       model=self.model_size, language=self.current_language)
    
    def load_preferences(self):
        """Load model and language preferences from config file"""
        try:
            config_file = os.path.join(self.save_dir, "config.json")
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.model_size = config.get('model_size', 'tiny')
                    self.current_language = config.get('language', 'auto')
        except Exception as e:
            self.logger.log('WARNING', f'Failed to load preferences: {e}')
            # Ensure model is valid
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
            
            # Update model size
            old_model = self.model_size
            self.model_size = new_model
            
            # Clear current model to force reload
            self.model = None
            
            # Save preference
            self.save_preferences()
            
            # Notify GUI
            if self.on_model_changed:
                self.on_model_changed(self.model_size)
            
            # Reload model if engine is running
            if self.running:
                self.load_model()
            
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
            
            # Save preference
            self.save_preferences()
            
            # Notify GUI
            if self.on_language_changed:
                self.on_language_changed(self.current_language)
            
            return True
        return False
    
    def get_model_info(self):
        """Get current model information"""
        model_sizes = {
            'small': '~244MB',
            'medium': '~769MB',
            'large': '~1550MB'
        }
        return {
            'name': self.model_size,
            'size': model_sizes.get(self.model_size, 'Unknown'),
            'loaded': self.model is not None,
            'loading': self.model_loading
        }
    
    def load_model(self):
        """Load the Whisper model in a separate thread"""
        if self.model is None and not self.model_loading:
            self.model_loading = True
            self.logger.log('INFO', 'Starting model load')
            
            def _load():
                try:
                    self.model = WhisperModel(self.model_size, device="cpu", compute_type="int8")
                    self.model_loading = False
                    self.logger.log('INFO', 'Model loaded successfully', model_size=self.model_size)
                    if self.on_transcription:
                        self.on_transcription("Model loaded successfully")
                except Exception as e:
                    self.model_loading = False
                    self.stats['errors_encountered'] += 1
                    self.logger.log('ERROR', f'Failed to load model: {e}')
                    if self.on_error:
                        self.on_error(f"Failed to load model: {e}")
            
            threading.Thread(target=_load, daemon=True).start()
    
    def save_recording(self, audio_data, filename_prefix="recording"):
        """Save raw audio recording as WAV file with timestamp-based naming"""
        try:
            if hasattr(self, 'recording_start_time') and self.recording_start_time:
                timestamp = self.recording_start_time.strftime('%Y%m%d_%H%M%S')
            else:
                timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            
            filename = f"{timestamp}.wav"
            filepath = os.path.join(self.recordings_dir, filename)
            
            if len(audio_data.shape) > 1:
                audio_data = audio_data[:, 0]
            
            if len(audio_data) == 0:
                self.logger.log('WARNING', 'Empty audio data, skipping save')
                return None, None
            
            audio_16bit = (audio_data * 32767).astype(np.int16)
            
            with wave.open(filepath, 'wb') as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(16000)
                wav_file.writeframes(audio_16bit.tobytes())
            
            self.stats['recordings_saved'] += 1
            self.logger.log('INFO', f'Recording saved: {filename}', 
                           filepath=filepath, duration_seconds=len(audio_data)/16000)
            
            if self.on_recording_saved:
                self.on_recording_saved(filepath, filename)
            
            return filepath, timestamp
        except Exception as e:
            self.stats['errors_encountered'] += 1
            self.logger.log('ERROR', f'Failed to save recording: {e}')
            return None, None
    
    def save_transaction_text(self, text, timestamp):
        """Save transaction as simple text file with timestamp name"""
        try:
            txt_filename = f"{timestamp}.txt"
            txt_filepath = os.path.join(self.recordings_dir, txt_filename)
            
            # Save just the transcribed text
            with open(txt_filepath, 'w', encoding='utf-8') as f:
                f.write(text)
            
            self.logger.log('INFO', f'Transaction text saved: {txt_filename}', 
                           txt_path=txt_filepath, text_length=len(text))
            
            return txt_filepath
            
        except Exception as e:
            self.logger.log('ERROR', f'Failed to save transaction text: {e}')
            return None
    
    def asr_process(self, audio):
        """Process audio through speech recognition with language support"""
        if self.model is None:
            return "Model not loaded yet"
        
        try:
            self.logger.log('DEBUG', 'Starting transcription', 
                           audio_length=len(audio), audio_shape=audio.shape,
                           model=self.model_size, language=self.current_language)
            
            if len(audio.shape) > 1:
                audio = audio[:, 0]
            
            # Set language parameter for transcription
            language_param = None if self.current_language == "auto" else self.current_language
            
            segments, info = self.model.transcribe(
                audio, 
                beam_size=5,
                language=language_param
            )
            
            transcribed_text = ""
            segment_count = 0
            for segment in segments:
                transcribed_text += segment.text
                segment_count += 1
            
            if not transcribed_text.strip():
                result = "（音声メモ）無音または認識できませんでした"
            else:
                result = transcribed_text.strip()
            
            self.stats['transcriptions_completed'] += 1
            self.logger.log('INFO', 'Transcription completed', 
                           text=result[:50] + "..." if len(result) > 50 else result, 
                           segments=segment_count,
                           detected_language=getattr(info, 'language', 'unknown'))
            
            return result
        except Exception as e:
            self.stats['errors_encountered'] += 1
            self.logger.log('ERROR', f'Transcription error: {e}')
            return f"Transcription error: {e}"
    
    def store_text(self, text, recording_file=None):
        """Store transcribed text to markdown file with metadata"""
        try:
            date = datetime.date.today().isoformat()
            path = os.path.join(self.save_dir, f"{date}.md")
            ts = datetime.datetime.now().strftime('%H:%M:%S')
            
            metadata = {
                'timestamp': datetime.datetime.now().isoformat(),
                'text': text,
                'recording_file': recording_file,
                'model_size': self.model_size
            }
            
            with open(path, 'a', encoding='utf-8') as f:
                f.write(f"""### {ts}
{text}

""")
                if recording_file:
                    f.write(f"*Recording: {os.path.basename(recording_file)}*\n\n")
            
            metadata_file = os.path.join(self.save_dir, f"{date}_metadata.json")
            metadata_list = []
            if os.path.exists(metadata_file):
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    metadata_list = json.load(f)
            
            metadata_list.append(metadata)
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(metadata_list, f, indent=2, ensure_ascii=False)
            
            self.logger.log('INFO', 'Text stored successfully', 
                           file=path, metadata_file=metadata_file)
            return True
        except Exception as e:
            self.stats['errors_encountered'] += 1
            self.logger.log('ERROR', f'Failed to save text: {e}')
            return False
    
    def audio_callback(self, indata, frames, time_info, status):
        """Enhanced audio input callback with automatic operation"""
        if not self.running:
            return
        
        # Calculate audio level for continuous monitoring
        mono_audio = indata[:, 0] if len(indata.shape) > 1 else indata
        audio_level = np.linalg.norm(mono_audio) * 10
        audio_level = min(100, max(0, audio_level))
        
        # Send level to GUI callback
        if self.on_audio_level:
            self.on_audio_level(audio_level)
        
        # Always add to current recording buffer when running
        self.current_recording.append(indata.copy())
        
        is_speech_in_this_chunk = False
        
        # Check for speech using VAD with better error handling
        try:
            for i in range(0, len(mono_audio), self.vad_frame_size):
                frame_samples = mono_audio[i : i + self.vad_frame_size]
                
                if len(frame_samples) == self.vad_frame_size:
                    frame_pcm = (frame_samples * 32768).astype('int16').tobytes()
                    if self.vad.is_speech(frame_pcm, 16000):
                        is_speech_in_this_chunk = True
                        break
        except Exception as e:
            self.logger.log('ERROR', f'VAD processing error: {e}')
            if audio_level > 10:
                is_speech_in_this_chunk = True
        
        # Auto-operation: trigger on audio level
        if audio_level > self.auto_start_threshold:
            is_speech_in_this_chunk = True
            self.last_activity_time = datetime.datetime.now()
        
        if is_speech_in_this_chunk:
            if not self.speech_active:
                self.recording_start_time = datetime.datetime.now()
                self.logger.log('INFO', f'Auto-start: Speech detected - Audio level: {audio_level:.2f}')
                if self.on_speech_start:
                    self.on_speech_start()
                if self.on_state_change:
                    self.on_state_change('recording')
            
            self.speech_active = True
            self.silence = 0
            self.buffer.append(indata.copy())
        else:
            if self.speech_active:
                self.silence += 1
                if self.silence > 10:  # Auto-stop after silence
                    self.speech_active = False
                    duration = (datetime.datetime.now() - self.recording_start_time).total_seconds()
                    self.logger.log('INFO', f'Auto-stop: Speech ended - Duration: {duration:.2f}s')
                    
                    if self.on_speech_end:
                        self.on_speech_end()
                    if self.on_state_change:
                        self.on_state_change('processing')
                    
                    # Process the accumulated audio
                    if self.buffer and len(self.buffer) > 0:
                        try:
                            audio = np.concatenate(self.buffer)
                            recording_audio = audio.copy()
                            self.buffer.clear()
                            
                            threading.Thread(
                                target=self.handle_segment, 
                                args=(audio, recording_audio), 
                                daemon=True
                            ).start()
                        except Exception as e:
                            self.logger.log('ERROR', f'Audio processing error: {e}')
                            self.buffer.clear()
    
    def handle_segment(self, audio, recording_audio):
        """Handle a complete speech segment with recording and text transaction"""
        try:
            self.logger.log('INFO', f'Processing speech segment - Audio shape: {audio.shape}')
            
            # Always save the recording first
            recording_file, timestamp = self.save_recording(recording_audio)
            
            # Then try transcription
            try:
                text = self.asr_process(audio)
                self.logger.log('INFO', f'Transcription completed: {text[:50]}...' if len(text) > 50 else text)
            except Exception as e:
                self.logger.log('ERROR', f'Transcription failed: {e}')
                text = f"[Transcription failed: {e}]"
            
            # Save transaction as simple text file with same timestamp
            if recording_file and timestamp:
                txt_file = self.save_transaction_text(text, timestamp)
            
            # Also store in markdown for backward compatibility
            if self.store_text(text, recording_file):
                if self.on_transcription:
                    self.on_transcription(text, recording_file)
            
            # Return to listening state
            if self.on_state_change:
                self.on_state_change('listening')
            
        except Exception as e:
            self.stats['errors_encountered'] += 1
            self.logger.log('ERROR', f'Segment processing error: {e}')
            if self.on_error:
                self.on_error(f"Segment processing error: {e}")
    
    def start(self):
        """Start the voice engine"""
        if self.running:
            return False
        
        try:
            print("DEBUG: Voice engine start() called")
            self.running = True
            self.stats['sessions_started'] += 1
            self.logger.log('INFO', 'Starting voice engine session with auto-operation')
            
            print("DEBUG: Creating audio stream...")
            # List available audio devices for debugging
            try:
                import sounddevice as sd
                print("DEBUG: Available audio devices:")
                print(sd.query_devices())
            except Exception as e:
                print(f"DEBUG: Could not query audio devices: {e}")
            
            self.stream = sd.InputStream(
                callback=self.audio_callback,
                channels=1,
                samplerate=16000
            )
            print("DEBUG: Starting audio stream...")
            self.stream.start()
            print("DEBUG: Audio stream started successfully")
            
            # Load model if not already loaded
            if self.model is None:
                print("DEBUG: Loading model...")
                self.load_model()
            
            if self.on_state_change:
                self.on_state_change('listening')
            
            print("DEBUG: Voice engine started successfully")
            return True
        except Exception as e:
            print(f"DEBUG: Exception in voice engine start: {e}")
            import traceback
            traceback.print_exc()
            self.running = False
            self.stats['errors_encountered'] += 1
            self.logger.log('ERROR', f'Failed to start voice engine: {e}')
            if self.on_error:
                self.on_error(f"Failed to start voice engine: {e}")
            return False
    
    def stop(self):
        """Stop the voice engine"""
        self.logger.log('INFO', 'Stopping voice engine', stats=self.stats)
        self.running = False
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        
        self.buffer.clear()
        self.current_recording.clear()
        self.speech_active = False
        self.silence = 0
        
        if self.on_state_change:
            self.on_state_change('idle')
    
    def get_recordings_list(self):
        """Get list of saved recordings"""
        recordings = []
        try:
            for filename in os.listdir(self.recordings_dir):
                if filename.endswith('.wav'):
                    filepath = os.path.join(self.recordings_dir, filename)
                    stat = os.stat(filepath)
                    recordings.append({
                        'filename': filename,
                        'filepath': filepath,
                        'size': stat.st_size,
                        'modified': datetime.datetime.fromtimestamp(stat.st_mtime)
                    })
            recordings.sort(key=lambda x: x['modified'], reverse=True)
        except Exception as e:
            self.logger.log('ERROR', f'Failed to list recordings: {e}')
        
        return recordings

# ----------------
# V5 UI Components - Unified and Simplified
# ----------------

class FixedPositionStatusComponent:
    """Fixed position status bar with clear button, language, status, swap, and model"""
    
    def __init__(self, parent, voice_engine=None):
        self.parent = parent
        self.voice_engine = voice_engine
        
        # Main frame with fixed height
        self.frame = ttk.Frame(parent)
        self.frame.pack(fill='x', pady=5)
        self.frame.pack_propagate(False)  # Prevent resizing
        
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
        """Handle clear all button - delegate to main app"""
        if hasattr(self, 'main_app') and self.main_app:
            self.main_app.erase_all_recordings()
        else:
            # Fallback: try to find the app instance
            app_widget = self.parent
            while app_widget and not hasattr(app_widget, 'erase_all_recordings'):
                app_widget = getattr(app_widget, 'master', None)
            
            if app_widget and hasattr(app_widget, 'erase_all_recordings'):
                app_widget.erase_all_recordings()
    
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
        self.center_x = 350  # Will be updated on canvas configure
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
        
        # Calculate target dot size (smartphone-style scaling)
        size_range = self.max_dot_size - self.min_dot_size
        target_size = self.min_dot_size + (level / 100.0) * size_range
        
        # Smooth size transition
        self.animate_to_size(target_size)
    
    def animate_to_size(self, target_size):
        """Smoothly animate dot to target size"""
        current_size = self.dot_size
        diff = target_size - current_size
        
        if abs(diff) > 1:
            # Smooth transition
            self.dot_size = current_size + (diff * 0.3)  # 30% of difference per frame
            self.update_dot_position()
            
            # Schedule next frame
            if self.animation_job:
                self.parent.after_cancel(self.animation_job)
            self.animation_job = self.parent.after(16, lambda: self.animate_to_size(target_size))  # ~60fps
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
        
        # Update colors with smooth transition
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
        """Smooth breathing animation like smartphone notifications"""
        import math
        
        # Breathing effect parameters
        self.breathing_phase += 0.1  # Speed of breathing
        
        # Calculate breathing scale (0.9 to 1.1)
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
        
        # Schedule next frame (smooth 60fps animation)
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
        
        # Refresh button (optional)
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
        # Create canvas and scrollbar for scrolling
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
        # Card frame with padding and styling
        card_frame = ttk.Frame(self.scrollable_frame, relief='solid', borderwidth=1)
        card_frame.pack(fill='x', pady=4, ipady=8, ipadx=12)
        
        # Configure card styling (simulate material design)
        card_frame.configure(style='Card.TFrame')
        
        # Content frame
        content_frame = ttk.Frame(card_frame)
        content_frame.pack(fill='x')
        
        # Time label (left side)
        time_label = ttk.Label(
            content_frame, 
            text=time_str, 
            font=('Arial', 10, 'bold'),
            foreground='#757575'
        )
        time_label.pack(side='left', anchor='nw')
        
        # Copy button (right side) - using emoji
        copy_btn = ttk.Button(
            content_frame, 
            text="📋", 
            command=lambda: self.copy_transaction_text(txt_filename),
            width=3
        )
        copy_btn.pack(side='right', padx=(8, 0))
        
        # Preview text (center, wrapping)
        preview_frame = ttk.Frame(content_frame)
        preview_frame.pack(fill='x', padx=(8, 8))
        
        # Truncate text for preview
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
        
        # Add hover effect (simulate with bind)
        self.add_card_hover_effect(card_frame)
        
    def add_card_hover_effect(self, card_frame):
        """Add hover effect to card"""
        def on_enter(event):
            card_frame.configure(relief='raised', borderwidth=2)
        
        def on_leave(event):
            card_frame.configure(relief='solid', borderwidth=1)
        
        card_frame.bind("<Enter>", on_enter)
        card_frame.bind("<Leave>", on_leave)
        
        # Bind to all child widgets too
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
                
                # Show mobile-style feedback
                self.show_copy_feedback(text)
                
        except Exception as e:
            messagebox.showerror("Copy Error", f"Failed to copy: {e}")
    
    def show_copy_feedback(self, text):
        """Show smartphone-style copy feedback"""
        # Create toast-like notification
        toast = tk.Toplevel(self.parent)
        toast.title("")
        toast.geometry("300x80")
        toast.transient(self.parent)
        toast.grab_set()
        toast.configure(bg='#323232')
        
        # Remove window decorations for toast effect
        toast.overrideredirect(True)
        
        # Center the toast
        toast.update_idletasks()
        x = (toast.winfo_screenwidth() // 2) - (300 // 2)
        y = (toast.winfo_screenheight() // 2) - (80 // 2)
        toast.geometry(f"300x80+{x}+{y}")
        
        # Toast content
        toast_label = tk.Label(
            toast, 
            text="📋 Copied to clipboard!", 
            font=('Arial', 12),
            bg='#323232',
            fg='white',
            pady=20
        )
        toast_label.pack(fill='both', expand=True)
        
        # Auto-close after 2 seconds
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
            # Get all TXT files
            txt_files = []
            for filename in os.listdir(self.recordings_dir):
                if filename.endswith('.txt'):
                    filepath = os.path.join(self.recordings_dir, filename)
                    stat = os.stat(filepath)
                    
                    # Read preview text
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
            
            # Sort by modification time, newest first
            txt_files.sort(key=lambda x: x['modified'], reverse=True)
            
            # Keep only last 5
            self.transactions = txt_files[:5]
            self.refresh_cards()
            
        except Exception as e:
            print(f"Error loading transactions: {e}")
    
    def refresh_cards(self):
        """Refresh the card display"""
        # Clear existing cards
        for card_info in self.card_frames:
            card_info['frame'].destroy()
        self.card_frames.clear()
        
        # Create new cards
        for i, transaction in enumerate(self.transactions):
            # Extract time from filename
            timestamp_str = transaction['filename'].replace('.txt', '')
            if '_' in timestamp_str:
                date_part, time_part = timestamp_str.split('_')
                time_str = f"{time_part[:2]}:{time_part[2:4]}:{time_part[4:6]}"
            else:
                time_str = transaction['modified'].strftime('%H:%M:%S')
            
            # Create card
            self.create_transaction_card(
                time_str, 
                transaction['preview_text'], 
                transaction['filename'], 
                i
            )
    
    def add_new_transaction(self, txt_filename):
        """Add new transaction (called when recording completes)"""
        if not self.recordings_dir:
            return
            
        txt_filepath = os.path.join(self.recordings_dir, txt_filename)
        if os.path.exists(txt_filepath):
            # Read the new file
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
            
            # Add to beginning
            self.transactions.insert(0, new_transaction)
            
            # Keep only 5
            self.transactions = self.transactions[:5]
            
            # Refresh display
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
    """Voice Memo Application with Fixed Position UI"""
    
    def __init__(self):
        print("DEBUG: Initializing VoiceMemoApp...")
        self.root = tk.Tk()
        self.root.title("Voice Memo V6 - Fixed Layout")
        self.root.geometry("700x500")
        self.root.resizable(False, False)  # Fixed size window
        
        print("DEBUG: Creating voice engine...")
        # Initialize voice engine
        self.voice_engine = EnhancedVoiceEngine()
        self.setup_voice_callbacks()
        
        print("DEBUG: Setting up GUI...")
        # Setup GUI
        self.setup_gui()
        
        print("DEBUG: Auto-starting engine...")
        # Auto-start the engine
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
        """Setup the fixed position GUI"""
        # Main container with padding
        main_frame = ttk.Frame(self.root, padding="5")
        main_frame.pack(fill='both', expand=True)
        
        # Top status bar (fixed position elements)
        self.status_component = FixedPositionStatusComponent(main_frame, self.voice_engine)
        # Store reference to main app for CLEAR button
        self.status_component.main_app = self
        
        # Volume indicator (smartphone-style dot with animations)
        self.volume_indicator = SmartphoneVolumeIndicator(main_frame)
        
        # Transaction viewer (smartphone-style cards)
        self.transaction_viewer = SmartphoneStyleTransactionViewer(main_frame)
        self.transaction_viewer.frame.pack(fill='both', expand=True, pady=5)
        self.transaction_viewer.set_recordings_dir(self.voice_engine.recordings_dir)
        
        # Setup window close handler
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
    def auto_start(self):
        """Auto-start the voice engine"""
        try:
            print("DEBUG: Starting voice engine...")
            if self.voice_engine.start():
                self.status_component.update_status("Listening...")
                self.voice_engine.logger.log('INFO', 'Auto-started voice engine')
                print("DEBUG: Voice engine started successfully")
            else:
                print("DEBUG: Failed to start voice engine")
        except Exception as e:
            print(f"DEBUG: Exception in auto_start: {e}")
            import traceback
            traceback.print_exc()
        
    def erase_all_recordings(self):
        """Erase all recordings and transcriptions"""
        result = messagebox.askyesno(
            "Confirm Clear All", 
            "This will permanently delete ALL recordings and transcriptions.\n\nAre you sure?",
            icon='warning'
        )
        
        if result:
            try:
                # Stop engine temporarily
                was_running = self.voice_engine.running
                if was_running:
                    self.voice_engine.stop()
                
                # Delete all files in recordings directory
                recordings_dir = self.voice_engine.recordings_dir
                if os.path.exists(recordings_dir):
                    for filename in os.listdir(recordings_dir):
                        filepath = os.path.join(recordings_dir, filename)
                        if os.path.isfile(filepath):
                            os.remove(filepath)
                
                # Clear transaction viewer
                self.transaction_viewer.clear_all_transactions()
                
                # Restart engine if it was running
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
            # Find the corresponding TXT file and add to transaction viewer
            if recording_file:
                # Extract timestamp from WAV filename to find TXT file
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
        # Transaction viewer will be updated when transcription completes
        pass
        
    def on_audio_level(self, level):
        """Handle audio level updates - update volume dot size"""
        self.root.after(0, lambda: self.volume_indicator.update_volume(level))
        
    def on_state_change(self, state):
        """Handle state change events - update volume dot color"""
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


# ----------------
# Application Entry Point
# ----------------

def main():
    """Main application entry point - Multiple instances allowed"""
    try:
        print("DEBUG: Starting Voice Memo V6...")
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
      