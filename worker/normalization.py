from error import InvalidParameterValueError
from verification import check_if_str
import numpy
        
def normalize(S, method):
    check_if_str(method, "normalization method")
    S = numpy.asarray(S)
    match method:
        case "max":
            denom = numpy.max(S)
            if denom != 0:
                return S / denom
            return S
        case "min-max":
            low = numpy.min(S)
            high = numpy.max(S)
            if high - low != 0:
                return (S - low) / (high - low)
            return numpy.zeros_like(S)
        case "l1":
            denom = numpy.sum(abs(S))
            if denom != 0:
                return S / denom
            return S
        case "l2":
            denom = numpy.sqrt(numpy.sum(pow(S,2)))
            if denom != 0:
                return S / denom
            return S
        case _:
            raise InvalidParameterValueError(f"this is not a valid normalization method, got {method}")
