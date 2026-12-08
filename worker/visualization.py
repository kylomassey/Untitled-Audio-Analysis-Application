from scaling import SCALERS
from normalization import normalize
from error import InvalidParameterValueError
from verification import check_if_str, check_if_num
import librosa
import numpy
import matplotlib.pyplot as plt
COLORS = ["magma", "inferno", "viridis", "plasma", "cividis", "gray"]

def generate_spectrogram_visualization(spec, scal, norm, chart, sample_rate, frame_len, hop_len, filename):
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
    hop_time = round(round(hop_len) / sample_rate)
    freq_scale = numpy.arange(spec_scal.shape[0]) * bin_size
    time_scale = numpy.arange(spec_scal.shape[1]) * hop_time

    vmin = chart.get("vmin", None)
    vmax = chart.get("vmax", None)
    cmap = chart.get("cmap", None)
    if vmin is not None:
        check_if_num(vmin)
    if vmax is not None:
        check_if_num(vmax)
    if cmap is None:
        cmap = "magma"
    else:
        check_if_str(cmap, "cmap")
    plt.imshow(
        spec_norm,
        aspect = "auto",
        origin = "lower",
        cmap = cmap,
        vmin = vmin,
        vmax = vmax,
        extent = [time_scale[0], time_scale[-1], freq_scale[0], freq_scale[-1]]
    )

    return