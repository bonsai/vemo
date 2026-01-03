"""
Debug script to test recording functionality
"""
import sounddevice as sd
import numpy as np
import wave
import os
import datetime

def test_basic_recording():
    """Test basic recording functionality"""
    print("🎤 Testing basic recording...")
    
    try:
        # Record 3 seconds
        duration = 3
        sample_rate = 16000
        print(f"Recording {duration} seconds... Speak now!")
        
        recording = sd.rec(int(duration * sample_rate), samplerate=sample_rate, channels=1, dtype='float32')
        sd.wait()
        
        # Calculate stats
        audio_level = np.linalg.norm(recording) * 10
        max_amplitude = np.max(np.abs(recording))
        
        print(f"✅ Recording completed!")
        print(f"   Audio level: {audio_level:.2f}")
        print(f"   Max amplitude: {max_amplitude:.4f}")
        print(f"   Shape: {recording.shape}")
        
        # Save as WAV
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"debug_recording_{timestamp}.wav"
        
        # Ensure mono
        if len(recording.shape) > 1:
            recording = recording[:, 0]
        
        # Convert to 16-bit PCM
        audio_16bit = (recording * 32767).astype(np.int16)
        
        with wave.open(filename, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_16bit.tobytes())
        
        print(f"✅ Saved as: {filename}")
        
        if audio_level > 1:
            print("✅ Good audio level detected")
        else:
            print("⚠️  Low audio level - check microphone")
            
        return True
        
    except Exception as e:
        print(f"❌ Recording test failed: {e}")
        return False

def test_vad():
    """Test Voice Activity Detection"""
    print("\n🎙️ Testing VAD...")
    
    try:
        import webrtcvad
        
        vad = webrtcvad.Vad(1)  # Less aggressive
        print("✅ VAD initialized")
        
        # Record and test VAD
        duration = 2
        sample_rate = 16000
        frame_ms = 30
        frame_size = int(sample_rate * (frame_ms / 1000))
        
        print(f"Recording {duration} seconds for VAD test... Speak now!")
        recording = sd.rec(int(duration * sample_rate), samplerate=sample_rate, channels=1, dtype='float32')
        sd.wait()
        
        # Test VAD on frames
        mono_audio = recording[:, 0] if len(recording.shape) > 1 else recording
        speech_frames = 0
        total_frames = 0
        
        for i in range(0, len(mono_audio), frame_size):
            frame_samples = mono_audio[i : i + frame_size]
            
            if len(frame_samples) == frame_size:
                frame_pcm = (frame_samples * 32768).astype('int16').tobytes()
                if vad.is_speech(frame_pcm, sample_rate):
                    speech_frames += 1
                total_frames += 1
        
        speech_percentage = (speech_frames / total_frames) * 100 if total_frames > 0 else 0
        print(f"✅ VAD test completed:")
        print(f"   Speech frames: {speech_frames}/{total_frames}")
        print(f"   Speech percentage: {speech_percentage:.1f}%")
        
        if speech_frames > 0:
            print("✅ VAD detected speech")
        else:
            print("⚠️  VAD did not detect speech - try speaking louder")
            
        return speech_frames > 0
        
    except Exception as e:
        print(f"❌ VAD test failed: {e}")
        return False

if __name__ == "__main__":
    print("🔧 Voice Memo Recording Debug")
    print("=" * 40)
    
    # Test basic recording
    recording_ok = test_basic_recording()
    
    # Test VAD
    vad_ok = test_vad()
    
    print("\n📊 Summary:")
    print(f"Basic recording: {'✅ OK' if recording_ok else '❌ FAILED'}")
    print(f"VAD detection: {'✅ OK' if vad_ok else '❌ FAILED'}")
    
    if recording_ok and vad_ok:
        print("\n🎯 Recording should work in the main app!")
    else:
        print("\n⚠️  Issues detected - check microphone settings")