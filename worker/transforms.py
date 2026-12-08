from verification import check_if_num, check_if_str
from error import InvalidParameterValueError
import librosa
import numpy
MIN_FRAME_LENGTH_RATIO, MIN_FRAME_LENGTH, MAX_FRAME_LENGTH_RATIO = .0001, 1, 100
MIN_HOP_LENGTH_RATIO, MIN_HOP_LENGTH, MAX_HOP_LENGTH_RATIO = .25, 1, 1
WINDOWS = ["triang", "bartlett", "parzen", "bohman", "barthann", "cosine", "tukey", 
           "taylor", "lanczos", "exponential", "hann", "hamming", "blackman", "blackmanharris", 
           "nuttall", "flattop", "boxcar"]

def get_magnitude(data):
    return numpy.abs(data)

def generate_stft_spectrogram(audio, sr, window='hann', frame_len=None, hop_len=None):
    
    check_if_str(window, "spectrogram window")
    if window not in WINDOWS:
        raise InvalidParameterValueError(f"{window} is not a valid window type")
    
    if frame_len is None:
        frame_len = sr * .05
    if hop_len is None:
        hop_len = frame_len * .25
    
    check_if_num(frame_len, "frame length")
    check_if_num(hop_len, "hop length")

    if frame_len < MIN_FRAME_LENGTH:
        raise InvalidParameterValueError(f"frame length must be more than or equal to {MIN_FRAME_LENGTH}, got {frame_len}")
    if hop_len < MIN_HOP_LENGTH:
        raise InvalidParameterValueError(f"hop length must be more than or equal to {MIN_HOP_LENGTH}, got {hop_len}")
    
    fl_sr_ratio = frame_len / sr
    if fl_sr_ratio < MIN_FRAME_LENGTH_RATIO or fl_sr_ratio >= MAX_FRAME_LENGTH_RATIO:
        raise InvalidParameterValueError(f"frame length / sample rate ratio must be between {MIN_FRAME_LENGTH_RATIO} and {MAX_FRAME_LENGTH_RATIO}, got {fl_sr_ratio} with a frame length of {frame_len} and sample rate of {sr}")  
    hl_fl_ratio = hop_len / frame_len
    if hl_fl_ratio < MIN_HOP_LENGTH_RATIO or hl_fl_ratio > MAX_HOP_LENGTH_RATIO:
        raise InvalidParameterValueError(f"hop length / frame length ratio must be between {MIN_HOP_LENGTH_RATIO} and {MAX_HOP_LENGTH_RATIO}, got {hl_fl_ratio}, with a hop length of {hop_len} and a frame length of {frame_len}")
    
    stft = librosa.stft(audio, n_fft=round(frame_len), hop_length=round(hop_len), window=window)
    return stft, frame_len, hop_len