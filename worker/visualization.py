from scaling import SCALERS
from normalization import normalize
from config import UPLOAD_DIR
from error import InvalidParameterValueError
from verification import check_if_str, check_if_num
from pathlib import Path
import secrets
import librosa
import numpy
import matplotlib.pyplot as plt
COLORS = ["magma", "inferno", "viridis", "plasma", "cividis", "gray"]
UPLOAD_DIR = Path(UPLOAD_DIR)

def generate_spectrogram_visualization(spec, scal, norm, chart, sample_rate, frame_len, hop_len):
    vmin = chart.get("vmin", None)
    vmax = chart.get("vmax", None)
    cmap = chart.get("cmap", None)
    
    filename = "chart-" + secrets.token_hex(16) + ".png"
    file_path = UPLOAD_DIR / filename
    if vmin is not None:
        check_if_num(vmin, "vmin")
    if vmax is not None:
        check_if_num(vmax, "vmax")
    if cmap is None:
        cmap = "magma"
    else:
        check_if_str(cmap, "cmap")
        if cmap not in COLORS:
            raise InvalidParameterValueError(f"{cmap} is not a valid option for cmap")

    spec_norm = normalize(spec,norm) if norm is not None else spec
    scal_name = scal.get("name", None)
    if scal_name is not None:
        check_if_str(scal_name, "scaler")
        scaler = SCALERS.get(scal_name, None)
        if scaler is not None:
            spec_scal = scaler(spec_norm, scal.get("params"))
        else:
            raise InvalidParameterValueError(f"{scal_name} is not a valid scaling function")
    else:
        spec_scal = spec_norm

    bin_size = round(sample_rate / round(frame_len))
    hop_time = round(hop_len) / sample_rate
    freq_scale = numpy.arange(spec_scal.shape[0]) * bin_size
    time_scale = numpy.arange(spec_scal.shape[1]) * hop_time

    plt.imshow(
        spec_scal,
        aspect = "auto",
        origin = "lower",
        cmap = cmap,
        vmin = vmin,
        vmax = vmax,
        extent = [time_scale[0], time_scale[-1], freq_scale[0], freq_scale[-1]]
    )
    plt.colorbar(label='scale')
    plt.xlabel("Seconds")
    plt.ylabel("Hz")
    plt.savefig(file_path, dpi = 300, bbox_inches = "tight")
    plt.clf()
    return filename