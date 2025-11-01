from flask import Flask, render_template, request
import sounddevice as sd
import speech_recognition as sr
import numpy as np
import io
from scipy.io.wavfile import write
from pydub import AudioSegment  # for handling mp3 conversion (no ffmpeg import)

app = Flask(__name__)

fs = 44100  # sample rate

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/speech')
def speech_page():
    return render_template('record.html', text=None, recording=False)

@app.route('/start_record', methods=['POST'])
def start_record():
    duration = 5  # seconds
    print("Recording started...")
    rec = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype='float32')
    sd.wait()
    print("Recording finished.")

    # Convert to 16-bit and write into memory (no file)
    rec_int16 = np.int16(rec * 32767)
    memfile = io.BytesIO()
    write(memfile, fs, rec_int16)
    memfile.seek(0)

    # Recognize directly from memory
    recognizer = sr.Recognizer()
    with sr.AudioFile(memfile) as source:
        audio_data = recognizer.record(source)
        try:
            text = recognizer.recognize_google(audio_data)
        except sr.UnknownValueError:
            text = "Sorry, I could not understand the audio."
        except sr.RequestError:
            text = "Speech recognition service unavailable."

    return render_template('record.html', text=text, recording=False)

@app.route('/stop_record', methods=['POST'])
def stop_record():
    return ("", 204)

@app.route('/upload', methods=['POST'])
def upload_audio():
    file = request.files['audio']
    if file:
        recognizer = sr.Recognizer()

        # Convert uploaded file (mp3/wav) to wav in memory
        input_bytes = io.BytesIO(file.read())
        try:
            # Try reading as wav first
            with sr.AudioFile(input_bytes) as source:
                audio_data = recognizer.record(source)
        except Exception:
            # If fails (e.g., mp3), convert to wav using pydub
            input_bytes.seek(0)
            audio = AudioSegment.from_file(input_bytes)
            wav_buffer = io.BytesIO()
            audio.export(wav_buffer, format="wav")
            wav_buffer.seek(0)
            with sr.AudioFile(wav_buffer) as source:
                audio_data = recognizer.record(source)

        # Perform speech recognition
        try:
            text = recognizer.recognize_google(audio_data)
        except sr.UnknownValueError:
            text = "Sorry, I could not understand the audio."
        except sr.RequestError:
            text = "Speech recognition service unavailable."

        return render_template('record.html', text=text, recording=False)
    return render_template('record.html', text="No file uploaded.", recording=False)

if __name__ == "__main__":
    app.run(debug=True)
