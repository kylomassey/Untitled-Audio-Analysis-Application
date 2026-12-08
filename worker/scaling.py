from error import InvalidParameterValueError, InvalidParameterTypeError, NullParameterError
import numpy
import librosa
MIN_POWER, MAX_POWER, DEFAULT_POWER = 0, 3, 2
MIN_GAMMA, MAX_GAMMA, DEFAULT_GAMMA = 0, 1e6, 100

def check_if_num(value, name):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return
    raise InvalidParameterTypeError(f"type must be int or float, got {type(value).__name__} for {name}")

def linear(S, params):
    return S

def power(S, params):
    p = params.get("power", None)
    if p is None:
        return numpy.pow(S,DEFAULT_POWER)
    check_if_num(p, "power")
    if p > MAX_POWER or p < MIN_POWER:
        raise InvalidParameterValueError(f"power must be between 0 and 3, got {p}")
    return numpy.pow(S,p)

def decibel(S, params):
    r = params.get("ref", float(numpy.max(S)))
    a = params.get("amin", 1e-5)
    t = params.get("top_db", 80)
    check_if_num(r, "ref")
    check_if_num(a, "amin")
    if a <= 0:
        raise InvalidParameterValueError(f"amin must be greater than 0, got {a}")
    if t is not None:
        check_if_num(t, "top_db")
        if t < 0:
            raise InvalidParameterValueError(f"top_db must be greater than or equal to 0, got {t}")
    return librosa.amplitude_to_db(S, ref=r, amin=a, top_db=t)

def log(S, params):
    y = params.get("gamma", DEFAULT_GAMMA)
    if y is not None:
        check_if_num(y, "gamma")
    else:
        y = 1
    if y < MIN_GAMMA or y > MAX_GAMMA:
        raise InvalidParameterValueError(f"gamma must be greater than or equal to {MIN_GAMMA} and less than or equal to {MAX_GAMMA}, got {y}")
    if y == 0:
        return numpy.zeros_like(S)
    return numpy.log1p(S * y)
