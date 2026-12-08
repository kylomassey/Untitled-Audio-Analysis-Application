from verification import check_if_num
from error import InvalidParameterValueError
from pathlib import Path
from dotenv import load_dotenv
import librosa
import numpy
import os
load_dotenv()
CACHE_DIR = Path(os.getenv("CACHE_DIR"))
MIN_SAMPLE_RATE, MAX_SAMPLE_RATE = 1000, 100000

def load_audio(path, sr=None):
    if sr is not None:
        check_if_num(sr, "sample rate")
    if sr < MIN_SAMPLE_RATE or sr > MAX_SAMPLE_RATE:
            raise InvalidParameterValueError(f"sample rate must be between or equlat to {MIN_SAMPLE_RATE} and {MAX_SAMPLE_RATE}, got {sr}")
    audio, sr = librosa.load(path, sr=sr)
    return audio, sr

def get_duration(audio, sr):
    return librosa.get_duration(y=audio, sr=sr)

def save_audio(filename, audio):
    file_path = CACHE_DIR / filename
    numpy.save(file_path, audio)