class JobError(Exception):
    code = 1

class InvalidParameterValueError(JobError):
    code = 2

class InvalidParameterTypeError(JobError):
    code = 3