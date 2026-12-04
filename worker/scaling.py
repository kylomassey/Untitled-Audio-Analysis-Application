import numpy

def linear(S):
    return S

def power(S, params):
    if isinstance(params.get("power", ""),(int, float, complex)) and not isinstance(params.get("power", ""), bool):
        p = params["power"]
        if p > 3 or p < 0:
            raise ValueError()
    else:
        raise TypeError()
    return numpy.pow(S,p)