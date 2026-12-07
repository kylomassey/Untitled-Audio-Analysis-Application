from error import InvalidParameterValueError, InvalidParameterTypeError
import numpy

def check_if_str(method):
    if not isinstance(method, str):
        raise InvalidParameterTypeError(f"normalization method must be a string, got {type(method).__name__}")
        
def normalize(S, method):
    if not isinstance(method, str):
        raise InvalidParameterTypeError(f"normalization method must be a string, got {type(method).__name__}")
    S = numpy.asarray(S)
    match method:
        case "peak":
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
