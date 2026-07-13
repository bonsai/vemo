"Voice Memo V8 - Web版
Flask + WebRTC + WebSocket でリアルタイム音声処理
"

from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
import os
import datetime
import json
import base64
import numpy as np
import webrtcvad
from faster_whisper import WhisperModel
import wave
import io
import threading
import warnings
import time

# Suppress the specific UserWarning from pkg_resources
warnings.filterwarnings(
    "ignore",
    message="pkg_resources is deprecated as an API",
    category=UserWarning,
    module="webrtcvad"
)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'voice_memo_secret'
socketio = SocketIO(app, cors_allowed_origins="*")

class WebVoiceEngine:
    def __init__(self):
        base_path = os.path.dirname(os.path.abspath(__file__))
        self.save_dir = os.path.join(base_path, "data")
        self.recordings_dir = os.path.join(self.save_dir, "recordings")
        self.transcripts_dir = os.path.join(self.save_dir, "transcripts")
        os.makedirs(self.recordings_dir, exist_ok=True)
        os.makedirs(self.transcripts_dir, exist_ok=True)
        
        self.model_size = "large-v2"
        self.current_language = "auto"
        self.model = None
        self.model_loading = False
        self.vad = webrtcvad.Vad(1)
        
        # Time tracking variables
        self.idle_start_time = time.time()
        self.recording_start_time = None
        self.stt_processing_start_time = None
        self.total_idle_time = 0
        self.total_recording_time = 0
        self.total_stt_processing_time = 0
        self.recording_active = False # New flag to track if recording is active

        self.load_model()
    
    def load_model(self):
        if self.model_loading:
            return
        self.model_loading = True
        
        def _load():
            try:
                self.model = WhisperModel(self.model_size, device="cpu", compute_type="int8")
                self.model_loading = False
                print(f"Model {self.model_size} loaded successfully")
            except Exception as e:
                self.model_loading = False
                print(f"Model load error: {e}")
        
        threading.Thread(target=_load, daemon=True).start()
    
    def swap_model(self):
        # large-v2固定のため何もしない
        return self.model_size
    
    def transcribe_audio(self, audio_data):
        if not self.model:
            return None  # モデルロード中は何も返さない
        
        try:
            # Start STT processing timer
            # Idle time stops, recording time might be ongoing
            if self.idle_start_time:
                self.total_idle_time += (time.time() - self.idle_start_time)
                self.idle_start_time = None
            
            self.stt_processing_start_time = time.time()
            
            # Convert base64 to numpy array
            audio_bytes = base64.b64decode(audio_data)
            audio_array = np.frombuffer(audio_bytes, dtype=np.float32)
            
            # Transcribe
            language = None if self.current_language == "auto" else self.current_language
            segments, _ = self.model.transcribe(audio_array, language=language, beam_size=5)
            text = "".join(segment.text for segment in segments).strip()
            
            # End STT processing timer
            if self.stt_processing_start_time:
                self.total_stt_processing_time += (time.time() - self.stt_processing_start_time)
                self.stt_processing_start_time = None

            return text if text else "（無音または認識できませんでした）"
        except Exception as e:
            # End STT processing timer on error
            if self.stt_processing_start_time:
                self.stt_processing_start_time = None
            return f"[Error: {e}]"
    
    def _vad_split_and_save(self, audio_int16, sample_rate, frame_duration_ms, vad):
        # Ensure frame duration is valid for webrtcvad
        if frame_duration_ms not in [10, 20, 30]:
            raise ValueError("frame_duration_ms must be 10, 20, or 30")

        frames_per_second = sample_rate // 1000
        frame_size = int(sample_rate * frame_duration_ms / 1000)
        
        num_samples = len(audio_int16)
        
        # webrtcvad operates on 16-bit audio, 1 channel
        if audio_int16.dtype != np.int16:
            audio_int16 = audio_int16.astype(np.int16)

        # Convert to bytes for VAD
        audio_bytes = audio_int16.tobytes()

        # Process in chunks
        voiced_frames = []
        for i in range(0, num_samples, frame_size):
            chunk = audio_bytes[i * 2 : (i + frame_size) * 2] # 2 bytes per sample
            if len(chunk) < frame_size * 2:
                # Pad with silence if it's the last, partial chunk
                chunk += b'\x00' * (frame_size * 2 - len(chunk))

            try:
                if vad.is_speech(chunk, sample_rate):
                    voiced_frames.append(chunk)
            except Exception as e:
                print(f"VAD error on chunk: {e}")
                # If VAD fails, treat as speech to avoid losing data
                voiced_frames.append(chunk)

        # Concatenate all voiced frames
        if voiced_frames:
            return b"".join(voiced_frames)
        else:
            return b"" # No speech detected

    def save_recording(self, audio_data, text):
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Save WAV file
        wav_path = os.path.join(self.recordings_dir, f"{timestamp}.wav")
        audio_bytes = base64.b64decode(audio_data)
        audio_array = np.frombuffer(audio_bytes, dtype=np.float32)
        audio_int16 = (audio_array * 32767).astype(np.int16)
        
        # Apply VAD to cut silence
        # Assuming 16kHz sample rate, as typical for WebRTC and Whisper
        sample_rate = 16000 
        frame_duration_ms = 30 # A common frame duration for VAD
        processed_audio_bytes = self._vad_split_and_save(audio_int16, sample_rate, frame_duration_ms, self.vad)

        if processed_audio_bytes: # Only save if speech was detected
            with wave.open(wav_path, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2) # 2 bytes for int16
                wf.setframerate(sample_rate)
                wf.writeframes(processed_audio_bytes)
        else:
            print(f"No speech detected for recording {timestamp}. Not saving WAV.")
        
        # Append to transcripts.txt
        transcripts_file_path = os.path.join(self.transcripts_dir, "transcripts.txt")
        entry = f"[{timestamp}]\n{text}\n\n"
        with open(transcripts_file_path, 'a', encoding='utf-8') as f: # Use 'a' for append
            f.write(entry)
        
        return timestamp
    
    def get_recent_transactions(self):
        transcripts_file_path = os.path.join(self.transcripts_dir, "transcripts.txt")
        if not os.path.exists(transcripts_file_path):
            return []
        
        transactions = []
        with open(transcripts_file_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        # Split content into individual entries
        entries = content.split('\n\n')
        
        # Process entries in reverse to get most recent first
        for entry in reversed(entries):
            if not entry.strip():
                continue
            
            lines = entry.split('\n', 1)
            if len(lines) < 2:
                continue
            
            timestamp_line = lines[0].strip()
            text_content = lines[1].strip()
            
            if timestamp_line.startswith('[') and timestamp_line.endswith(']'):
                timestamp = timestamp_line[1:-1]
                try:
                    time_str = f"{timestamp[9:11]}:{timestamp[11:13]}:{timestamp[13:15]}"
                    transactions.append({
                        'timestamp': timestamp,
                        'time': time_str,
                        'text': text_content,
                        'preview': text_content[:80] + "..." if len(text_content) > 80 else text_content
                    })
                    if len(transactions) >= 5: # Only return the 5 most recent
                        break
                except (IndexError, ValueError):
                    # Handle malformed timestamp
                    continue
        
        return transactions
    
    def clear_all_recordings(self):
        try:
            # Clear WAV files
            for filename in os.listdir(self.recordings_dir):
                if filename.endswith('.wav'):
                    os.remove(os.path.join(self.recordings_dir, filename))
            
            # Clear transcripts.txt
            transcripts_file_path = os.path.join(self.transcripts_dir, "transcripts.txt")
            if os.path.exists(transcripts_file_path):
                with open(transcripts_file_path, 'w', encoding='utf-8') as f:
                    f.write("") # Clear the file
            return True
        except Exception as e:
            print(f"Error clearing recordings: {e}")
            return False

    def get_status_times(self):
        current_idle_time = 0
        if self.idle_start_time:
            current_idle_time = time.time() - self.idle_start_time
        
        current_recording_time = 0
        if self.recording_start_time:
            current_recording_time = time.time() - self.recording_start_time
        
        current_stt_processing_time = 0
        if self.stt_processing_start_time:
            current_stt_processing_time = time.time() - self.stt_processing_start_time

        return {
            "idle_time": self.total_idle_time + current_idle_time,
            "recording_time": self.total_recording_time + current_recording_time,
            "stt_processing_time": self.total_stt_processing_time + current_stt_processing_time
        }

# Global engine instance
engine = WebVoiceEngine()

@app.route('/')
def index():
    return render_template('ui.html')

@app.route('/api/transactions')
def get_transactions():
    return jsonify(engine.get_recent_transactions())

@app.route('/api/swap_model', methods=['POST'])
def swap_model():
    new_model = engine.swap_model()
    return jsonify({'model': new_model})

@app.route('/api/set_language', methods=['POST'])
def set_language():
    data = request.get_json()
    engine.current_language = data.get('language', 'auto')
    return jsonify({'language': engine.current_language})

@app.route('/api/clear_all', methods=['POST'])
def clear_all():
    success = engine.clear_all_recordings()
    return jsonify({'success': success})

@app.route('/api/status_times')
def get_status_times_api():
    return jsonify(engine.get_status_times())

# Global engine instance
engine = WebVoiceEngine()

@app.route('/')
def index():
    return render_template('ui.html')

@app.route('/api/transactions')
def get_transactions():
    return jsonify(engine.get_recent_transactions())

@app.route('/api/swap_model', methods=['POST'])
def swap_model():
    new_model = engine.swap_model()
    return jsonify({'model': new_model})

@app.route('/api/set_language', methods=['POST'])
def set_language():
    data = request.get_json()
    engine.current_language = data.get('language', 'auto')
    return jsonify({'language': engine.current_language})

@app.route('/api/clear_all', methods=['POST'])
def clear_all():
    success = engine.clear_all_recordings()
    return jsonify({'success': success})

@socketio.on('audio_data')
def handle_audio_data(data):
    try:
        # If this is the start of a new audio segment/recording
        if not engine.recording_active:
            engine.recording_active = True
            engine.recording_start_time = time.time()
            # If coming from idle, calculate and add to total idle time
            if engine.idle_start_time:
                engine.total_idle_time += (time.time() - engine.idle_start_time)
                engine.idle_start_time = None

        audio_data = data['audio']
        text = engine.transcribe_audio(audio_data)
        
        # モデルロード中やエラーの場合はトランザクションに保存しない
        if text and not text.startswith('[') and text != "（無音または認識できませんでした）":
            timestamp = engine.save_recording(audio_data, text)
            
            emit('transcription_result', {
                'text': text,
                'timestamp': timestamp,
                'time': f"{timestamp[9:11]}:{timestamp[11:13]}:{timestamp[13:15]}"
            })
            # After successful transcription, if recording was active, mark it inactive and update times
            if engine.recording_active:
                engine.total_recording_time += (time.time() - engine.recording_start_time)
                engine.recording_start_time = None
                engine.recording_active = False
                engine.idle_start_time = time.time() # Reset idle timer as processing is done
        elif text is None:
            # モデルロード中の場合
            emit('model_loading', {'message': 'モデルをロード中です...'})
            # If model is loading, stop any active recording timer and start idle timer
            if engine.recording_active:
                if engine.recording_start_time:
                    engine.total_recording_time += (time.time() - engine.recording_start_time)
                engine.recording_start_time = None
                engine.recording_active = False
            if not engine.idle_start_time:
                engine.idle_start_time = time.time()
        else: # text is "（無音または認識できませんでした）" or an error
            # Consider this as transition back to idle or continued idle
            if engine.recording_active:
                if engine.recording_start_time:
                    engine.total_recording_time += (time.time() - engine.recording_start_time)
                engine.recording_start_time = None
                engine.recording_active = False
            if not engine.idle_start_time:
                engine.idle_start_time = time.time()
        
    except Exception as e:
        emit('error', {'message': str(e)})
        # On error, also stop any active recording timer and start idle timer
        if engine.recording_active:
            if engine.recording_start_time:
                engine.total_recording_time += (time.time() - engine.recording_start_time)
            engine.recording_start_time = None
            engine.recording_active = False
        if not engine.idle_start_time:
            engine.idle_start_time = time.time()

@socketio.on('connect')
def handle_connect():
    print('Client connected')
    emit('status', {'message': 'Connected to Voice Memo server'})

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')

if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
