"""
voice_memo_v3.py
Enhanced Voice Memo Application V3
Features:
- Single instance enforcement
- Recording file display
- STT memo display
- Detailed logging system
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
    # Windows alternative
    try:
        import msvcrt
        HAS_MSVCRT = True
    except ImportError:
        HAS_MSVCRT = False

# ----------------
# Single Instance Lock
# ----------------
class SingleInstance:
    """Ensure only one instance of the application runs - Windows compatible"""
    
    def __init__(self, lockfile):
        self.lockfile = lockfile
        self.fp = None
        
    def __enter__(self):
        try:
            # Check if lockfile already exists and is valid
            if os.path.exists(self.lockfile):
                try:
                    with open(self.lockfile, 'r') as f:
                        pid = int(f.read().strip())
                    
                    # Check if process is still running (Windows compatible)
                    if sys.platform == 'win32':
                        import subprocess
                        try:
                            subprocess.check_output(['tasklist', '/FI', f'PID eq {pid}'], 
                                                   stderr=subprocess.DEVNULL)
                            # Process exists, another instance is running
                            raise RuntimeError("Another instance is already running")
                        except subprocess.CalledProcessError:
                            # Process doesn't exist, remove stale lockfile
                            os.unlink(self.lockfile)
                    else:
                        # Unix/Linux process check
                        try:
                            os.kill(pid, 0)
                            raise RuntimeError("Another instance is already running")
                        except OSError:
                            # Process doesn't exist, remove stale lockfile
                            os.unlink(self.lockfile)
                except (ValueError, FileNotFoundError):
                    # Invalid or missing lockfile, continue
                    pass
            
            # Create new lockfile
            self.fp = open(self.lockfile, 'w')
            
            # Platform-specific locking
            if sys.platform == 'win32' and HAS_MSVCRT:
                try:
                    msvcrt.locking(self.fp.fileno(), msvcrt.LK_NBLCK, 1)
                except IOError:
                    raise RuntimeError("Another instance is already running")
            elif HAS_FCNTL:
                fcntl.lockf(self.fp, fcntl.LOCK_EX | fcntl.LOCK_NB)
            # If no locking available, rely on PID check above
            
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
                # Platform-specific unlocking
                if sys.platform != 'win32' and HAS_FCNTL:
                    fcntl.lockf(self.fp, fcntl.LOCK_UN)
                elif sys.platform == 'win32' and HAS_MSVCRT:
                    try:
                        msvcrt.locking(self.fp.fileno(), msvcrt.LK_UNLCK, 1)
                    except:
                        pass  # Ignore unlock errors on Windows
                
                self.fp.close()
                
                # Remove lockfile
                try:
                    os.unlink(self.lockfile)
                except:
                    pass  # Ignore cleanup errors
            except:
                pass

# ----------------
# Enhanced Logging System
# ----------------
class DetailedLogger:
    """Comprehensive logging system for voice memo operations"""
    
    def __init__(self, log_dir):
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        
        # Setup main logger
        self.logger = logging.getLogger('VoiceMemo')
        self.logger.setLevel(logging.DEBUG)
        
        # File handler for detailed logs
        log_file = os.path.join(log_dir, f"voice_memo_{datetime.date.today().isoformat()}.log")
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        
        # Console handler for immediate feedback
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        # GUI callback for log display
        self.gui_callback = None
        
        # Session log for JSON export
        self.session_log = []
        
    def log(self, level, message, **kwargs):
        """Enhanced logging with GUI callback and session tracking"""
        # Add to session log
        log_entry = {
            'timestamp': datetime.datetime.now().isoformat(),
            'level': level,
            'message': message,
            **kwargs
        }
        self.session_log.append(log_entry)
        
        # Log to file/console
        getattr(self.logger, level.lower())(message)
        
        # Send to GUI if callback is set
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
# Enhanced Voice Engine
# ----------------
class EnhancedVoiceEngine:
    """Enhanced voice processing engine with recording and detailed logging"""
    
    def __init__(self, save_dir=None, logger=None):
        self.save_dir = save_dir or os.path.join(os.path.expanduser("~"), "voice_memos")
        self.recordings_dir = os.path.join(self.save_dir, "recordings")
        os.makedirs(self.save_dir, exist_ok=True)
        os.makedirs(self.recordings_dir, exist_ok=True)
        
        self.logger = logger or DetailedLogger(os.path.join(self.save_dir, "logs"))
        
        # Voice Activity Detection - make it less sensitive
        self.vad = webrtcvad.Vad(1)  # Changed from 2 to 1 (less aggressive)
        
        # Initialize faster-whisper model
        self.model_size = "tiny"
        self.model = None
        self.model_loading = False
        
        # Audio processing state
        self.buffer = []
        self.speech_active = False
        self.silence = 0
        self.vad_frame_size = int(16000 * (30 / 1000))  # 30ms frames
        
        # Recording state
        self.current_recording = []
        self.recording_start_time = None
        
        # Control flags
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
        self.on_audio_level = None  # New callback for continuous audio level monitoring
        
        self.logger.log('INFO', 'Voice engine initialized', 
                       save_dir=self.save_dir, recordings_dir=self.recordings_dir)
    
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
            # Use recording start time for consistent naming
            if hasattr(self, 'recording_start_time') and self.recording_start_time:
                timestamp = self.recording_start_time.strftime('%Y%m%d_%H%M%S')
            else:
                timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            
            filename = f"{filename_prefix}_{timestamp}.wav"
            filepath = os.path.join(self.recordings_dir, filename)
            
            # Ensure audio is in the right format
            if len(audio_data.shape) > 1:
                audio_data = audio_data[:, 0]  # Convert to mono
            
            # Check if audio data is valid
            if len(audio_data) == 0:
                self.logger.log('WARNING', 'Empty audio data, skipping save')
                return None, None
            
            # Normalize to 16-bit PCM
            audio_16bit = (audio_data * 32767).astype(np.int16)
            
            # Save as WAV
            with wave.open(filepath, 'wb') as wav_file:
                wav_file.setnchannels(1)  # Mono
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(16000)  # 16kHz
                wav_file.writeframes(audio_16bit.tobytes())
            
            self.stats['recordings_saved'] += 1
            self.logger.log('INFO', f'Recording saved: {filename}', 
                           filepath=filepath, duration_seconds=len(audio_data)/16000,
                           audio_shape=audio_data.shape, audio_max=np.max(np.abs(audio_data)))
            
            if self.on_recording_saved:
                self.on_recording_saved(filepath, filename)
            
            return filepath, timestamp
        except Exception as e:
            self.stats['errors_encountered'] += 1
            self.logger.log('ERROR', f'Failed to save recording: {e}', 
                           audio_shape=audio_data.shape if 'audio_data' in locals() else 'unknown')
            return None, None
    
    def save_transaction_memo_json(self, text, recording_file, timestamp):
        """Save transaction memo as JSON with same timestamp as WAV file"""
        try:
            # Create JSON filename with same timestamp as WAV
            json_filename = f"memo_{timestamp}.json"
            json_filepath = os.path.join(self.recordings_dir, json_filename)
            
            # Create transaction memo data
            memo_data = {
                "timestamp": self.recording_start_time.isoformat() if self.recording_start_time else datetime.datetime.now().isoformat(),
                "start_time": self.recording_start_time.isoformat() if self.recording_start_time else datetime.datetime.now().isoformat(),
                "end_time": datetime.datetime.now().isoformat(),
                "duration_seconds": (datetime.datetime.now() - self.recording_start_time).total_seconds() if self.recording_start_time else 0,
                "transcription": text,
                "audio_file": os.path.basename(recording_file) if recording_file else None,
                "audio_file_path": recording_file,
                "model_used": self.model_size,
                "sample_rate": 16000,
                "channels": 1,
                "format": "WAV",
                "processing_time": datetime.datetime.now().isoformat(),
                "session_id": f"session_{timestamp}",
                "status": "completed"
            }
            
            # Save JSON file
            with open(json_filepath, 'w', encoding='utf-8') as f:
                json.dump(memo_data, f, indent=2, ensure_ascii=False)
            
            self.logger.log('INFO', f'Transaction memo JSON saved: {json_filename}', 
                           json_path=json_filepath, transcription_length=len(text))
            
            return json_filepath
            
        except Exception as e:
            self.logger.log('ERROR', f'Failed to save transaction memo JSON: {e}')
            return None
    
    def asr_process(self, audio):
        """Process audio through speech recognition"""
        if self.model is None:
            return "Model not loaded yet"
        
        try:
            self.logger.log('DEBUG', 'Starting transcription', 
                           audio_length=len(audio), audio_shape=audio.shape)
            
            # Ensure audio is mono float32
            if len(audio.shape) > 1:
                audio = audio[:, 0]
            
            segments, info = self.model.transcribe(audio, beam_size=5)
            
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
                           text=result, segments=segment_count, 
                           language=info.language if hasattr(info, 'language') else 'unknown')
            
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
            
            # Create metadata entry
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
            
            # Save metadata as JSON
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
        """Enhanced audio input callback with recording and level monitoring"""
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
        
        # Check for speech using VAD - with better error handling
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
            # Fallback: use simple volume threshold
            if audio_level > 10:  # Simple volume-based detection as fallback
                is_speech_in_this_chunk = True
        
        # Also trigger on high audio levels as backup - lower threshold for low microphone
        if audio_level > 5:  # Much lower threshold for sensitive detection
            is_speech_in_this_chunk = True
            self.logger.log('DEBUG', f'Audio level trigger: {audio_level:.2f}')
        
        if is_speech_in_this_chunk:
            if not self.speech_active:
                self.recording_start_time = datetime.datetime.now()
                self.logger.log('INFO', f'Speech started - Audio level: {audio_level:.2f}')
                if self.on_speech_start:
                    self.on_speech_start()
            
            self.speech_active = True
            self.silence = 0
            self.buffer.append(indata.copy())
        else:
            if self.speech_active:
                self.silence += 1
                if self.silence > 10:  # Reduced from 15 to 10 for faster processing
                    self.speech_active = False
                    duration = (datetime.datetime.now() - self.recording_start_time).total_seconds()
                    self.logger.log('INFO', f'Speech ended - Duration: {duration:.2f}s, Buffer size: {len(self.buffer)}')
                    
                    if self.on_speech_end:
                        self.on_speech_end()
                    
                    # Process the accumulated audio
                    if self.buffer and len(self.buffer) > 0:
                        try:
                            audio = np.concatenate(self.buffer)
                            # Use the speech portion for recording
                            recording_audio = audio.copy()
                            self.buffer.clear()
                            
                            self.logger.log('DEBUG', f'Processing audio segment - Shape: {audio.shape}, Max: {np.max(np.abs(audio)):.4f}')
                            
                            threading.Thread(
                                target=self.handle_segment, 
                                args=(audio, recording_audio), 
                                daemon=True
                            ).start()
                        except Exception as e:
                            self.logger.log('ERROR', f'Audio processing error: {e}')
                            self.buffer.clear()
    
    def handle_segment(self, audio, recording_audio):
        """Handle a complete speech segment with recording and JSON memo"""
        try:
            self.logger.log('INFO', f'Processing speech segment - Audio shape: {audio.shape}, Max amplitude: {np.max(np.abs(audio)):.4f}')
            
            # Always save the recording first, even if transcription fails
            recording_file, timestamp = self.save_recording(recording_audio, "speech_segment")
            
            # Then try transcription
            try:
                text = self.asr_process(audio)
                self.logger.log('INFO', f'Transcription completed: {text[:50]}...' if len(text) > 50 else text)
            except Exception as e:
                self.logger.log('ERROR', f'Transcription failed: {e}')
                text = f"[Transcription failed: {e}]"
            
            # Save transaction memo as JSON with same timestamp
            if recording_file and timestamp:
                json_file = self.save_transaction_memo_json(text, recording_file, timestamp)
                self.logger.log('INFO', f'Transaction memo saved - WAV: {os.path.basename(recording_file)}, JSON: {os.path.basename(json_file) if json_file else "failed"}')
            
            # Also store in markdown for backward compatibility
            if self.store_text(text, recording_file):
                if self.on_transcription:
                    self.on_transcription(text, recording_file)
            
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
            self.running = True
            self.stats['sessions_started'] += 1
            self.logger.log('INFO', 'Starting voice engine session')
            
            self.stream = sd.InputStream(
                callback=self.audio_callback,
                channels=1,
                samplerate=16000
            )
            self.stream.start()
            
            # Load model if not already loaded
            if self.model is None:
                self.load_model()
            
            return True
        except Exception as e:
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
        
        # Clear any remaining buffer
        self.buffer.clear()
        self.current_recording.clear()
        self.speech_active = False
        self.silence = 0
    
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
# Enhanced GUI Application
# ----------------
class VoiceMemoV3App:
    def __init__(self, root):
        self.root = root
        self.root.title("Voice Memo V3 - Enhanced Edition")
        self.root.geometry("1000x800")
        
        # Initialize enhanced voice engine
        self.voice_engine = EnhancedVoiceEngine()
        self.voice_engine.on_speech_start = self.on_speech_start
        self.voice_engine.on_speech_end = self.on_speech_end
        self.voice_engine.on_transcription = self.on_transcription
        self.voice_engine.on_error = self.on_error
        self.voice_engine.on_recording_saved = self.on_recording_saved
        self.voice_engine.on_audio_level = self.on_audio_level  # Add audio level callback
        
        # Set up GUI logging callback
        self.voice_engine.logger.gui_callback = self.on_log_message
        
        # GUI state - Remove mic_test_stream as we'll use continuous monitoring
        self.current_save_dir = tk.StringVar(value=self.voice_engine.save_dir)
        
        # Status tracking
        self.is_recording = False
        self.transcription_count = 0
        
        self.create_widgets()
        self.load_memo_files()
        self.load_recordings_list()
        self.load_json_list()
        
        # Update status periodically
        self.update_status()
        
        # Log application start
        self.voice_engine.logger.log('INFO', 'Application started')
    
    def create_widgets(self):
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Main tab
        self.main_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.main_frame, text="Main Control")
        
        # Recordings tab
        self.recordings_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.recordings_frame, text="Recordings & JSON")
        
        # JSON Memos tab
        self.json_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.json_frame, text="JSON Memos")
        
        # Logs tab
        self.logs_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.logs_frame, text="Logs")
        
        self.create_main_tab()
        self.create_recordings_tab()
        self.create_json_tab()
        self.create_logs_tab()
    
    def create_main_tab(self):
        # --- Status Frame ---
        status_frame = ttk.LabelFrame(self.main_frame, text="Status", padding="10")
        status_frame.pack(pady=5, padx=10, fill="x")
        
        self.status_label = ttk.Label(status_frame, text="Ready", foreground="blue")
        self.status_label.pack(side="left")
        
        self.recording_indicator = ttk.Label(status_frame, text="●", foreground="red", font=("Arial", 16))
        self.recording_indicator.pack(side="right")
        
        # --- Controls Frame ---
        controls_frame = ttk.LabelFrame(self.main_frame, text="Voice Memo Controls", padding="10")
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
        
        # Test recording button for debugging
        self.test_record_button = ttk.Button(controls_frame, text="Test Record (5s)", command=self.test_recording)
        self.test_record_button.grid(row=1, column=2, padx=5, pady=5, sticky="ew")
        
        # Force recording button for immediate test
        self.force_record_button = ttk.Button(controls_frame, text="Force Record Now", command=self.force_recording)
        self.force_record_button.grid(row=2, column=0, padx=5, pady=5, sticky="ew")
        
        controls_frame.grid_columnconfigure(1, weight=1)
        
        # --- Microphone Level Monitor ---
        mic_frame = ttk.LabelFrame(self.main_frame, text="Microphone Level (Continuous)", padding="10")
        mic_frame.pack(pady=5, padx=10, fill="x")
        
        ttk.Label(mic_frame, text="Mic Level:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.mic_level_bar = ttk.Progressbar(mic_frame, orient="horizontal", length=400, mode="determinate")
        self.mic_level_bar.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        
        # Status label for microphone
        self.mic_status_label = ttk.Label(mic_frame, text="Ready", foreground="blue")
        self.mic_status_label.grid(row=0, column=2, padx=5, pady=5)
        
        mic_frame.grid_columnconfigure(1, weight=1)
        
        # --- Live Transcription Frame ---
        live_frame = ttk.LabelFrame(self.main_frame, text="Live Transcription", padding="10")
        live_frame.pack(pady=5, padx=10, fill="x")
        
        self.live_text = tk.Text(live_frame, height=4, wrap="word", state="disabled")
        self.live_text.pack(fill="x", padx=5, pady=5)
        
        # --- Saved Memos Frame ---
        memos_frame = ttk.LabelFrame(self.main_frame, text="STT Memos", padding="10")
        memos_frame.pack(pady=5, padx=10, fill="both", expand=True)
        memos_frame.grid_columnconfigure(0, weight=1)
        memos_frame.grid_rowconfigure(0, weight=1)
        
        self.memo_listbox = tk.Listbox(memos_frame, height=6)
        self.memo_listbox.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        self.memo_listbox.bind("<<ListboxSelect>>", self.display_selected_memo)
        
        memo_scrollbar = ttk.Scrollbar(memos_frame, orient="vertical", command=self.memo_listbox.yview)
        memo_scrollbar.grid(row=0, column=1, sticky="ns")
        self.memo_listbox.config(yscrollcommand=memo_scrollbar.set)
        
        self.memo_content_text = tk.Text(memos_frame, height=6, wrap="word", state="disabled")
        self.memo_content_text.grid(row=1, column=0, columnspan=2, padx=5, pady=5, sticky="nsew")
        
        ttk.Button(memos_frame, text="Refresh Memos", command=self.load_memo_files).grid(row=2, column=0, columnspan=2, pady=5)
    
    def create_recordings_tab(self):
        # --- Recordings List Frame ---
        recordings_list_frame = ttk.LabelFrame(self.recordings_frame, text="Audio Recordings", padding="10")
        recordings_list_frame.pack(pady=5, padx=10, fill="both", expand=True)
        recordings_list_frame.grid_columnconfigure(0, weight=1)
        recordings_list_frame.grid_rowconfigure(0, weight=1)
        
        # Treeview for recordings with details
        columns = ('filename', 'size', 'date')
        self.recordings_tree = ttk.Treeview(recordings_list_frame, columns=columns, show='headings', height=10)
        
        self.recordings_tree.heading('filename', text='Filename')
        self.recordings_tree.heading('size', text='Size (KB)')
        self.recordings_tree.heading('date', text='Date/Time')
        
        self.recordings_tree.column('filename', width=300)
        self.recordings_tree.column('size', width=100)
        self.recordings_tree.column('date', width=200)
        
        self.recordings_tree.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        
        recordings_scrollbar = ttk.Scrollbar(recordings_list_frame, orient="vertical", command=self.recordings_tree.yview)
        recordings_scrollbar.grid(row=0, column=1, sticky="ns")
        self.recordings_tree.config(yscrollcommand=recordings_scrollbar.set)
        
        # Buttons frame
        recordings_buttons_frame = ttk.Frame(recordings_list_frame)
        recordings_buttons_frame.grid(row=1, column=0, columnspan=2, pady=5)
        
        ttk.Button(recordings_buttons_frame, text="Refresh List", command=self.load_recordings_list).pack(side="left", padx=5)
        ttk.Button(recordings_buttons_frame, text="Open Folder", command=self.open_recordings_folder).pack(side="left", padx=5)
        ttk.Button(recordings_buttons_frame, text="Play Selected", command=self.play_selected_recording).pack(side="left", padx=5)
    
    def create_json_tab(self):
        # --- JSON Memos List Frame ---
        json_list_frame = ttk.LabelFrame(self.json_frame, text="Transaction Memos (JSON)", padding="10")
        json_list_frame.pack(pady=5, padx=10, fill="both", expand=True)
        json_list_frame.grid_columnconfigure(0, weight=1)
        json_list_frame.grid_rowconfigure(0, weight=1)
        
        # Treeview for JSON memos
        json_columns = ('filename', 'timestamp', 'duration', 'transcription')
        self.json_tree = ttk.Treeview(json_list_frame, columns=json_columns, show='headings', height=8)
        
        self.json_tree.heading('filename', text='Filename')
        self.json_tree.heading('timestamp', text='Timestamp')
        self.json_tree.heading('duration', text='Duration (s)')
        self.json_tree.heading('transcription', text='Transcription Preview')
        
        self.json_tree.column('filename', width=200)
        self.json_tree.column('timestamp', width=150)
        self.json_tree.column('duration', width=80)
        self.json_tree.column('transcription', width=300)
        
        self.json_tree.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        self.json_tree.bind("<<TreeviewSelect>>", self.display_selected_json)
        
        json_scrollbar = ttk.Scrollbar(json_list_frame, orient="vertical", command=self.json_tree.yview)
        json_scrollbar.grid(row=0, column=1, sticky="ns")
        self.json_tree.config(yscrollcommand=json_scrollbar.set)
        
        # JSON content display
        self.json_content_text = tk.Text(json_list_frame, height=8, wrap="word", state="disabled", font=("Consolas", 9))
        self.json_content_text.grid(row=1, column=0, columnspan=2, padx=5, pady=5, sticky="nsew")
        
        # JSON buttons frame
        json_buttons_frame = ttk.Frame(json_list_frame)
        json_buttons_frame.grid(row=2, column=0, columnspan=2, pady=5)
        
        ttk.Button(json_buttons_frame, text="Refresh JSON List", command=self.load_json_list).pack(side="left", padx=5)
        ttk.Button(json_buttons_frame, text="Open JSON Folder", command=self.open_recordings_folder).pack(side="left", padx=5)
        ttk.Button(json_buttons_frame, text="Export Selected", command=self.export_selected_json).pack(side="left", padx=5)
    
    def create_logs_tab(self):
        # --- Log Display Frame ---
        log_display_frame = ttk.LabelFrame(self.logs_frame, text="Detailed Logs", padding="10")
        log_display_frame.pack(pady=5, padx=10, fill="both", expand=True)
        log_display_frame.grid_columnconfigure(0, weight=1)
        log_display_frame.grid_rowconfigure(0, weight=1)
        
        self.log_text = tk.Text(log_display_frame, wrap="word", state="disabled", font=("Consolas", 9))
        self.log_text.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        
        log_scrollbar = ttk.Scrollbar(log_display_frame, orient="vertical", command=self.log_text.yview)
        log_scrollbar.grid(row=0, column=1, sticky="ns")
        self.log_text.config(yscrollcommand=log_scrollbar.set)
        
        # Log controls frame
        log_controls_frame = ttk.Frame(log_display_frame)
        log_controls_frame.grid(row=1, column=0, columnspan=2, pady=5)
        
        ttk.Button(log_controls_frame, text="Clear Logs", command=self.clear_logs).pack(side="left", padx=5)
        ttk.Button(log_controls_frame, text="Save Session Log", command=self.save_session_log).pack(side="left", padx=5)
        ttk.Button(log_controls_frame, text="Open Log Folder", command=self.open_log_folder).pack(side="left", padx=5)
        
        # Statistics frame
        stats_frame = ttk.LabelFrame(self.logs_frame, text="Session Statistics", padding="10")
        stats_frame.pack(pady=5, padx=10, fill="x")
        
        self.stats_text = tk.Text(stats_frame, height=4, wrap="word", state="disabled")
        self.stats_text.pack(fill="x", padx=5, pady=5)
    
    def browse_save_dir(self):
        new_dir = filedialog.askdirectory(initialdir=self.current_save_dir.get())
        if new_dir:
            self.current_save_dir.set(new_dir)
            self.voice_engine.save_dir = new_dir
            self.voice_engine.recordings_dir = os.path.join(new_dir, "recordings")
            os.makedirs(self.voice_engine.recordings_dir, exist_ok=True)
            self.voice_engine.logger.log('INFO', f'Save directory changed to: {new_dir}')
            messagebox.showinfo("Folder Changed", f"Save directory set to: {new_dir}")
            self.load_memo_files()
            self.load_recordings_list()
    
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
    
    def test_recording(self):
        """Test recording function to debug recording issues"""
        def record_test():
            try:
                self.voice_engine.logger.log('INFO', 'Starting test recording (5 seconds)')
                
                # Record 5 seconds of audio
                duration = 5
                sample_rate = 16000
                recording = sd.rec(int(duration * sample_rate), samplerate=sample_rate, channels=1, dtype='float32')
                sd.wait()
                
                # Calculate audio stats
                audio_level = np.linalg.norm(recording) * 10
                max_amplitude = np.max(np.abs(recording))
                
                self.voice_engine.logger.log('INFO', f'Test recording completed - Level: {audio_level:.2f}, Max: {max_amplitude:.4f}')
                
                # Save the test recording
                if len(recording) > 0:
                    filepath, timestamp = self.voice_engine.save_recording(recording, "test_recording")
                    if filepath and timestamp:
                        # Also try transcription
                        text = self.voice_engine.asr_process(recording)
                        
                        # Save as JSON memo
                        json_file = self.voice_engine.save_transaction_memo_json(f"[TEST] {text}", filepath, timestamp)
                        
                        # Also store in markdown for backward compatibility
                        self.voice_engine.store_text(f"[TEST] {text}", filepath)
                        
                        # Update GUI
                        def update_gui():
                            self.load_recordings_list()
                            self.load_memo_files()
                            messagebox.showinfo("Test Complete", f"Test recording saved!\nLevel: {audio_level:.2f}\nTranscription: {text}")
                        
                        self.root.after(0, update_gui)
                    else:
                        self.root.after(0, lambda: messagebox.showerror("Error", "Failed to save test recording"))
                else:
                    self.root.after(0, lambda: messagebox.showerror("Error", "No audio recorded"))
                    
            except Exception as e:
                self.voice_engine.logger.log('ERROR', f'Test recording failed: {e}')
                self.root.after(0, lambda: messagebox.showerror("Error", f"Test recording failed: {e}"))
        
        # Run in separate thread
        threading.Thread(target=record_test, daemon=True).start()
    
    def force_recording(self):
        """Force a recording from current buffer for testing"""
        if not self.voice_engine.running:
            messagebox.showwarning("Warning", "Voice engine is not running. Start it first.")
            return
        
        try:
            # Force trigger speech processing if we have any buffer
            if len(self.voice_engine.current_recording) > 0:
                self.voice_engine.logger.log('INFO', 'Force recording triggered')
                
                # Get recent audio from buffer
                recent_audio = self.voice_engine.current_recording[-50:]  # Last 50 chunks (~3 seconds)
                if recent_audio:
                    audio = np.concatenate(recent_audio)
                    
                    # Process immediately
                    threading.Thread(
                        target=self.voice_engine.handle_segment,
                        args=(audio, audio),
                        daemon=True
                    ).start()
                    
                    messagebox.showinfo("Force Record", "Forced recording of recent audio buffer")
                else:
                    messagebox.showwarning("Warning", "No audio in buffer to record")
            else:
                messagebox.showwarning("Warning", "No audio buffer available")
                
        except Exception as e:
            messagebox.showerror("Error", f"Force recording failed: {e}")
            self.voice_engine.logger.log('ERROR', f'Force recording failed: {e}')
    
    def on_audio_level(self, level):
        """Handle continuous audio level updates from voice engine"""
        def update_level():
            self.mic_level_bar.config(value=level)
            # Update mic status based on level
            if level > 20:
                self.mic_status_label.config(text="Active", foreground="green")
            elif level > 5:
                self.mic_status_label.config(text="Low", foreground="orange")
            else:
                self.mic_status_label.config(text="Quiet", foreground="blue")
        
        self.root.after(0, update_level)
    
    def load_memo_files(self):
        self.memo_listbox.delete(0, tk.END)
        memo_files = []
        try:
            save_dir = self.current_save_dir.get()
            if os.path.exists(save_dir):
                for filename in os.listdir(save_dir):
                    if filename.endswith(".md"):
                        memo_files.append(filename)
                memo_files.sort(reverse=True)
                for f in memo_files:
                    self.memo_listbox.insert(tk.END, f)
        except Exception as e:
            messagebox.showerror("Error", f"Could not load memo files: {e}")
    
    def load_recordings_list(self):
        # Clear existing items
        for item in self.recordings_tree.get_children():
            self.recordings_tree.delete(item)
        
        # Load recordings
        recordings = self.voice_engine.get_recordings_list()
        for recording in recordings:
            self.recordings_tree.insert('', 'end', values=(
                recording['filename'],
                f"{recording['size'] // 1024}",
                recording['modified'].strftime('%Y-%m-%d %H:%M:%S')
            ))
    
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
    
    def open_recordings_folder(self):
        try:
            os.startfile(self.voice_engine.recordings_dir)
        except Exception as e:
            messagebox.showerror("Error", f"Could not open recordings folder: {e}")
    
    def play_selected_recording(self):
        selection = self.recordings_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a recording to play")
            return
        
        item = self.recordings_tree.item(selection[0])
        filename = item['values'][0]
        filepath = os.path.join(self.voice_engine.recordings_dir, filename)
        
        try:
            os.startfile(filepath)
        except Exception as e:
            messagebox.showerror("Error", f"Could not play recording: {e}")
    
    def load_json_list(self):
        """Load and display JSON memo files"""
        # Clear existing items
        for item in self.json_tree.get_children():
            self.json_tree.delete(item)
        
        try:
            json_files = []
            recordings_dir = self.voice_engine.recordings_dir
            
            if os.path.exists(recordings_dir):
                for filename in os.listdir(recordings_dir):
                    if filename.endswith('.json') and filename.startswith('memo_'):
                        filepath = os.path.join(recordings_dir, filename)
                        try:
                            with open(filepath, 'r', encoding='utf-8') as f:
                                memo_data = json.load(f)
                            
                            # Extract preview of transcription
                            transcription = memo_data.get('transcription', '')
                            preview = transcription[:50] + '...' if len(transcription) > 50 else transcription
                            
                            json_files.append({
                                'filename': filename,
                                'filepath': filepath,
                                'timestamp': memo_data.get('start_time', ''),
                                'duration': memo_data.get('duration_seconds', 0),
                                'transcription': preview,
                                'data': memo_data
                            })
                        except Exception as e:
                            self.voice_engine.logger.log('ERROR', f'Failed to load JSON file {filename}: {e}')
                
                # Sort by timestamp (newest first)
                json_files.sort(key=lambda x: x['timestamp'], reverse=True)
                
                # Add to treeview
                for json_file in json_files:
                    self.json_tree.insert('', 'end', values=(
                        json_file['filename'],
                        json_file['timestamp'][:19] if json_file['timestamp'] else '',  # Remove microseconds
                        f"{json_file['duration']:.1f}",
                        json_file['transcription']
                    ))
                    
        except Exception as e:
            messagebox.showerror("Error", f"Could not load JSON files: {e}")
    
    def display_selected_json(self, event):
        """Display selected JSON memo content"""
        selection = self.json_tree.selection()
        if not selection:
            return
        
        item = self.json_tree.item(selection[0])
        filename = item['values'][0]
        filepath = os.path.join(self.voice_engine.recordings_dir, filename)
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                memo_data = json.load(f)
            
            # Format JSON for display
            formatted_json = json.dumps(memo_data, indent=2, ensure_ascii=False)
            
            self.json_content_text.config(state="normal")
            self.json_content_text.delete("1.0", tk.END)
            self.json_content_text.insert(tk.END, formatted_json)
            self.json_content_text.config(state="disabled")
            
        except Exception as e:
            messagebox.showerror("Error", f"Could not read JSON file: {e}")
    
    def export_selected_json(self):
        """Export selected JSON memo to a chosen location"""
        selection = self.json_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a JSON memo to export")
            return
        
        item = self.json_tree.item(selection[0])
        filename = item['values'][0]
        source_path = os.path.join(self.voice_engine.recordings_dir, filename)
        
        # Ask user where to save
        export_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            initialvalue=filename
        )
        
        if export_path:
            try:
                import shutil
                shutil.copy2(source_path, export_path)
                messagebox.showinfo("Success", f"JSON memo exported to: {export_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export JSON: {e}")
    
    def clear_logs(self):
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", tk.END)
        self.log_text.config(state="disabled")
    
    def save_session_log(self):
        try:
            log_file = self.voice_engine.logger.save_session_log()
            messagebox.showinfo("Success", f"Session log saved to: {log_file}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save session log: {e}")
    
    def open_log_folder(self):
        try:
            os.startfile(self.voice_engine.logger.log_dir)
        except Exception as e:
            messagebox.showerror("Error", f"Could not open log folder: {e}")
    
    def update_status(self):
        """Update status indicators periodically"""
        # Update recording indicator based on actual speech detection
        if self.voice_engine.running:
            if self.voice_engine.speech_active:
                # Currently detecting speech - solid red
                self.recording_indicator.config(foreground="red")
            else:
                # Listening but no speech - green
                self.recording_indicator.config(foreground="green")
        else:
            # Not running - gray
            self.recording_indicator.config(foreground="gray")
        
        # Update statistics
        stats = self.voice_engine.stats
        stats_text = f"""Sessions: {stats['sessions_started']} | Recordings: {stats['recordings_saved']} | Transcriptions: {stats['transcriptions_completed']} | Errors: {stats['errors_encountered']}"""
        
        self.stats_text.config(state="normal")
        self.stats_text.delete("1.0", tk.END)
        self.stats_text.insert(tk.END, stats_text)
        self.stats_text.config(state="disabled")
        
        # Schedule next update
        self.root.after(500, self.update_status)  # More frequent updates for better responsiveness
    
    # Voice engine callbacks
    def on_speech_start(self):
        self.is_recording = True
        self.root.after(0, lambda: self.status_label.config(text="Recording speech...", foreground="red"))
    
    def on_speech_end(self):
        self.is_recording = False
        self.root.after(0, lambda: self.status_label.config(text="Processing speech...", foreground="orange"))
    
    def on_transcription(self, text, recording_file=None):
        self.transcription_count += 1
        
        def update_ui():
            # Update live transcription display
            self.live_text.config(state="normal")
            timestamp = datetime.datetime.now().strftime('%H:%M:%S')
            self.live_text.insert(tk.END, f"[{timestamp}] {text}\n")
            if recording_file:
                self.live_text.insert(tk.END, f"  → Recording: {os.path.basename(recording_file)}\n")
            self.live_text.see(tk.END)
            self.live_text.config(state="disabled")
            
            # Update status
            self.status_label.config(text=f"Listening... ({self.transcription_count} transcriptions)", foreground="green")
            
            # Refresh memo files and recordings to show new content
            self.load_memo_files()
            self.load_recordings_list()
            self.load_json_list()
        
        self.root.after(0, update_ui)
    
    def on_recording_saved(self, filepath, filename):
        def update_ui():
            self.load_recordings_list()
            self.load_json_list()  # Also refresh JSON list
        
        self.root.after(0, update_ui)
    
    def on_error(self, error_msg):
        def show_error():
            self.status_label.config(text=f"Error: {error_msg}", foreground="red")
        
        self.root.after(0, show_error)
    
    def on_log_message(self, level, message, log_entry):
        """Handle log messages for GUI display"""
        def update_log_display():
            self.log_text.config(state="normal")
            
            # Color coding for different log levels
            color_map = {
                'DEBUG': 'gray',
                'INFO': 'black',
                'WARNING': 'orange',
                'ERROR': 'red'
            }
            
            timestamp = log_entry['timestamp'][:19]  # Remove microseconds
            log_line = f"[{timestamp}] {level}: {message}\n"
            
            self.log_text.insert(tk.END, log_line)
            self.log_text.see(tk.END)
            self.log_text.config(state="disabled")
            
            # Limit log display to last 1000 lines
            lines = self.log_text.get("1.0", tk.END).split('\n')
            if len(lines) > 1000:
                self.log_text.config(state="normal")
                self.log_text.delete("1.0", f"{len(lines)-1000}.0")
                self.log_text.config(state="disabled")
        
        self.root.after(0, update_log_display)
    
    def on_closing(self):
        self.voice_engine.logger.log('INFO', 'Application closing')
        self.voice_engine.stop()
        self.root.destroy()

# ----------------
# Main Application Entry Point
# ----------------
def main():
    # Single instance check
    lockfile = os.path.join(tempfile.gettempdir(), 'voice_memo_v3.lock')
    
    try:
        with SingleInstance(lockfile):
            root = tk.Tk()
            app = VoiceMemoV3App(root)
            root.protocol("WM_DELETE_WINDOW", app.on_closing)
            root.mainloop()
    except RuntimeError as e:
        # Another instance is running
        root = tk.Tk()
        root.withdraw()  # Hide the main window
        messagebox.showerror("Voice Memo V3", "Another instance of Voice Memo V3 is already running!")
        root.destroy()

if __name__ == "__main__":
    main()