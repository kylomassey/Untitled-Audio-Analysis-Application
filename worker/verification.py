from error import InvalidParameterTypeError

def check_if_str(line, name):
    if not isinstance(line, str):
        raise InvalidParameterTypeError(f"must be a string, got {type(line).__name__} for {name}")

def check_if_num(value, name):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return
    raise InvalidParameterTypeError(f"type must be int or float, got {type(value).__name__} for {name}")