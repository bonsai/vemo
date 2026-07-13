"""
Voice Memo V8 - Web版
Flask + WebRTC + WebSocket でリアルタイム音声処理
"""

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
        self.save_dir = os.path.join(os.path.expanduser("~"), "voice_memos_web")
        self.recordings_dir = os.path.join(self.save_dir, "recordings")
        os.makedirs(self.save_dir, exist_ok=True)
        os.makedirs(self.recordings_dir, exist_ok=True)
        
        self.model_size = "large-v2"
        self.current_language = "auto"
        self.model = None
        self.model_loading = False
        self.vad = webrtcvad.Vad(1)
        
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
            # Convert base64 to numpy array
            audio_bytes = base64.b64decode(audio_data)
            audio_array = np.frombuffer(audio_bytes, dtype=np.float32)
            
            # Transcribe
            language = None if self.current_language == "auto" else self.current_language
            segments, _ = self.model.transcribe(audio_array, language=language, beam_size=5)
            text = "".join(segment.text for segment in segments).strip()
            
            return text if text else "（無音または認識できませんでした）"
        except Exception as e:
            return f"[Error: {e}]"
    
    def save_recording(self, audio_data, text):
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Save WAV file
        wav_path = os.path.join(self.recordings_dir, f"{timestamp}.wav")
        audio_bytes = base64.b64decode(audio_data)
        audio_array = np.frombuffer(audio_bytes, dtype=np.float32)
        audio_int16 = (audio_array * 32767).astype(np.int16)
        
        with wave.open(wav_path, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(16000)
            wf.writeframes(audio_int16.tobytes())
        
        # Save text file
        txt_path = os.path.join(self.recordings_dir, f"{timestamp}.txt")
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(text)
        
        return timestamp
    
    def get_recent_transactions(self):
        if not os.path.exists(self.recordings_dir):
            return []
        
        txt_files = [f for f in os.listdir(self.recordings_dir) if f.endswith('.txt')]
        txt_files.sort(reverse=True)
        
        transactions = []
        for txt_file in txt_files[:5]:
            try:
                txt_path = os.path.join(self.recordings_dir, txt_file)
                with open(txt_path, 'r', encoding='utf-8') as f:
                    text = f.read().strip()
                
                timestamp = txt_file.replace('.txt', '')
                time_str = f"{timestamp[9:11]}:{timestamp[11:13]}:{timestamp[13:15]}"
                
                transactions.append({
                    'timestamp': timestamp,
                    'time': time_str,
                    'text': text,
                    'preview': text[:80] + "..." if len(text) > 80 else text
                })
            except:
                continue
        
        return transactions
    
    def clear_all_recordings(self):
        try:
            for filename in os.listdir(self.recordings_dir):
                os.remove(os.path.join(self.recordings_dir, filename))
            return True
        except:
            return False

# Global engine instance
engine = WebVoiceEngine()

@app.route('/')
def index():
    return render_template('index.html')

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
        elif text is None:
            # モデルロード中の場合
            emit('model_loading', {'message': 'モデルをロード中です...'})
        
    except Exception as e:
        emit('error', {'message': str(e)})

@socketio.on('connect')
def handle_connect():
    print('Client connected')
    emit('status', {'message': 'Connected to Voice Memo server'})

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')

if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)