import numpy

def linear(S):
    return S

def power(S, params):
    p = params.get("power", "")
    if isinstance(p, (int, float)) and not isinstance(p, bool):
        if p > 3 or p < 0:
            raise ValueError()
    else:
        raise TypeError()
    return numpy.pow(S,p)