from flask import Flask, render_template, request
import sounddevice as sd
from scipy.io.wavfile import write
import speech_recognition as sr
import numpy as np
import os, time

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

fs = 44100

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/speech')
def speech_page():
    return render_template('record.html', text=None, recording=False)

@app.route('/start_record', methods=['POST'])
def start_record():
    # Begin recording asynchronously
    duration = 5  # fallback duration to pre-allocate buffer
    filename = os.path.join(UPLOAD_FOLDER, f"temp_{int(time.time())}.wav")
    print("Recording started...")
    rec = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype='float32')
    sd.wait()
    rec_int16 = np.int16(rec * 32767)
    write(filename, fs, rec_int16)
    print("Recording saved:", filename)
    text = recognize_speech(filename)
    return render_template('record.html', text=text, recording=False)

@app.route('/stop_record', methods=['POST'])
def stop_record():
    return ("", 204)

@app.route('/upload', methods=['POST'])
def upload_audio():
    file = request.files['audio']
    if file:
        filepath = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(filepath)
        text = recognize_speech(filepath)
        return render_template('record.html', text=text, recording=False)
    return render_template('record.html', text="No file uploaded.", recording=False)

def recognize_speech(file_path):
    recognizer = sr.Recognizer()
    with sr.AudioFile(file_path) as source:
        audio_data = recognizer.record(source)
        try:
            text = recognizer.recognize_google(audio_data)
        except sr.UnknownValueError:
            text = "Sorry, I could not understand the audio."
        except sr.RequestError:
            text = "Speech recognition service unavailable."
    return text

if __name__ == "__main__":
    app.run(debug=True)
