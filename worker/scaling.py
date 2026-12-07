from error import InvalidParameterValueError, InvalidParameterTypeError, NullParameterError
import numpy
import librosa

def check_if_num(value, name):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return
    raise InvalidParameterTypeError(f"type must be int or float, got {type(value).__name__} for {name}")

def linear(S, params):
    return S

def power(S, params):
    p = params.get("power", None)
    if p is None:
        return numpy.pow(S,2)
    check_if_num(p, "power")
    if p > 3 or p < 0:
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
    if t is None:
        pass
    else:
        check_if_num(t, "top_db")
        if t < 0:
            raise InvalidParameterValueError(f"top_db must be greater than or equal to 0, got {t}")
    return librosa.amplitude_to_db(S, ref=r, amin=a, top_db=t)

def log(S, params):
    y = params.get("gamma", 0)
